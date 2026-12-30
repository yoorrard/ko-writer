#!/usr/bin/env python3
"""이름을 가리고 글을 견주는 도구. 파이썬 표준 라이브러리와 claude 명령만 쓴다.

폴더 꼴: 묶음/in/이름.txt   첫 줄에 부탁, 빈 줄, --- 한 줄, 그 아래 원문
        묶음/human/이름.txt 사람이 쓴 글(없어도 된다. 저장소에는 올리지 않는다)

  python3 blind.py fix 묶음 plain                       스킬 없이 고친 글
  python3 blind.py fix 묶음 kow --skill 스킬폴더          스킬로 고친 글 (--only 이름,이름)
  python3 blind.py mix 묶음 kow,plain,다른갈래 --seed 7    이름을 가리고 섞기
  python3 blind.py judge 묶음                            심사(여러 개를 한꺼번에)
  python3 blind.py score 묶음 --me kow                   점수, 뜻이 달라진 곳, 우연일 범위
"""
import argparse, os, collections, json, random, re, shutil, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TOOLS = os.environ.get("KOW_TOOLS", "Read,Glob")
HERE = Path(__file__).resolve().parent
EXTRA = "(네가 지금 폴더에 쓰는 초안은 괜찮다)" if "Write" in TOOLS else ""
ITEMS = ["흐름", "문장", "담백함", "짜임", "내용", "말투", "사람 글다움"]
NAMES = "가나다라마바사아"
ONLY_TEXT = "답은 고친 글 본문만 낸다. 바꾼 곳 설명, 확인할 것, 상태 줄, 형식 제목은 붙이지 않는다. 고칠 데가 없다고 보면 원문을 그대로 낸다."
ASK_A = """아래에 글이 여러 편 있다. 사람이 쓴 글, AI가 쓴 글, AI가 쓴 것을 여러 방법으로 고친 글이 섞여 있다. 어느 것이 무엇인지 알려 주지 않으니 짐작하느라 애쓰지 말고 글마다 끝까지 읽고 기준표대로 매겨라.

답은 JSON 하나만 낸다. 꼴은 이렇다.
{"글01": {"흐름": 0, "문장": 0, "담백함": 0, "짜임": 0, "내용": 0, "말투": 0, "사람 글다움": 0, "걸린 문장": ["걸린 문장을 짧게 옮김 (이유)"]}}
걸린 문장은 정말 걸린 것만 최대 세 개. 없으면 빈 목록. 글 안의 큰따옴표는 작은따옴표로 바꿔 적는다."""
ASK_B = """아래에 글마다 원문 하나와 그 글을 여러 방법으로 고친 판들이 있다. 고친 방법은 알려 주지 않는다. 글마다 두 가지를 한다.
1. 원문을 맡긴 사람이 받고 싶어 할 순서로 판을 세운다. 가장 덜 걸리고 사람이 공들여 쓴 글로 읽히면서, 원문의 뜻과 알맹이가 남은 것이 앞이다.
2. 원문과 대조해 뜻이 달라진 곳을 판마다 적는다. 없던 사실이 생김, 있던 사실이나 조건이 빠짐, 단정하는 정도가 바뀜, 말한 사람이나 한 일이 바뀜만 적는다. 표현만 바뀐 것, 빈말이나 되풀이를 뺀 것은 적지 않는다.

답은 JSON 하나만 낸다. 꼴은 이렇다.
{"글 이름": {"순위": ["나", "가"], "이유": "1등과 꼴찌를 그렇게 본 이유 두 문장", "뜻이 달라진 곳": {"가": ["..."], "나": []}}}
글 이름은 '# ' 뒤의 이름을 그대로 쓴다. 글 안의 큰따옴표는 작은따옴표로 바꿔 적는다."""


def reach(k):
    """스킬을 읽고 따르는 데 필요한 도구만 연다."""
    more = ("--permission-mode", "acceptEdits") if "Write" in TOOLS else ()
    return ("--tools", TOOLS, "--allowedTools", TOOLS, "--add-dir", str(k), *more)


def ask(prompt, model, extra=(), limit=1500 if "Agent" in TOOLS else 590):
    """설정과 다른 스킬이 끼어들지 않게 빈 폴더에서 새 대화로 부른다."""
    with tempfile.TemporaryDirectory() as empty:
        r = subprocess.run(["claude", "-p", "--model", model, "--disable-slash-commands", "--setting-sources", "",
                            "--no-session-persistence", *(extra or ("--tools", ""))],
                           input=prompt, capture_output=True, text=True, timeout=limit, cwd=empty)
    if len(r.stdout) < 300 and re.search(r"hit your .*limit|usage credits|API Error", r.stdout):
        print("멈춤:", r.stdout.strip()[:120], file=sys.stderr, flush=True)
        os._exit(3)  # 한도 안내문이 결과로 저장되어 점수를 흐리지 않게 한다
    return r.stdout.strip(), r.stderr.strip()


def clean(text):
    text = re.sub(r"^#{1,6}\s*", "", re.sub(r"\*\*|__", "", text).strip(), flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def body(d, e, arm):
    if arm == "raw":
        return clean((d / f"in/{e}.txt").read_text(encoding="utf-8").split("\n---\n", 1)[1])
    return clean((d / f"out/{arm}/{e}.txt").read_text(encoding="utf-8"))


def texts(d, sub="in"):
    return sorted(p.stem for p in (d / sub).glob("*.txt"))


def fix(a, d):
    out = d / "out" / a.arm
    out.mkdir(parents=True, exist_ok=True)

    def one(e):
        job = (d / f"in/{e}.txt").read_text(encoding="utf-8").strip()
        if a.skill:
            k = Path(a.skill).resolve()
            p = (f"먼저 {k}/SKILL.md 를 읽고 그 글쓰기 지침을 그대로 따라 아래 부탁을 해라. 거기서 읽으라고 하는 참고 파일도 이 부탁에 필요한 것은 읽는다. "
                 f"딸린 프로그램은 돌리지 말고 직접 읽어서 대신한다. 이 스킬 폴더 밖의 파일은 보지 마라{EXTRA}. {ONLY_TEXT}\n\n===== 부탁 =====\n{job}")
            t, err = ask(p, a.model, reach(k))
        else:
            t, err = ask(f"{job}\n\n{ONLY_TEXT}", a.model)
        if t:
            (out / f"{e}.txt").write_text(t + "\n", encoding="utf-8")
        return e, len(t), err[:120]
    with ThreadPoolExecutor(a.jobs) as pool:
        for r in pool.map(one, a.only.split(",") if a.only else texts(d)):
            print(*r)


def mix(a, d):
    random.seed(a.seed)
    arms, ids, humans = a.arm.split(","), texts(d), texts(d, "human") if (d / "human").exists() else []
    for arm in arms:
        lost = [e for e in ids if not (d / f"out/{arm}/{e}.txt").exists()]
        assert not lost, f"{arm}에 없는 글: {lost}"
    j = d / "judge"
    if j.exists():
        shutil.rmtree(j)
    key, every = {"A": {}, "B": {}}, ["raw", *arms]
    turn = random.sample(range(len(every)), len(every))
    for n in range(len(every)):                       # 한 심사자는 한 글의 판을 하나만 본다
        pack = [(e, every[(i + turn[n]) % len(every)]) for i, e in enumerate(ids)] + [(h, "human") for h in humans]
        random.shuffle(pack)
        key["A"][str(n + 1)] = {f"글{i:02d}": x for i, x in enumerate(pack, 1)}
        s = "".join(f"\n\n=== 글{i:02d} ===\n" + (clean((d / f"human/{e}.txt").read_text(encoding="utf-8")) if arm == "human" else body(d, e, arm))
                    for i, (e, arm) in enumerate(pack, 1))
        (j / f"A{n + 1}").mkdir(parents=True)
        (j / f"A{n + 1}/글.md").write_text(s, encoding="utf-8")
    half = (len(ids) + 1) // 2
    for n in range(1, 5):                             # 원문 옆에 이름 가린 판들. 글마다 심사자 둘
        part = ids[:half] if n < 3 else ids[half:]
        if not part:
            continue
        key["B"][str(n)], s = {}, ""
        for e in part:
            p = random.sample(arms, len(arms))
            key["B"][str(n)][e] = dict(zip(NAMES, p))
            s += f"\n\n# {e}\n\n## 원문\n\n{body(d, e, 'raw')}" + "".join(f"\n\n## 판 {NAMES[i]}\n\n{body(d, e, x)}" for i, x in enumerate(p))
        (j / f"B{n}").mkdir(parents=True)
        (j / f"B{n}/글.md").write_text(s, encoding="utf-8")
    (d / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print("심사 묶음", sorted(p.name for p in j.iterdir()))


def judge(a, d):
    rule = (HERE / "기준표.md").read_text(encoding="utf-8")

    def one(o):
        kind, n = o.name[0], int(o.name[1:])
        q = f"{rule}\n\n{ASK_A if kind == 'A' else ASK_B}\n{(o / '글.md').read_text(encoding='utf-8')}"
        t, err = ask(q, a.models.split(",")[(n - 1) % len(a.models.split(","))])
        (o / "답.txt").write_text(t, encoding="utf-8")
        try:
            (o / "점수.json").write_text(json.dumps(json.loads(t[t.find("{"):t.rfind("}") + 1]), ensure_ascii=False, indent=1), encoding="utf-8")
            return o.name, "됨"
        except ValueError as x:
            return o.name, "읽을 수 없음", str(x), err[:120]
    todo = [o for o in sorted((d / "judge").iterdir()) if not (o / "점수.json").exists()]
    with ThreadPoolExecutor(a.jobs) as pool:
        for r in pool.map(one, todo):
            print(*r)


def spread(diffs):
    """글을 되풀이해 뽑아 평균 차이의 95% 범위를 셈한다. 0이 범위 안에 있으면 우연일 수 있다."""
    random.seed(1)
    b = sorted(st.mean(random.choices(diffs, k=len(diffs))) for _ in range(5000))
    return f"{st.mean(diffs):+.2f} (95% 범위 {b[125]:+.2f} ~ {b[4875]:+.2f})"


def score(a, d):
    key = json.loads((d / "key.json").read_text(encoding="utf-8"))
    load = lambda k, n: json.loads(p.read_text(encoding="utf-8")) if (p := d / f"judge/{k}{n}/점수.json").exists() else print("빠진 심사", k, n) or {}
    rows, raw = [], collections.defaultdict(list)
    for n, m in key["A"].items():
        x = load("A", n)
        for g, (e, arm) in m.items():
            if g in x:
                v = [float(x[g][i]) for i in ITEMS]
                rows.append((n, e, arm, v, x[g].get("걸린 문장", [])))
                raw[n].append(st.mean(v))
    if rows:
        mid = st.mean(st.mean(r[3]) for r in rows)
        fair = lambda r: (st.mean(r[3]) - st.mean(raw[r[0]]) + mid) * 10      # 심사자마다 후한 정도를 맞춘다
        print("== 섞어 읽기(100점)")
        for arm in sorted({r[2] for r in rows}, key=lambda q: -st.mean(fair(r) for r in rows if r[2] == q)):
            mine = [r for r in rows if r[2] == arm]
            print(f"{arm:10} {st.mean(map(fair, mine)):5.1f} ", " ".join(f"{i} {st.mean(r[3][k] for r in mine):.1f}" for k, i in enumerate(ITEMS)))
        if a.me:
            table = {(r[1], r[2]): fair(r) for r in rows}
            for arm in sorted({r[2] for r in rows} - {a.me, "human"}):
                v = [table[e, a.me] - table[e, arm] for e in texts(d) if (e, a.me) in table and (e, arm) in table]
                if v:
                    print(f"  {a.me} - {arm}: {spread(v)}")
    rank, wrong = collections.defaultdict(lambda: collections.defaultdict(list)), collections.defaultdict(list)
    for n, m in key["B"].items():
        x = load("B", n)
        for e, names in m.items():
            if e in x:
                for i, l in enumerate(x[e]["순위"], 1):
                    rank[names[l]][e].append(i)
                for l, v in x[e].get("뜻이 달라진 곳", {}).items():
                    wrong[names[l]] += [(e, w) for w in v]
    print("== 나란히 읽기(1이 가장 좋다)")
    for arm in sorted(rank, key=lambda q: st.mean(sum(rank[q].values(), []))):
        v = sum(rank[arm].values(), [])
        print(f"{arm:10} 평균 순위 {st.mean(v):.2f}  1등 {v.count(1)}/{len(v)}  뜻이 달라진 곳 {len(wrong[arm])}")
    if a.me:
        for arm in sorted(set(rank) - {a.me}):
            v = [st.mean(rank[a.me][e]) - st.mean(rank[arm][e]) for e in rank[a.me] if e in rank[arm]]
            print(f"  {a.me} - {arm}: {spread(v)}  음수면 {a.me}가 앞선다")
        print(f"== {a.me}에서 걸린 문장")
        for r in rows:
            if r[2] == a.me and r[4]:
                print(r[1], " // ".join(map(str, r[4])))
        print(f"== {a.me}에서 뜻이 달라진 곳")
        for w in wrong[a.me]:
            print(*w)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["fix", "mix", "judge", "score"])
    p.add_argument("folder")
    p.add_argument("arm", nargs="?")
    p.add_argument("--skill")
    p.add_argument("--only")
    p.add_argument("--model", default="opus", help="고치는 모델")
    p.add_argument("--models", default="opus,sonnet", help="심사하는 모델. 번갈아 쓴다")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--me", help="자세히 볼 갈래")
    a = p.parse_args()
    if a.what in ("fix", "mix") and not a.arm:
        p.error("갈래 이름이 필요하다")
    {"fix": fix, "mix": mix, "judge": judge, "score": score}[a.what](a, Path(a.folder))


if __name__ == "__main__":
    sys.exit(main())
