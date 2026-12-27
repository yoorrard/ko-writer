#!/usr/bin/env python3
"""두 글을 나란히 놓고 읽는 사람처럼 하나를 고르게 한다. blind.py와 같은 폴더에 둔다.

  python3 pair.py 묶음 kow plain,다른갈래 [--only 이름,이름]

bench.py rank는 지어낸 곳을 깎아서 순위를 매긴다. 사람은 내용과 형식만 보고 고르기도 하니, 여기서는 사실인지 따지지 않게 하고
두 가지를 묻는다. '느낌'은 읽을 때 덜 걸리는 쪽, '쓰임'은 부탁한 사람이 그대로 낼 쪽이다. 모델 셋이 두 물음에 답하니 글 하나에 여섯 표가 나온다.
어느 쪽을 앞에 놓을지는 글마다 섞고, 이미 나온 답은 묶음/pair/에 남는다.
"""
import argparse, collections, json, random, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from blind import ask, body, texts

OPEN = "한국어 글 두 편이다. 같은 부탁으로 쓴 것이다. "
CLOSE = " 내용이 사실인지는 따지지 않는다. 비슷해도 하나를 고른다."
ASK = {
    "느낌": OPEN + "평범한 한국 사람이 되어 한 번씩 죽 읽어 봐라. 분석하지 말고, 읽는 동안 덜 걸리고 더 사람이 쓴 글 같은 쪽을 고른다." + CLOSE,
    "쓰임": OPEN + "너는 이 글을 부탁한 사람이다. 바쁜데 둘 가운데 하나를 골라 그대로 내야 한다. 글의 내용이 알찬지, 형식이 그 자리에 맞는지, 말이 자연스러운지를 본다." + CLOSE,
}
ANSWER = '답은 JSON 하나만: {"고른 쪽": "가" 또는 "나", "까닭": "한 문장"}'
MODELS = ("opus", "sonnet", "fable")


def pick(d, me, foe, e, q, m):
    """me가 뽑히면 1, foe가 뽑히면 0, 답을 두 번 못 읽으면 None."""
    f = d / "pair" / f"{me}-{foe}-{e}-{q}-{m}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))["이김"]
    swap = random.Random("/".join((e, foe, q, m))).random() < .5
    x, y = body(d, e, me), body(d, e, foe)
    if swap:
        x, y = y, x
    raw = body(d, e, "raw")
    head = f"[받은 부탁]\n{raw}" if d.name.startswith("w") else f"고쳐 달라고 맡긴 글을 두 가지로 고친 것이다. 맡긴 글은 다음과 같다.\n{raw}"
    for _ in range(2):
        t, _err = ask(f"{ASK[q]}\n{ANSWER}\n\n{head}\n\n[가]\n{x}\n\n[나]\n{y}", m)
        try:
            c = json.loads(t[t.find("{"):t.rfind("}") + 1])
            side = c["고른 쪽"].strip()
            assert side in ("가", "나")
        except (ValueError, KeyError, AttributeError, AssertionError):
            continue
        won = int((side == "가") != swap)
        f.write_text(json.dumps({"이김": won, "까닭": c.get("까닭", "")}, ensure_ascii=False), encoding="utf-8")
        return won
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("set", type=Path)
    p.add_argument("me")
    p.add_argument("foes")
    p.add_argument("--only")
    p.add_argument("--jobs", type=int, default=8)
    a = p.parse_args()
    (a.set / "pair").mkdir(exist_ok=True)
    names, foes = a.only.split(",") if a.only else texts(a.set), a.foes.split(",")
    todo = [(foe, e, q, m) for foe in foes for e in names for q in ASK for m in MODELS]
    with ThreadPoolExecutor(a.jobs) as pool:
        won = list(pool.map(lambda j: pick(a.set, a.me, *j), todo))
    for foe in foes:
        by, byq, miss = collections.defaultdict(list), collections.defaultdict(list), 0
        for (o, e, q, _m), w in zip(todo, won):
            if o != foe:
                continue
            if w is None:
                miss += 1
                continue
            by[e].append(w)
            byq[q].append(w)
        v = [st.mean(x) for x in by.values()]
        if not v:
            print(a.me, "대", foe, "답이 없다")
            continue
        r = random.Random(1)
        b = sorted(st.mean(r.choices(v, k=len(v))) for _ in range(4000))
        print(f"{a.set.name} {a.me} 대 {foe}: 뽑힌 비율 {st.mean(v):.0%} (95% {b[100]:.0%}~{b[3900]:.0%}) "
              f"글로 세면 {sum(x > .5 for x in v)}승 {sum(x < .5 for x in v)}패 {sum(x == .5 for x in v)}무 | "
              + " ".join(f"{q} {st.mean(x):.0%}" for q, x in byq.items()) + (f" | 못 읽음 {miss}" if miss else ""))


if __name__ == "__main__":
    main()
