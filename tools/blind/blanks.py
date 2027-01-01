#!/usr/bin/env python3
"""새로 쓴 글에 [날짜], ○○처럼 남은 빈칸과 '일시: …' 꼴의 이름표 줄을 센다. 모델은 부르지 않는다.

  python3 blanks.py w묶음 갈래 [갈래 ...]
공문, 건의문, 보도 자료의 이름과 연락처는 비워 두는 것이 맞으니 어느 글에 남았는지 함께 본다."""
import re
import sys
from pathlib import Path

BLANK = re.compile(r"\[[가-힣A-Z○ ·/,0-9:~]{1,24}\]|○○|OO|_{2,}")
LABEL = re.compile(r"(?m)^\W*(?:일시|날짜|시간|장소|회비|마감|기한|대상|가격|신청|문의|준비물|참가비|비용|인원|기간)[가-힣 ]{0,5}\W{0,3}[:：]")
NOT = {"[보도자료]", "[보도 자료]"}


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    for arm in sys.argv[2:]:
        files = sorted(Path(sys.argv[1], "out", arm).glob("*.txt"))
        found = {f.stem: [x for x in BLANK.findall(f.read_text(encoding="utf-8")) if x not in NOT] for f in files}
        left = {k: v for k, v in found.items() if v}
        labels = sum(len(LABEL.findall(f.read_text(encoding="utf-8"))) for f in files)
        print(f"{arm}: {len(files)}편, 빈칸 {sum(map(len, left.values()))}곳이 {len(left)}편에, 이름표 {labels}줄")
        for k, v in left.items():
            print("  ", k, ", ".join(sorted(set(v))))


if __name__ == "__main__":
    main()
