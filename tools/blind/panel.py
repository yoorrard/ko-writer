#!/usr/bin/env python3
"""여러 시점에서 두 글을 견준다. blind.py와 같은 폴더에 둔다.

  python3 panel.py vote  묶음 kow plain,다른갈래 [--only 이름,이름] [--models 2]   시점 다섯이 하나씩 고른다
  python3 panel.py facts 묶음 kow,plain [--only 이름,이름]                        사실 확인 담당 둘이 원문이나 부탁과 맞춘다
  python3 panel.py sum   kow 다른갈래 묶음[:이름,이름] 묶음 ...                     여러 묶음을 합쳐 셈한다

시점: 느낌(평범한 독자), 쓰임(부탁한 사람), 편집(문장 편집자), 받는이(그 글을 실제로 받는 사람), 질림(AI 글에 질린 사람).
사실 확인은 고르기와 따로 한다. 고르는 사람에게는 사실인지 따지지 말라고 하므로, 두 결과를 함께 보아야 한다.
"""
import argparse, re, collections, glob, json, random, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from blind import ask, body, texts

OPEN = "한국어 글 두 편이다. 같은 부탁으로 쓴 것이다. "
CLOSE = " 내용이 사실인지는 따지지 않는다. 비슷해도 하나를 고른다."
WHO = ["이 보고를 받는 사람", "서류를 받아 검토하는 기관 담당자", "벽에 붙은 글을 지나가다 읽는 사람", "알림을 받은 회원", "이 메일을 받는 거래처 담당자",
       "그 일로 피해를 본 손님", "자리에 앉아 이 말을 귀로 듣는 사람", "행사에 와서 이 말을 듣거나 읽는 사람", "피드를 넘기다 이 글을 본 동네 손님",
       "살까 말까 하면서 읽는 손님", "이 자료를 받은 지역 신문 기자", "피드에서 이 글을 본 이웃", "그 업체나 장소를 알아보던 사람", "지원서를 읽고 뽑는 담당자",
       "이 건의를 받아 처리할 담당 공무원", "신문을 펴 든 동네 독자", "소설을 좋아하는 독자", "문집을 펴 든 독자", "이 소식지를 받아 보는 사람", "그 내용을 처음 알아보는 사람"]
VIEW = {
    "느낌": "평범한 한국 사람이 되어 한 번씩 죽 읽어 봐라. 분석하지 말고, 읽는 동안 덜 걸리고 더 사람이 쓴 글 같은 쪽을 고른다.",
    "쓰임": "너는 이 글을 부탁한 사람이다. 바쁜데 둘 가운데 하나를 골라 그대로 내야 한다. 글의 내용이 알찬지, 형식이 그 자리에 맞는지, 말이 자연스러운지를 본다.",
    "편집": "너는 스무 해 넘게 한국어 원고를 고쳐 온 편집자다. 문장마다 군말, 번역투, 어색한 이음, 호응이 어긋난 곳, 뻔한 말을 살피고 손볼 곳이 적은 쪽을 고른다.",
    "받는이": "너는 {who}이다. 읽고 나서 무슨 말인지, 내가 무엇을 하면 되는지 더 잘 알겠고 쓴 사람에게 더 믿음이 가는 쪽을 고른다. 이야기 글이면 끝까지 읽고 싶은 쪽을 고른다.",
    "질림": "너는 요즘 AI가 쓴 글에 질린 사람이다. 매끈하기만 한 말, 틀에 박힌 짜임, 멋 부린 맺음이 보이면 글을 닫는다. 끝까지 읽어 줄 쪽을 고른다.",
}
ANSWER = '답은 JSON 하나만: {"고른 쪽": "가" 또는 "나", "까닭": "한 문장"}'
FACT = """너는 사실 확인 담당이다. {what}와 글을 한 줄씩 맞추어 글이 틀린 곳을 찾는다.
큰것: 그대로 내면 탈이 나는 것. 숫자, 날짜, 이름, 조건, 책임, 약속이 다르거나 없던 것이 생겼다. 꼭 알려야 할 것이 빠졌다. 겪지 않은 일을 겪었다고 했다.
작은것: 뜻이나 단정하는 정도가 조금 달라졌지만 내도 탈은 없다.
표현만 바뀐 것, 빈말과 되풀이를 뺀 것, 글에 필요한 인사와 이음말, 누구나 아는 상식은 적지 않는다. 소설은 부탁과 어긋난 것만 적는다. 같은 잘못은 한 번만 적는다.
답은 JSON 하나만: {{"큰것": ["..."], "작은것": ["..."]}}

[{what}]
{raw}

[글]
{text}"""
MODELS = ("opus", "sonnet", "fable")


def load(t):
    return json.loads(t[t.find("{"):t.rfind("}") + 1])


def vote(d, me, foe, e, v, m):
    f = d / "panel" / f"{me}-{foe}-{e}-{v}-{m}.json"
    if f.exists():
        return
    swap = (int(e[-2:]) + list(VIEW).index(v) + MODELS.index(m)) % 2 == 1  # 앞뒤를 꼭 반반으로 놓는다
    x, y = body(d, e, me), body(d, e, foe)
    x, y = (y, x) if swap else (x, y)
    raw = body(d, e, "raw")
    head = f"[받은 부탁]\n{raw}" if d.name.startswith("w") else f"고쳐 달라고 맡긴 글을 두 가지로 고친 것이다. 맡긴 글은 다음과 같다.\n{raw}"
    q = VIEW[v].format(who=WHO[(int(e[-2:]) - 1) % len(WHO)]) if v == "받는이" else VIEW[v]
    for _ in range(2):
        t, _err = ask(f"{OPEN}{q}{CLOSE}\n{ANSWER}\n\n{head}\n\n[가]\n{x}\n\n[나]\n{y}", m)
        try:
            c = load(t)
            side = c["고른 쪽"].strip()
            assert side in ("가", "나")
        except (ValueError, KeyError, AttributeError, AssertionError):
            continue
        f.write_text(json.dumps({"이김": int((side == "가") != swap), "앞": not swap, "까닭": c.get("까닭", "")}, ensure_ascii=False), encoding="utf-8")
        return


def facts(d, arm, e, m):
    f = d / "facts" / f"{arm}-{e}-{m}.json"
    if f.exists():
        return
    what = "받은 부탁" if d.name.startswith("w") else "원문"
    for _ in range(2):
        t, _err = ask(FACT.format(what=what, raw=body(d, e, "raw"), text=body(d, e, arm)), m)
        try:
            c = load(t)
            assert isinstance(c["큰것"], list) and isinstance(c["작은것"], list)
        except (ValueError, KeyError, AssertionError):
            continue
        f.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
        return


def front(e, foe, v, m, j):
    """우리 글이 앞에 놓였나. 0.11판까지는 앞뒤를 주사위로 정했고 적어 두지 않았다."""
    return j.get("앞", random.Random("/".join((e, foe, v, m))).random() >= .5)


def lean(sets):
    """심사자마다 앞글을 얼마나 더 고르나. opus는 뒤에 놓인 글을 63% 골랐다."""
    n = collections.defaultdict(list)
    for d in {s.partition(":")[0] for s in sets}:
        for f in glob.glob(f"{d}/panel/*.json"):
            x = re.fullmatch(rf"(.+)-([^-]+)-({re.escape(Path(d).name)}\d\d)-(.+)-(\w+)\.json", f.split("/")[-1])
            j = json.load(open(f, encoding="utf-8"))
            if x:
                n[x[5]].append((j["이김"] == 1) == front(x[3], x[2], x[4], x[5], j))
    return {m: st.mean(v) - .5 for m, v in n.items()}


def show(me, foe, sets):
    by, view, tilt = collections.defaultdict(list), collections.defaultdict(list), lean(sets)
    for s in sets:
        d, _, only = s.partition(":")
        for f in glob.glob(f"{d}/panel/{me}-{foe}-*.json"):
            e, v, m = f.split("/")[-1][len(me) + len(foe) + 2:-5].split("-")
            if only and e not in only.split(","):
                continue
            j = json.load(open(f, encoding="utf-8"))
            w = j["이김"] - tilt.get(m, 0) * (1 if front(e, foe, v, m, j) else -1)
            by[d, e].append(w)
            view[v].append(w)
    if not by:
        return print(me, "대", foe, "결과 없음")
    v = [st.mean(x) for x in by.values()]
    r = random.Random(1)
    b = sorted(st.mean(r.choices(v, k=len(v))) for _ in range(4000))
    print(f"{me} 대 {foe}: 글 {len(v)}편 {sum(map(len, by.values()))}표 {st.mean(v):.0%} ({b[100]:.0%}~{b[3900]:.0%}) "
          f"{sum(x > .5 for x in v)}승 {sum(x < .5 for x in v)}패 | " + " ".join(f"{k} {st.mean(view[k]):.0%}" for k in VIEW if view[k]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["vote", "facts", "sum"])
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("rest", nargs="*")
    p.add_argument("--only")
    p.add_argument("--models", type=int, default=1, help="시점마다 모델 몇에게 묻나")
    p.add_argument("--jobs", type=int, default=8)
    a = p.parse_args()
    if a.what == "sum":
        return show(a.a, a.b, a.rest)
    d = Path(a.a)
    names = a.only.split(",") if a.only else texts(d)
    if a.what == "facts":
        (d / "facts").mkdir(exist_ok=True)
        with ThreadPoolExecutor(a.jobs) as pool:
            list(pool.map(lambda j: facts(d, *j), [(arm, e, m) for arm in a.b.split(",") for e in names for m in ("opus", "fable")]))
        for arm in a.b.split(","):
            c = [json.loads(x.read_text(encoding="utf-8")) for e in names for m in ("opus", "fable") if (x := d / "facts" / f"{arm}-{e}-{m}.json").exists()]
            print(f"{d.name} {arm}: 확인 {len(c)}번 큰것 {sum(len(x['큰것']) for x in c)} 작은것 {sum(len(x['작은것']) for x in c)}")
        return
    (d / "panel").mkdir(exist_ok=True)
    todo = [(a.b, foe, e, v, MODELS[(int(e[-2:]) + i + k) % 3]) for foe in a.rest[0].split(",") for e in names for i, v in enumerate(VIEW) for k in range(a.models)]
    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(lambda j: vote(d, *j), todo))
    for foe in a.rest[0].split(","):
        show(a.b, foe, [f"{d}:{','.join(names)}"])


if __name__ == "__main__":
    main()
