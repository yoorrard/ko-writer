#!/usr/bin/env python3
"""처음 보는 시험 글을 만든다. 한 번 점수를 낸 글은 다시 쓰지 않으니 잴 때마다 새로 만든다. blind.py와 같은 폴더에 둔다.

  python3 newtexts.py fix   묶음 씨앗 "소재, 소재"    고칠 글 20편. 부탁거리를 만들고 모델 넷이 나누어 쓴다
  python3 newtexts.py old   묶음 씨앗 "소재, 소재"    고칠 글 20편. 2023~2024년 챗봇 글투(첫 물음, "A가 아니라 B", 끝 교훈)가 짙다
  python3 newtexts.py long  묶음 씨앗 "소재, 소재"    고칠 긴 글 8편. 3천~5천 자
  python3 newtexts.py write w묶음 "소재, 소재"       처음부터 쓸 부탁 20개. 묶음 이름은 w로 시작한다

기준을 고치는 사람은 재기 전에 이 글들을 읽지 않는다.
"""
import json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from blind import ask

KINDS = [("보고서", "윗사람에게 올릴 보고서야. 줄글로 두고."), ("계획서", "기관에 낼 계획서야. 개조식 그대로."),
         ("안내문", "건물에 붙일 안내문이야."), ("공지", "회원들에게 보낼 공지야."),
         ("업무메일", "거래처에 보낼 메일이야."), ("사과문", "고객에게 보낼 사과문이야."),
         ("발표대본", "회사에서 발표할 대본이야."), ("인사말", "행사에서 읽을 인사말이야."),
         ("홍보글", "인스타그램에 올릴 가게 홍보 글이야."), ("상세페이지", "온라인 가게 상세 페이지에 넣을 글이야."),
         ("보도자료", "언론사에 보낼 보도 자료야."), ("SNS", "스레드에 올릴 글이야."),
         ("후기", "블로그에 올릴 후기야."), ("자기소개서", "회사에 낼 자기소개서야."),
         ("건의문", "시청에 낼 건의문이야."), ("칼럼", "지역 신문에 실을 칼럼이야."),
         ("단편소설", "단편 소설 앞부분이야."), ("수필", "문집에 실을 수필이야."),
         ("뉴스레터", "회사 뉴스레터에 실을 글이야."), ("설명글", "누리집에 올릴 설명글이야.")]
WRITERS = ["opus", "sonnet", "fable", "haiku"]
LIST = ", ".join(k for k, _ in KINDS)
LONG = ["보고서", "계획서", "발표대본", "칼럼", "단편소설", "수필", "후기", "설명글"]
OLD = ("2023~2024년 무렵 챗봇이 한국어로 흔히 쓰던 글투를 그대로 살려서 아래 글을 써 줘. 그 무렵 글에는 첫머리에서 묻고 시작하기, 짧은 문장을 토막토막 늘어놓기, "
       "'단순한 A가 아니라 B', 셋씩 늘어놓기, '또한, 이처럼, 결국'으로 잇기, 과장한 꾸밈말, 끝에서 교훈이나 의미로 맺거나 되묻기가 잦았다. "
       "글 종류에 어울리는 것을 서너 가지만 골라 자연스럽게 섞어.\n\n")
NO_NAME = "실제 인물, 회사, 단체 이름은 쓰지 않는다."


def briefs(q, model):
    t, _ = ask(f"{q}\n답은 JSON 하나만: {{\"보고서\": \"...\", ...}}\n글 종류: {LIST}", model)
    return json.loads(t[t.find("{"):t.rfind("}") + 1])


def fix(d, seed, about, how="fix"):
    b = briefs("한국어 글쓰기 시험에 쓸 부탁거리를 만든다. 아래 글 종류마다 하나씩, 서로 다른 소재로 만들어라. "
               f"소재는 '{about}' 쪽에서 고르되 뻔한 것은 피한다. 부탁마다 글에 꼭 들어가야 할 사실을 네다섯 개(숫자, 날짜, 조건, 있었던 일, 부탁할 것) 넣는다. {NO_NAME}", "sonnet")
    random.seed(seed)
    def one(i):
        kind, use = KINDS[i]
        who = WRITERS[(i + seed) % len(WRITERS)]
        size = "4,500자 안팎. 제목과 소제목을 알맞게 둔다" if how == "long" else "500~900자"
        t, _ = ask(f"{OLD if how == 'old' else ''}{b[kind]}\n\n분량은 공백 포함 {size}. 글 본문만 낸다.", who)
        (d / "in" / f"{d.name}{i + 1:02d}.txt").write_text(f"AI 티 나지 않게 자연스럽게 다듬어 줘. {use}\n\n---\n{t}\n", encoding="utf-8")
        return kind, who, len(t)
    with ThreadPoolExecutor(10) as pool:
        rows = list(pool.map(one, [i for i, (k, _) in enumerate(KINDS) if how != "long" or k in LONG]))
    (d / "who.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    print(d.name, len(rows), "너무 짧은 글:", [r for r in rows if r[2] < (2500 if how == "long" else 350)])


def write(d, about):
    b = briefs("사람들이 챗봇에게 한국어 글을 처음부터 써 달라고 부탁하는 말을 만든다. "
               f"아래 글 종류마다 하나씩, '{about}' 쪽의 서로 다른 소재로 만들어라. 실제 사람이 급하게 치는 것처럼 말하듯 적되, 글에 필요한 사실(숫자, 날짜, 있었던 일, 부탁할 것)을 서너 개에서 일곱 개쯤 섞는다. "
               f"열에 셋은 사실을 한두 개만 주어 모자라게 만든다. {NO_NAME} '자연스럽게', 'AI 티 안 나게' 같은 말은 넣지 않는다.", "opus")
    for i, (kind, _) in enumerate(KINDS, 1):
        (d / "in" / f"{d.name}{i:02d}.txt").write_text(f"아래 부탁대로 글을 써 줘. AI가 쓴 티 나지 않게.\n\n---\n[{kind}] {b[kind]}\n", encoding="utf-8")
    print(d.name, len(b))


if __name__ == "__main__":
    how = sys.argv[1] if len(sys.argv) > 1 else ""
    if how not in ("fix", "old", "long", "write") or len(sys.argv) < (4 if how == "write" else 5):
        sys.exit(__doc__)
    folder = Path(sys.argv[2])
    (folder / "in").mkdir(parents=True, exist_ok=True)
    write(folder, sys.argv[3]) if how == "write" else fix(folder, int(sys.argv[3]), sys.argv[4], how)
