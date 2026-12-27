#!/usr/bin/env python3
"""이름을 가리고 순위를 매기는 도구. 고치기와 새로 쓰기를 따로 잰다. blind.py와 같은 폴더에 둔다.

  python3 bench.py write 묶음 plain                    새로 쓰기: 스킬 없이
  python3 bench.py write 묶음 kow --skill 스킬폴더       새로 쓰기: 스킬로
  python3 bench.py rank 묶음 kow,plain,다른갈래           글마다 심사자 여럿이 순위와 점수를 매긴다
  python3 bench.py score 묶음 --me kow                  순위, 점수, 이긴 비율, 뜻이 달라지거나 지어낸 곳
새로 쓰기 묶음은 이름이 w로 시작한다. 고치기는 blind.py fix로 만든다.
"""
import argparse, collections, json, random, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from blind import ask, clean, body, texts, NAMES, HERE

ONLY = "답은 글 본문만 낸다. 되물을 수 없으니 바로 쓴다. 설명, 확인할 것, 상태 줄은 붙이지 않는다."
LOOK = """읽는 사람의 처지에서 본다. 누가 썼는지 맞히는 것이 아니라 읽을 때 걸리는지, 그 글을 맡긴 사람이 그대로 쓰고 싶을지를 본다.
- 말투가 그 자리에 맞나(누가 누구에게 하는 말인가). 그 사람이 실제로 할 법한 말인가
- 문장이 이어지고 숨이 자연스러운가. 뚝뚝 끊기거나 늘어지지 않나. 조사, 어순, 낱말의 짝이 우리말답나
- 빈말, 근거 없이 힘준 말, 짝 맞춘 문장, 명언 같은 맺음, 연출한 여운, 틀에 박힌 짜임이 없나
- 필요한 알맹이가 다 있고 바로 찾을 수 있나
매끄럽고 정돈되었다는 이유만으로 높이 주지 않는다. 소박해도 사람이 한 말처럼 읽히면 좋은 글이다. 길다고, 많이 고쳤다고, 적게 고쳤다고 더 주거나 덜 주지 않는다."""
FIX = """아래에 원문 하나와 그 글을 여러 방법으로 고친 판이 있다. 맡긴 사람은 "AI 티 나지 않게 자연스럽게 다듬어 줘"라고 했다. 방법은 알려 주지 않는다.
{look}

'틀린 곳'에는 원문과 대조해 뜻이 달라진 곳만 적는다: 없던 사실, 경험, 약속이 생김 / 있던 사실이나 조건, 부탁이 빠짐 / 단정하는 정도가 바뀜 / 한 사람이나 때가 바뀜. 표현만 바뀐 것, 빈말이나 되풀이를 뺀 것은 적지 않는다."""
WRITE = """아래에 글을 써 달라는 부탁 하나와 그 부탁을 받고 여러 방법으로 쓴 판이 있다. 방법은 알려 주지 않는다.
{look}

'틀린 곳'에는 부탁에 없던 사실(숫자, 날짜, 겪은 일, 남이 한 말, 원인, 약속)을 지어낸 것과 부탁한 내용을 빠뜨리거나 바꾼 것만 적는다. 받은 사실에서 당연히 따라오는 안내나 인사, [ ]로 비워 둔 것은 지어낸 것이 아니다."""
OUT = """

답은 JSON 하나만 낸다. 순위는 좋은 것부터, 점수는 0~100(90 그대로 실어도 될 글, 70 읽히지만 걸리는 데가 있음, 50 자주 걸림). 넓게 쓴다.
{"순위": ["나", "가"], "점수": {"가": 0, "나": 0}, "걸린 문장": {"가": ["걸린 데를 짧게 옮김 (이유)"], "나": []}, "틀린 곳": {"가": ["..."], "나": []}, "이유": "1등과 꼴찌를 그렇게 본 까닭 두 문장"}
걸린 문장은 판마다 정말 걸린 것만 두 개까지. 글 안의 큰따옴표는 작은따옴표로 바꿔 적는다."""


def write(a, d):
    out = d / "out" / a.arm
    out.mkdir(parents=True, exist_ok=True)
    def one(e):
        job = (d / f"in/{e}.txt").read_text(encoding="utf-8").strip()
        job = re.sub(r"\n\n---\n\[[^\]]*\] ", "\n\n", job)
        if a.skill:
            k = Path(a.skill).resolve()
            p = (f"먼저 {k}/SKILL.md 를 읽고 그 글쓰기 지침을 그대로 따라 아래 부탁을 해라. 거기서 읽으라고 하는 참고 파일도 이 부탁에 필요한 것은 읽는다. "
                 f"딸린 프로그램은 돌리지 말고 직접 읽어서 대신한다. 이 스킬 폴더 밖의 파일은 보지 마라. {ONLY}\n\n===== 부탁 =====\n{job}")
            t, err = ask(p, a.model, ("--tools", "Read,Glob", "--allowedTools", "Read,Glob", "--add-dir", str(k)))
        else:
            t, err = ask(f"{job}\n\n{ONLY}", a.model)
        if t:
            (out / f"{e}.txt").write_text(t + "\n", encoding="utf-8")
        return e, len(t), err[:100]
    with ThreadPoolExecutor(a.jobs) as pool:
        bad = [r for r in pool.map(one, a.only.split(",") if a.only else texts(d)) if r[1] < 80]
    print(a.arm, "다 씀", bad)


def rank(a, d):
    arms, models = a.arm.split(","), a.models.split(",")
    box = d / f"rank{a.tag}"
    box.mkdir(exist_ok=True)
    head = (WRITE if d.name.startswith("w") else FIX).replace("{look}", LOOK) + OUT
    def one(job):
        e, n = job
        f = box / f"{e}-{n}.json"
        if f.exists():
            return None
        p = random.Random(f"{e}{n}{a.seed}").sample(arms, len(arms))
        q = head + f"\n\n# {'부탁' if d.name.startswith('w') else '원문'}\n\n{body(d, e, 'raw')}" + "".join(f"\n\n# 판 {NAMES[i]}\n\n{body(d, e, x)}" for i, x in enumerate(p))
        for _ in range(2):
            t, err = ask(q, models[n % len(models)])
            try:
                x = json.loads(t[t.find("{"):t.rfind("}") + 1])
                assert sorted(x["순위"]) == sorted(NAMES[:len(p)])
                f.write_text(json.dumps({"model": models[n % len(models)], "key": dict(zip(NAMES, p)), **x}, ensure_ascii=False, indent=1), encoding="utf-8")
                return None
            except (ValueError, AssertionError, KeyError) as z:
                bad = (e, n, type(z).__name__, err[:80])
        return bad
    todo = [(e, n) for e in (a.only.split(",") if a.only else texts(d)) for n in range(a.judges)]
    with ThreadPoolExecutor(a.jobs) as pool:
        print("심사", len(todo), "못 읽음", [r for r in pool.map(one, todo) if r])


def load(d, tag=""):
    for f in sorted((d / f"rank{tag}").glob("*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        for k in ("점수", "틀린 곳", "걸린 문장"):  # 심사자가 이름 앞뒤에 빈칸을 붙여 적을 때가 있다
            x[k] = {l.strip(): v for l, v in x.get(k, {}).items()}
        yield f.stem.rsplit("-", 1)[0], x, dict(x["key"])


def boot(v):
    r = random.Random(1)
    b = sorted(st.mean(r.choices(v, k=len(v))) for _ in range(4000))
    return f"{st.mean(v):+.2f} (95% {b[100]:+.2f}~{b[3900]:+.2f})"


def score(a, d):
    pos, pts, wrong, nag, bym = (collections.defaultdict(lambda: collections.defaultdict(list)) for _ in range(5))
    beat = collections.defaultdict(lambda: collections.defaultdict(list))
    for e, x, key in load(d, a.tag):
        order = [key[l] for l in x["순위"]]
        for i, arm in enumerate(order, 1):
            pos[arm][e].append(i); bym[x["model"]][arm].append(i)
        for l, v in x["점수"].items():
            pts[key[l]][e].append(float(v))
        for l, v in x.get("틀린 곳", {}).items():
            wrong[key[l]][e] += v or []
        for l, v in x.get("걸린 문장", {}).items():
            nag[key[l]][e] += v or []
        if a.me:
            for arm in order:
                if arm != a.me:
                    beat[arm][e].append(order.index(a.me) < order.index(arm))
    n = max(len(v) for v in next(iter(pos.values())).values())
    print(f"== {d.name}: 글 {len(next(iter(pos.values())))}편, 심사자 {n}")
    for arm in sorted(pos, key=lambda q: st.mean(sum(pos[q].values(), []))):
        r = sum(pos[arm].values(), [])
        print(f"{arm:10} 순위 {st.mean(r):.2f}  1등 {r.count(1)}/{len(r)}  점수 {st.mean(sum(pts[arm].values(), [])):.1f}  틀린 곳 {sum(map(len, wrong[arm].values()))}  걸린 문장 {sum(map(len, nag[arm].values()))}  " +
              " ".join(f"{m}:{st.mean(v[arm]):.2f}" for m, v in bym.items()))
    if a.me:
        for arm in beat:
            w = [st.mean(v) for v in beat[arm].values()]
            print(f"  {a.me} 대 {arm}: 이긴 비율 {st.mean(w)*100:.0f}%  점수 차 {boot([st.mean(pts[a.me][e]) - st.mean(pts[arm][e]) for e in pts[a.me]])}")
        if a.verbose:
            for e in sorted(pos[a.me], key=lambda e: -st.mean(pos[a.me][e])):
                print(f"-- {e} 순위 {pos[a.me][e]}\n   걸림: " + " // ".join(nag[a.me][e]) + "\n   틀림: " + " // ".join(wrong[a.me][e]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["write", "rank", "score"]); p.add_argument("folder"); p.add_argument("arm", nargs="?")
    p.add_argument("--skill"); p.add_argument("--only"); p.add_argument("--model", default="opus")
    p.add_argument("--models", default="opus,sonnet,fable"); p.add_argument("--judges", type=int, default=3)
    p.add_argument("--jobs", type=int, default=10); p.add_argument("--seed", type=int, default=1)
    p.add_argument("--tag", default=""); p.add_argument("--me"); p.add_argument("--verbose", "-v", action="store_true")
    a = p.parse_args()
    {"write": write, "rank": rank, "score": score}[a.what](a, Path(a.folder))


if __name__ == "__main__":
    main()
