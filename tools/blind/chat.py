#!/usr/bin/env python3
"""대화창처럼 도구 없이 한 번에 쓴다. 지침을 앞에 붙이고 '## 글' 아래를 거둔다.

  python3 chat.py 묶음 갈래 ../../chat.md opus 8     지침 자리에 -를 쓰면 지침 없이 쓴다
"""
import re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from blind import ask, texts
d, arm, guide, model = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
o = d / "out" / arm; o.mkdir(parents=True, exist_ok=True); full = d / "full" / arm; full.mkdir(parents=True, exist_ok=True)
def one(e):
    if (o / f"{e}.txt").exists(): return
    job = re.sub(r"\n\n---\n\[[^\]]*\] ", "\n\n", (d / f"in/{e}.txt").read_text().strip())
    p = job + "\n\n답은 글 본문만 낸다. 되물을 수 없으니 바로 쓴다. 설명은 붙이지 않는다." if guide == "-" else Path(guide).read_text() + "\n\n===== 여기부터 사용자의 부탁 (되물을 수 없으니 바로 쓴다) =====\n" + job
    t, err = ask(p, model)
    (full / f"{e}.txt").write_text(t)
    m = re.split(r"^#+\s*글\s*$|^\*\*#*\s*\[?글\]?\*\*\s*$|^\[글\]\s*$", t, flags=re.M)
    t = m[-1] if len(m) > 1 else t
    t = re.split(r"^[#*\s]*확인할 것", t, flags=re.M)[0].strip().strip("-").strip()
    if len(t) > 80: (o / f"{e}.txt").write_text(t + "\n")
    else: print("짧음", e, len(t), err[:80])
with ThreadPoolExecutor(int(sys.argv[5]) if len(sys.argv) > 5 else 10) as p: list(p.map(one, texts(d)))
