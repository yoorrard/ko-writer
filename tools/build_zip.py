#!/usr/bin/env python3
"""올릴 파일을 만든다. python3 tools/build_zip.py [나갈 폴더]

  ko-writer.zip               Claude. 스킬 폴더를 통째로 넣는다
  ko-writer-chatgpt.zip       ChatGPT. 맨 위에 폴더 하나
  ko-writer-gemini-grok.zip   Gemini, Grok. 맨 위에 SKILL.md
  chat.md                     스킬을 올릴 수 없는 대화창에 붙이는 한 파일
Claude가 아닌 채팅 앱은 글을 따로 읽어 줄 하위 에이전트를 부르지 못한다. 그래서 chat.md를 스킬 모양으로 싸서 넣는다.
시험 파일과 캐시는 넣지 않는다.
"""
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "ko-writer"
SKILL = ROOT / "skills" / NAME


def pack(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    print(path, f"{path.stat().st_size:,}바이트")


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist")
    out.mkdir(parents=True, exist_ok=True)
    head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    name = re.search(r"^name:\s*(\S+)", head, re.M).group(1)
    desc = re.sub(r"\s+", " ", re.search(r"description:\s*>-\n(.+?)(?=\n\S|\Z)", head, re.S).group(1)).strip()
    assert name == SKILL.name, "폴더 이름과 스킬 이름이 다르다"
    assert len(desc) <= 1024 and not re.search(r"[<>]", desc), "설명이 너무 길거나 꺾쇠괄호가 있다"
    chat = (ROOT / "chat.md").read_text(encoding="utf-8")
    fix = (SKILL / "references/fix.md").read_text(encoding="utf-8")
    assert len(chat) <= 8000, "chat.md가 8천 자를 넘으면 지침 칸에 안 들어간다"
    lost = [x[:30] for x in re.findall(r"^> [전후]: .+", chat, re.M) if x not in fix]
    assert not lost, f"chat.md의 보기가 references/fix.md와 다르다: {lost}"
    pack(out / f"{NAME}.zip", [(str(f.relative_to(SKILL.parent)), f.read_bytes()) for f in sorted(SKILL.rglob("*"))
                               if f.is_file() and "__pycache__" not in f.parts and f.name != "test_check.py"])
    one = f"---\nname: {NAME}\ndescription: >-\n  {desc}\n---\n\n{chat}".encode()
    pack(out / f"{NAME}-chatgpt.zip", [(f"{NAME}/SKILL.md", one)])
    pack(out / f"{NAME}-gemini-grok.zip", [("SKILL.md", one)])
    shutil.copyfile(ROOT / "chat.md", out / "chat.md")
    print(f"설명 {len(desc)}자, chat.md {len(chat):,}자")


if __name__ == "__main__":
    main()
