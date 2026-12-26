#!/usr/bin/env python3
"""claude.ai에 올릴 스킬 ZIP을 만든다. python3 tools/build_zip.py [나갈 폴더]

ZIP 맨 위에는 스킬 폴더 하나만 둔다. 시험 파일과 캐시는 넣지 않는다.
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "ko-writer"
SKILL = ROOT / "skills" / NAME


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist")
    out.mkdir(parents=True, exist_ok=True)
    head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    name = re.search(r"^name:\s*(\S+)", head, re.M).group(1)
    desc = re.sub(r"\s+", " ", re.search(r"description:\s*>-\n(.+)", head, re.S).group(1)).strip()
    assert name == SKILL.name, "폴더 이름과 스킬 이름이 다르다"
    assert len(desc) <= 1024 and not re.search(r"[<>]", desc), "설명이 너무 길거나 꺾쇠괄호가 있다"
    path = out / f"{NAME}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SKILL.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.name != "test_check.py":
                info = zipfile.ZipInfo(str(Path(NAME) / f.relative_to(SKILL)), (2026, 1, 1, 0, 0, 0))
                info.external_attr = 0o644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes())
    print(path, f"{path.stat().st_size:,}바이트", f"설명 {len(desc)}자")


if __name__ == "__main__":
    main()
