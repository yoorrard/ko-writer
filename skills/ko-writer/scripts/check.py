#!/usr/bin/env python3
"""ko-writer 검사 프로그램. 의심스러운 곳만 알려 주고 글은 고치지 않는다.

쓰는 법
  python3 check.py 글.txt                      한 편 검사
  python3 check.py 고친글.txt --before 원문.txt   원문과 숫자, 조건, 인용 대조까지
  cat 글.txt | python3 check.py -               붙여 넣은 글 검사
  --kind auto|prose|outline|casual             글 꼴. casual은 블로그, SNS, 소설. 기본은 알아서 가림
  --json                                       기계가 읽는 꼴로 출력

결과는 '고칠 것'과 '살필 것'으로 나뉜다. '살필 것'은 읽어 보고 괜찮으면 둔다.
파이썬 표준 라이브러리만 쓴다.
"""
import argparse
import datetime
import json
import math
import re
import sys
from collections import Counter

OPEN, CLOSE = "“‘「『(（[《〈", "”’」』)）]》〉"
PAIR = dict(zip(OPEN, CLOSE))
BULLET = re.compile(
    r"^\s*(?:[-*•·∙▪■□◆◇○●◦ㅇ▶▷►☞※❍✓✔]+\s+|[□○●■◆◇◦※▶▷❍]|"
    r"\d{1,2}[.)]\s+(?!\d)|[가-하][.)]\s+|\(\d{1,2}\)\s*|\([가-하]\)\s*|[①-⑳㉮-㉻]\s*|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+[.\s]\s*)")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u26FF\u2700-\u27BF\u2B50\u2B55]")


# ---------- 글자와 어미 ----------

def jong(ch):
    """받침 번호. 한글이 아니면 -1, 받침이 없으면 0 (ㄴ 4, ㄹ 8, ㅁ 16, ㅂ 17)."""
    code = ord(ch) - 0xAC00
    return code % 28 if 0 <= code < 11172 else -1


def tail(sentence):
    """문장 끝의 부호, 닫는 괄호, 이모지를 떼어 낸다."""
    s = EMOJI.sub("", sentence).replace("\ufe0f", "").strip()
    s = re.sub(r"[ㄱ-ㅎㅏ-ㅣ\s]+$", "", s)          # ㅠㅠ, ㅋㅋ
    s = re.sub(r"\s*[(（][^()（）]*[)）](?=[.!?…~]*$)", "", s)
    return re.sub(r"[\s.!?…~,:;\"'”’」』)）\]》〉*_]+$", "", s)


NOT_VERB = ("처음", "다음", "마음", "모임", "그림", "책임", "게임", "나눔", "알림", "웃음", "얼음", "믿음", "걸음",
            "보관함", "우편함", "사물함", "편지함", "신청함", "수거함", "명함", "울림", "열림", "떨림", "신임", "연임", "후임", "전임", "담임")


def ending(sentence):
    """(어미 이름, 높임). 높임은 합쇼, 해요, 해라, 반말, 명사, 그밖."""
    s = tail(sentence)
    if not s:
        return "", "그밖"
    if re.search(r"\?[\"'”’」』)）]*$", sentence.strip()) and s.endswith("가요") and len(s) > 2:
        return "-나요", "해요"               # 신가요, 인가요. '가요(노래)'와 가르려고 물음표를 본다
    if s.endswith("까") and len(s) > 1 and jong(s[-2]) == 8:
        return "-ㄹ까", "그밖"               # 혼자 묻는 말은 어느 말투에나 나온다
    if jong(s[-1]) < 0:                      # 숫자나 로마자로 끝남
        return "명사", "명사"
    if s.endswith(("니다", "니까", "시다")) and len(s) >= 3 and jong(s[-3]) == 17:
        return {"니다": "-습니다", "니까": "-습니까", "시다": "-ㅂ시다"}[s[-2:]], "합쇼"
    if s.endswith(("십시오", "십시요")):
        return "-십시오", "합쇼"
    if s.endswith(("죠", "지요")):
        return "-지요", "해요"
    if s.endswith("요") and not s.endswith(("필요", "중요", "주요", "수요", "개요", "소요", "가요", "동요", "강요")):
        for key in ("거든요", "니까요", "더라고요", "는데요", "군요", "네요", "까요", "나요", "고요", "세요"):
            if s.endswith(key):
                return "-" + key, "해요"
        return "-어요", "해요"
    if s.endswith("다"):
        return "-다", "해라"
    if re.search(r"(?:하|말|두|놓|않|되|쓰|(?<![초제])보|(?<![참평])가|어나)자$", s):
        return "-자", "해라"                 # 해 보자, 하지 말자. '참가자, 제보자'는 명사라 뺀다
    if re.search(r"(?:[아어여해마말하]|거|[어떠]나)라$", s) or re.search(r"[가-힣]냐$", s):
        return "-라", "해라"
    if s.endswith(("는가", "은가", "던가", "인가")):
        return "-는가", "해라"
    if s.endswith(("거든", "잖아", "더라", "했어", "였어", "었어", "았어", "겠어", "이야", "거야", "할게", "구나", "겠지", "이지", "했지", "었지", "았지")):
        return "반말", "반말"
    if s[-1] in "함됨임음짐림남옴줌봄킴침핌씀둠룸" and not s.endswith(NOT_VERB):
        return "-음", "명사"
    return "명사", "명사"


FRAGMENT = re.compile(r"(부터|까지|에서|에게|께|든지|든가|라든지|라든가|한해서?|위해서?|통해서?|대해서?|경우에?|때문에|만큼|처럼|으로|로|면서|지만|는데|니까|하고|이며|하며|아서|어서|해서)$")


# ---------- 문장 나누기 ----------

def split_sentences(text):
    """마침표에서 문장을 나눈다. 따옴표와 괄호 안, 날짜와 소수점에서는 나누지 않는다."""
    out, buf, stack, straight, i = [], [], [], {"\"": False, "'": False}, 0
    while i < len(text):
        ch = text[i]
        buf.append(ch)
        if ch in PAIR:
            stack.append(PAIR[ch])
        elif stack and ch == stack[-1]:
            stack.pop()
        elif ch == "\"" or (ch == "'" and (straight["'"] or i == 0 or not text[i - 1].isalnum())):
            straight[ch] = not straight[ch]
        elif ch in ".!?…" and not stack and not any(straight.values()):
            while i + 1 < len(text) and text[i + 1] in ".!?…~":
                i += 1
                buf.append(text[i])
            nxt = text[i + 1] if i + 1 < len(text) else " "
            if ch == "." and re.search(r"(?<![A-Za-z])[A-Z]\.$", "".join(buf)) and nxt != "\n":
                i += 1                       # John F. Kennedy
                continue
            word = "".join(buf).split()[-1] if "".join(buf).split() else ""
            number_dot = ch == "." and re.fullmatch(r"[(~‘’'\"]*[\d.,~]+\.", word)
            after = text[i + 1:].lstrip()[:1]
            if number_dot and (after.isdigit() or after in ("(", "~", "까", "부")):
                i += 1
                continue
            if nxt.isspace() or EMOJI.match(nxt):
                out.append("".join(buf).strip())
                buf = []
        i += 1
    rest = "".join(buf).strip()
    if rest:
        out.append(rest)
    return [s for s in out if re.search(r"[가-힣A-Za-z0-9]", s)]


def parse(text, kind="auto"):
    """줄마다 줄글, 목록, 제목, 표로 가린다. 줄글만 문장으로 나눈다."""
    text = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    text = re.sub(r"!\[[^\]\n]*\]\([^)\n]*\)", "", text)
    prose, items = [], []
    for no, raw in enumerate(text.splitlines(), 1):
        line = re.sub(r"^\s*>\s?", "", raw).strip()
        if not line or re.fullmatch(r"[-=*_\s|:]+", line):
            continue
        if line.startswith("|") or "\t" in line or line.startswith("#"):
            items.append((no, "표·제목", line))
        elif BULLET.match(line):
            mark = BULLET.match(line).group(0).strip()
            items.append((no, "목록" + re.sub(r"[\d가-하①-⑳㉮-㉻ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+", "1", mark), BULLET.sub("", line, count=1)))
        elif kind == "outline":
            items.append((no, "목록", line))
        else:
            sents = split_sentences(line)
            closed = re.search(r"[.!?…][\"'”’」』)）\]]*\s*$", EMOJI.sub("", line).strip())
            level = ending(sents[-1])[1] if sents else "명사"
            if len(sents) == 1 and not closed and (level == "명사" or len(line) < 25):
                items.append((no, "제목", line))
            else:
                prose.append((no, sents))
    return prose, items


# ---------- 단어 ----------

FIX = [
    (r"(?:되어|돼|보여|쓰여|불려|잊혀|나뉘어|믿겨|읽혀|담겨|닫혀|열려)[지진질집짐져졌]", "이중 피동", "'되다', '보이다', '쓰이다'처럼 한 번만"),
    (r"에 있어서(?:의|도|는)|[는함]\s?(?:데|에) 있어(?:서)?|에 있어,", "번역투 '~에 있어서'", "'~에서', '~할 때'"),
    (r"[을를] 필요로 (?:하|한|합|했|할)", "번역투 '~을 필요로 하다'", "'~이 필요하다', '~이 있어야 한다'"),
    (r"(?:하는|되는|는) 것이 (?:불)?가능(?:하|한|합|할|해)", "번역투 '~하는 것이 가능하다'", "'~할 수 있다'"),
]
# (꼴, 이름, 도움말, 몇 번부터 알릴지)
LOOK = [
    (r"에 있어서(?!의|도|는)", "'~에 있어서'", "'~에서'로 바꿔 본다. 정말 있다는 뜻이면 둔다", 1),
    (r"에 의(?:해|하여|한)(?![가-힣])", "'~에 의해'", "법령·기관 근거면 둔다. 사람이 한 일이면 사람을 주어로", 1),
    (r"오롯이|여정|발걸음|한 걸음|비로소|(?<![가-힣])결이 (?:다[르른릅]|맞는|비슷|고운|같)", "뜻이 옅은 꾸밈말", "빼고 읽어 본다", 1),
    (r"(?:서로|마음|관계|사람|하루|말|문장)의 온도|(?:일상|하루|마음|삶)에 [^.?!\n]{0,12}스며|쉼표를 (?:찍|선물|건네)", "감성으로 흐린 말", "실제로 하는 일을 쓴다. 정말 물이 스미거나 문장부호 이야기면 둔다", 1),
    (r"놀랍게도|무려", "대신 놀라는 말", "빼고 읽어 본다", 1),
    (r"(?:것|뜻|말|얘기|이야기|건|게)[은이도]? 아(?:니다|닙니다|니에요|니라)[.,]?(?=\s|$)", "하지 않은 말을 미리 막기", "그렇게 오해할 사람이 정말 있을 때만 둔다", 1),
    (r"(?:두|세|네|다섯) 가지(?:이다|다|입니다|예요|이에요)[.]", "개수부터 알리기", "바로 첫째 이야기를 시작해 본다", 1),
    (r"(?<!\S)(?:첫|둘|셋|넷|다섯)째(?=[,는로 ])", "'첫째, 둘째'로 나누기", "정말 따로 떨어진 항목이면 두고, 이어지는 이야기면 풀어 쓴다", 3),
    (r"(?:면|서|은|는|유|법|과)\?(?=\s)", "토막 물음", "묻고 바로 답하는 틀이면 답만 쓴다", 1),
    (r"[을ㄹ를할될일] 뿐(?:이다|입니다|이에요)[.]", "'~일 뿐이다'로 맺기", "명언처럼 맺으려고 쓴 것이면 뺀다", 1),
    (r"^(?:물론(?:입니다|이죠|이지요)|네, )|^(?:아래는|다음은) [^\n]{2,40}(?:입니다|드립니다)[.:!]?$|(?:원하시면|필요하시면) [^\n]{0,40}(?:드리겠습니다|드릴게요|드릴 수 있|말씀해 주세요|알려 주세요)", "챗봇이 답한 흔적", "글에 섞인 응대 문구면 지운다", 1),
    (r"\*\*[^*\n]+\*\*|^#{1,4} ", "마크다운 기호", "그대로 붙여 넣을 글이면 기호를 뺀다", 1),
    (r"○○+|OOO|\[[가-힣 ]{2,14}\](?!\()", "채우지 않은 곳", "채울 말을 묻거나 '확인할 것'에 적는다", 1),
    (r"시사(?:하는 바|점|한다|합니다|했다)|[고라]고 할 수 있(?:다|습니다|어요|겠)", "힘 뺀 결론", "무엇을 뜻하는지 바로 쓴다", 1),
    (r"(?<=[가-힣])(?:[\u4e00-\u9fff\u3041-\u3096\u30a1-\u30fa]{2,8}|(?![社氏君故中美日韓北前現新舊])[\u4e00-\u9fff])(?=[가-힣])|(?<=[가-힣] )[\u4e00-\u9fff]{2,8}(?=[가-힣])", "한글에 섞인 한자", "모델이 섞어 쓴 실수면 한글로 고친다. 이름이나 일부러 쓴 한자면 둔다", 1),
    (r"단순(?:한|히) [^.?!\n]{1,30}?(?:아니라|아닌|넘어)|[가-힣]+[을를] 넘어[ ,]", "'A가 아니라 B' 틀", "B만 쓰면 되는지 본다", 1),
    (r"의 몫", "'~의 몫'", "'~가 하면 된다'처럼 사람이 하는 말로", 1),
    (r"[—–]", "줄표", "문장을 나누거나 앞으로 넣는다", 1),
    (r"(?:^\s*|(?<=[.!?] ))단,? [^.?!\n]{2,60}[.!]|(?<!\S)다만,? [^.?!\n]{0,40}(?:한해서?|경우에?|제외)(?:요)?[.!]", "뒤에 붙은 조건", "조건을 앞 문장 앞으로", 1),
    (r"때문(?:입니다|이다|이에요|이었다|이었습니다)[.]", "뒤에 붙은 이유", "이유를 앞으로 옮겨 묶어 본다. 이유가 하려는 말이면 둔다", 2),
    (r"(?:이유|까닭|원인)[은는] [^.?!\n]{1,60}(?:에|데) 있(?:다|습니다|어요)", "'~한 이유는 ~에 있다' 틀", "'~해서 ~하다'로 풀어 본다", 1),
    (r"관련하여 연락드|무궁한 발전", "정해진 인사말과 예고", "용건을 바로 쓰고 인사는 하나만", 1),
    (r"[이가] (?:불)?가능(?:합니다|하다|해요)", "'~이 가능하다'", "'~할 수 있다', '~할 수 없다'로 바꿔 본다", 2),
    (r"(?:것은|점은|이유는) [^.?!\n]{3,60}(?:것|때문)(?:이다|입니다|이에요|이죠)", "'~하는 것은 ~이다' 틀", "서술어로 풀어 본다", 1),
    (r"(?<!\S)(?:왜냐하면|이는|이러한|이처럼|이를 (?:통해|위해)|이에(?: 따라)?|즉|결국)(?=[ ,])", "앞말을 다시 말하는 첫머리", "앞 문장과 묶을 수 있는지 본다", 2),
    (r"(?<!\S)(?:또한|그리고|따라서|하지만|그러나|한편|더불어|아울러)(?=[ ,])", "이음말", "먼저 묶고, 필요한 데만 남긴다", 3),
    (r"(?:것|일|점|태도|자세|노력)[이도은] (?:매우 |가장 |무엇보다 |특히 |더욱 )?(?:중요|필수적)(?:합니다|하다|해요|입니다|이다|이에요)[.!]"
     r"|(?:중요한|핵심적인|결정적인|중추적인|필수적인) 역할|[이가은는] (?:매우 |가장 |무엇보다 |특히 |더욱 )?(?:중요합니다|중요하다|중요해요)[.!]|의 중요성[을이은]|[가-힣]*필수적(?:입|이|인)|선택이 아닌 필수",
     "중요하다고만 말하기", "왜 중요한지, 안 하면 어떻게 되는지 쓴다. 쓸 말이 없으면 뺀다", 1),
    (r"완벽(?:한|하게)|압도적|혁신적|획기적|독보적|폭발적|극대화|놀라운|눈부신|무한한|궁극|진정한|진정으로|잊지 못할|강렬한|탁월한|깊은 (?:울림|감동|여운|인상|통찰)"
     r"|(?:영감|감동|울림|여운|매력|즐거움)[을를] (?:주|준|줍|선사|전하|전합|전달|남기|남긴|더하|안겨)|사로잡|매료|[을를] 선사|새로운 (?:지평|차원)|패러다임", "과장하는 꾸밈말", "빼거나, 무엇이 얼마나 그런지 쓴다", 2),
    (r"[을를] 제공(?:합니다|한다|하며|하고|해요)|역할을 (?:합니다|한다|하며|하고|해요)|[을를] 의미(?:합니다|한다|해요)", "'제공한다, 역할을 한다, 의미한다'",
     "'주다, 하다, ~라는 뜻이다'처럼 바로 말한다", 2),
    (r", 그리고 (?=[가-힣])", "'A, B, 그리고 C'", "영어식 늘어놓기다. 'A와 B, C'로 쓴다", 1),
    (r"(?<!\S)(?:또한|특히|결론적으로|마지막으로|따라서|하지만|그러나|그리고|나아가|더불어|이처럼|이를 통해|예를 들어|결국|즉|한편|동시에|반면|무엇보다),", "이음말 뒤마다 쉼표",
     "쉼표를 빼고, 이음말도 없어도 되면 뺀다", 2),
    (r"(?<!\S)(?:결론적으로|요약하자면|정리하자면|종합하자면|종합하면)(?=[ ,])|^\W*(?:결론|마무리|맺음말)\W*$", "맺음을 알리는 말", "앞말을 다시 하는 문단이면 통째로 뺀다. 보고서의 결론은 둔다", 1),
    (r"[가-힣]{2,}적(?:인|으로|이고) ", "'-적인, -적으로'가 줄줄이", "빼고 읽어 본다. 꼭 있어야 하면 어떻게 했는지로 바꾼다", 6),
    (r"(?<![가-힣])특정(?:한)? [가-힣]", "'특정 ~'", "어느 것인지 쓴다. 모르면 뺀다", 2),
    (r"마치 ", "'마치 ~처럼'이 되풀이됨", "하나만 남긴다", 2),
    (r"(?<=[가-힣]) 속에서(?! 나)", "'~ 속에서'", "'~에서', '~할 때'로 바꿔 본다. 정말 안쪽이면 둔다", 2),
    (r"^\s*(?:[-*•]|\d+[.)]|\*\*)\s*\**(?!\s)[^:\n*]{2,30}\**\s*:\**\s*[^\n]{12,}(?:다|요)[.]\s*$", "줄마다 '이름: 설명 문장'", "이어지는 이야기면 줄글로 푼다. 하나씩 찾아볼 항목이거나 원래 개조식이면 둔다", 3),
    (r"[가-힣]\((?:[A-Z][A-Za-z\- ]{2,}|[a-z][a-z\- ]{3,})\)", "영어를 괄호로 덧붙이기", "읽는 사람이 찾아볼 말에만 남긴다", 3),
    (r"다양한", "'다양한'이 되풀이됨", "몇 가지인지, 무엇무엇인지 쓴다. 모르면 뺀다", 2),
    (r"특별한|소중한|의미 있는|새로운|체계적(?:인|으로)|지속적(?:인|으로)|효과적(?:인|으로)|적극적(?:인|으로)", "아무 데나 붙는 꾸밈말", "몇 가지인지, 어떻게 하는지 쓰거나 뺀다", 3),
    (r"[을를] 통(?:해|하여|한)", "'~를 통해'", "'~로', '~해서'로 바꿀 수 있는지 본다", 3),
    (r"에 대(?:해|하여|한)", "'~에 대해'", "'~을'로 바꿀 수 있는지 본다", 4),
    (r"(?<!줄)(?:을|를|이|가|로) (?:잇|이어지|이어진|이어질|이어 주|이어줍)", "'잇다, 이어지다'", "비유면 실제로 한 일을 쓴다", 2),
    (r"담(?:았|아 낸|아낸|긴|겨)|녹여|드러(?:나|냅|낸|났)|엿보", "'담다, 드러나다'", "무엇이 어떻게 되었는지 쓴다", 2),
    (r"[을를] (?:가지고|갖고) 있", "'~를 가지고 있다'", "'~이 있다', '~하다'로", 1),
]


# 겪은 일과 마음을 쓰는 글(블로그, SNS, 소설)에서만 보는 버릇. 사람 블로그 글에서는 백 편에 한 편쯤 울린다.
STORY = [
    (r"착각(?:이었|이라는|임을)|(?:줄(?:만)? 알았|생각했)(?:는데|지만|던)[^.?!\n]{0,60}(?:[였었]다|거[다였]|였[어습]|이다|이었[어습]|것 같다)", "착각했다가 깨닫는 틀",
     "정말 잘못 알고 있던 사실이면 둔다. 교훈을 뒤집어 말한 것이면 뺀다", 1),
    (r"멈[추췄칫춘]|한참|말없이|아무 말|별말|가만히|물끄러미|대답 대신|대답하지 않", "멈추고, 한참 보고, 말이 없음", "그때 실제로 한 일만 남긴다", 2),
]
CALL = re.compile(r"(?:여러분|다들|혹시|님들|(?:사람|분)들?(?:은|는|이|도|,)?(?= ))[^.?!\n]{0,50}\?|댓글로|(?:경험|의견|생각)[을를]? ?[^.?!\n]{0,14}(?:나눠|들려|알려|듣고)")


def is_casual(text):
    """ㅋㅋ, ㅠㅠ나 한글 해시태그가 있으면 편하게 쓴 글로 본다."""
    return bool(re.search(r"[ㅋㅎㅠㅜ]|(?:^|\s)#[가-힣]", text))


def last_words(text, n=3):
    body = re.sub(r"(?:\s*#\S+)+\s*$", "", text.strip())
    parts = [p for p in re.split(r"(?<=[.?!])\s+|\n+", body) if re.search("[가-힣]", p)]
    return " ".join(parts[-n:])


SPELL = (r"몇일|됬|되요(?=[\s.!?,)]|$)|뵈요|어떻해|금새(?=\s)|오랫만|왠만|웬지|설겆이|(?<=[을를]\s)할수(?=\s?[있없])|(?<=[가-힣])[을를]수(?=\s?[있없])",
         "맞춤법", "며칠, 됐, 돼요, 봬요, 어떡해, 금세, 오랜만, 웬만, 왠지, 설거지, '할 수 있'")
LONG = 2000         # 횟수를 세는 규칙의 문턱은 이보다 짧은 글로 정했다. 더 길면 길이에 맞춰 올린다


def find_words(text, more=()):
    fix, look = [], []
    scale = max(1.0, len(text) / LONG)
    lines = text.splitlines()
    for rules, box in ((FIX, fix), (LOOK + [SPELL] + list(more), look)):
        for rule in rules:
            pat, name, tip = rule[:3]
            need = rule[3] if len(rule) > 3 else 1
            need = need if need == 1 else math.ceil(need * scale)
            hits = [(no, m.group(0).strip()) for no, ln in enumerate(lines, 1) for m in re.finditer(pat, ln)]
            if len(hits) >= need:
                words = ", ".join(dict.fromkeys(h[1][:24] for h in hits[:5]))
                box.append({"줄": sorted({h[0] for h in hits})[:8], "이름": name, "본 말": words,
                            "번": len(hits), "도움말": tip})
    names = {x["이름"] for x in look}
    if "이음말 뒤마다 쉼표" in names:        # 같은 곳을 두 번 알리지 않는다
        look = [x for x in look if x["이름"] != "이음말"]
    return fix, look


# '~하면'이 든 문장. '장면, 반면'처럼 '면'으로 끝나는 이름씨와 '그러면, 아니면'은 세지 않는다.
IF = re.compile(r"(?<![가-힣])(?!(?:반|측|표|화|정|전|장|국|지|뒷|앞|옆|단|수|직|내|외|방|일|이|냉|라|쫄|그러|아니|왜냐하)면[ ,])[가-힣]*[가-힣]면(?=[ ,])")
CAN = re.compile(r"수(?:도|가)? 있(?:습니다|다|어요|죠|지요|을 것(?:입니다|이다)|을 거예요)[.!)\"'”’]*$")
DAY = re.compile(r"(?:(\d{4})\s?[년.]\s*)?(\d{1,2})\s?[월.]\s*(\d{1,2})\s?[일.]?,?\s*(?:\(([월화수목금토일])(?:요일)?\)|([월화수목금토일])요일)")


def weekdays(text, today=None):
    """날짜 옆에 적은 요일이 맞는지 본다. 해가 없으면 오늘과 가장 가까운 해로 본다."""
    today = today or datetime.date.today()
    fix, look = [], []
    for no, ln in enumerate(text.splitlines(), 1):
        for m in DAY.finditer(ln):
            year, month, day, name = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4) or m.group(5)
            try:
                if year:
                    when = datetime.date(int(year), month, day)
                else:
                    when = min((datetime.date(y, month, day) for y in (today.year - 1, today.year, today.year + 1)),
                               key=lambda d: abs((d - today).days))
            except ValueError:
                continue
            real = "월화수목금토일"[when.weekday()]
            if real != name:
                (fix if year else look).append({"줄": [no], "이름": "날짜와 요일이 안 맞음", "본 말": m.group(0).strip(), "번": 1,
                    "도움말": f"{when.year}년이면 {real}요일이다. 어느 쪽이 맞는지 글쓴이에게 묻는다"})
    return fix, look


# ---------- 흐름 ----------

NOUN_COMMA = (r"(?<!보고)(?<!계획)(?<!소개)(?<!신청)(?<!안내)(?<!증명)(?<!계약)(?<!제안)(?<!요청)(?<!견적)(?<!동의)(?<!추천)(?<!명세)"
              r"(?<![도문부독질순답원각경용비장])서")
JOINT_COMMA = re.compile(r"[가-힣]*(?:(?<![광창참사재최신경원보])고|며|(?<![화수라장측표전후정양냉가지반])면|" + NOUN_COMMA +
                         r"|(?<![하구제디])나|지만|는데|은데|던데|므로|니까|도록|라도|거나),")
GREETING = re.compile(r"^(감사합니다|고맙습니다|안녕)")

def runs(values, same):
    """앞뒤가 same인 가장 긴 줄기의 길이와 시작 자리."""
    best, start, cur = (1 if values else 0), 0, 0
    for i in range(1, len(values)):
        if not same(values[i - 1], values[i]):
            cur = i
        if i - cur + 1 > best:
            best, start = i - cur + 1, cur
    return best, start


def check(text, kind="auto"):
    casual = kind == "casual" or (kind == "auto" and is_casual(text))
    prose, items = parse(text, "auto" if casual else kind)
    fix, look = find_words(text, STORY if casual else ())
    if casual and CALL.search(last_words(text)):
        look.append({"줄": [], "이름": "끝에서 읽는 사람을 부름", "본 말": CALL.search(last_words(text)).group(0)[:30], "번": 1,
                     "도움말": "정말 답이 필요한 글이면 두고, 버릇처럼 붙은 것이면 뺀다"})
    days = weekdays(text)
    fix += days[0]
    look += days[1]
    sents = [(no, s) for no, ss in prose for s in ss]
    can = [no for no, s in sents if CAN.search(s.strip())]
    said, size = len(re.findall(r"수(?:도|가)? 있", text)), len(text)
    if (len(can) >= 3 and len(can) / len(sents) >= 0.15) or (said >= 5 and said * 1000 / size >= 5):
        look.append({"줄": sorted(set(can))[:8], "이름": "'~할 수 있다'가 되풀이됨", "본 말": f"글 전체 {said}번, 문장 끝 {len(can)}번", "번": said,
                     "도움말": "'~합니다, ~됩니다'로 바로 말하거나 묶는다. 될지 안 될지 모르는 일과 자격을 알리는 말이면 둔다"})
    # 사람 글 167편에서는 한 편만 걸렸고, AI가 새로 쓴 수필과 칼럼, 인사말은 30편에 다섯 편이 걸렸다(2026년 12월).
    ifs = [no for no, s in sents if IF.search(s)]
    if len(sents) >= 8 and len(ifs) / len(sents) >= 0.3:
        look.append({"줄": sorted(set(ifs))[:8], "이름": "'~하면'이 든 문장이 많음", "본 말": f"문장 {len(sents)}개 가운데 {len(ifs)}개", "번": len(ifs),
                     "도움말": "이치를 푸는 말이면 있었던 일이나 내 생각으로 바로 말한다. 진짜 조건이나 안내면 둔다"})
    ends = [ending(s) for _, s in sents]
    n = len(sents)
    stats = {"문장 수": n, "목록·제목 줄 수": len(items), "글 꼴": "편하게 쓴 글" if casual else "보통 글"}

    # SNS에서 쓰는 '-음' 말투. 셋 넘게 나오고 열에 넷이 넘으면 그 글의 말투로 본다.
    note = [jong((tail(s) or " ")[-1]) == 16 and not tail(s).endswith(NOT_VERB) for _, s in sents]
    note_style = sum(note) >= 3 and sum(note) / n >= 0.4

    # 줄글인데 명사나 조사로 끝난 문장. 편하게 쓴 글에서는 사람도 자주 그러니 보지 않는다. 같은 문단에 서술어로 끝난 문장이 있을 때만 본다.
    pos = 0
    for no, ss in prose:
        group = ends[pos:pos + len(ss)]
        pos += len(ss)
        if casual or not any(level != "명사" for _, level in group):
            continue
        for s, (_, level) in zip(ss, group):
            if note_style and jong((tail(s) or " ")[-1]) == 16:
                continue
            if level == "명사" and re.search(r"[가-힣]", s) and not s.rstrip("\"'”’)").endswith("?") \
                    and not re.search(r"(님|여러분|귀하|드림|올림)$|^안녕|기자$|@", tail(s)):
                what = "조사로 끊은 문장" if FRAGMENT.search(tail(s)) else "명사로 끝난 문장"
                fix.append({"줄": [no], "이름": what, "본 말": s[-30:], "번": 1, "도움말": "서술어로 끝낸다. 인용이나 제목이면 둔다"})

    if n:
        levels = Counter(level for _, level in ends if level in ("합쇼", "해요", "해라", "반말"))
        total = sum(levels.values())
        polite, plain = levels["합쇼"] + levels["해요"], levels["해라"] + levels["반말"]
        if polite and plain and not casual:
            minor = ("해라", "반말") if polite >= plain else ("합쇼", "해요")
            spots = [(no, s) for (no, s), (_, lv) in zip(sents, ends) if lv in minor]
            fix.append({"줄": sorted({no for no, _ in spots})[:8], "이름": "말투 섞임", "본 말": spots[0][1][-24:],
                        "번": len(spots), "도움말": "기본 말투로 맞춘다. 남의 말을 옮긴 것이면 둔다"})
        if levels["합쇼"] and total >= 5 and not casual:
            soft = [no for (no, _), (name, _) in zip(sents, ends) if name == "-어요"]
            if len(soft) >= 2 and levels["합쇼"] >= 2:
                look.append({"줄": sorted(set(soft))[:8], "이름": "'-습니다'와 '-어요'가 섞임", "본 말": "-어요",
                             "번": len(soft), "도움말": "하는 일이 다르지 않으면 기본 말투 하나로"})

    if n >= 6 and not casual:
        plain_s = [(x, e) for x, e in zip(sents, ends) if not GREETING.search(x[1])]
        sents_, names = [x for x, _ in plain_s], [e[0] for _, e in plain_s]
        lens = [len(s) for _, s in sents_]
        m = max(len(names), 2)
        same = sum(a == b for a, b in zip(names, names[1:])) / (m - 1)
        longs = sum(x > 50 for x in lens) / m
        stats["앞 문장과 어미가 같은 비율"] = round(same, 2)
        stats["50자 넘는 문장 비율"] = round(longs, 2)
        # 요즘 모델이 쓴 글의 가장 뚜렷한 티. 사람이 쓴 신문·백과 글은 1%, 논술과 청원은 10%쯤이 걸리고
        # 요즘 모델이 쓴 글은 30~65%가 걸린다(2026년 12월, 문장 여덟 개가 넘는 글).
        row, row_at = runs([x <= 35 for x in lens], lambda a, b: a and b)
        stats["가장 긴 문장"] = max(lens, default=0)
        chopped = not note_style and len(lens) >= 8 and row >= 3 and max(lens) < 80
        if chopped:
            look.append({"줄": [sents_[row_at][0]], "이름": "짧은 문장만 이어지고 긴 문장이 하나도 없음",
                         "본 말": f"가장 긴 문장 {max(lens)}자, 짧은 문장 {row}개 연속", "번": 1,
                         "도움말": "같은 사람이 한 일, 바로 붙은 이유를 찾아 묶는다. 길이를 맞추려고 늘이지는 않는다"})
        # 안내문은 다 고친 뒤에도 50자 넘는 문장이 드물다. 30자가 안 되는 문장이 절반을 넘을 때만 알린다.
        # (0.55는 시험 글 열두 편으로 정한 임시 값)
        shorts = sum(x < 30 for x in lens) / m
        if not chopped and same >= 0.7 and longs < 0.3 and shorts > 0.55:
            look.append({"줄": [], "이름": "짧은 문장이 같은 어미로 줄지음", "본 말": f"같은 어미 {same:.0%}, 긴 문장 {longs:.0%}",
                         "번": 1, "도움말": "어미를 바꾸지 말고 묶을 문장을 찾는다"})
        r, st = runs(names, lambda a, b: a == b)
        if r > 9 and names[st] != "-다" and not chopped:      # '-다' 글은 늘 '-다'로 끝나니 길이만 본다
            look.append({"줄": [sents_[st][0]], "이름": "같은 어미가 길게 이어짐", "본 말": f"{names[st]} {r}번", "번": 1,
                         "도움말": "묶을 문장을 찾는다"})
        # GPT 글은 짧은 문장이 아니라 고른 길이가 티다. 0.30 밑은 GPT 글 열에 넷, 사람 글 백에 두셋(논술과 백과는 열에 하나)이다.
        mean = sum(lens) / m
        vary = (sum((x - mean) ** 2 for x in lens) / m) ** 0.5 / mean if mean else 1
        stats["문장 길이가 달라지는 정도"] = round(vary, 2)
        r, st = runs(lens, lambda a, b: abs(a - b) <= max(4, 0.15 * max(a, b)))
        if r > 5 or (len(lens) >= 8 and vary < 0.3):
            look.append({"줄": [sents_[st][0]], "이름": "문장 길이가 다 비슷함", "본 말": f"가장 짧은 문장 {min(lens)}자, 가장 긴 문장 {max(lens)}자",
                         "번": 1, "도움말": "뺄 문장과 묶을 문장을 찾는다. 길이를 맞추려고 늘이거나 자르지 않는다"})
    if n >= 3:
        # 숫자 안의 쉼표(1,000)는 세지 않는다
        commas = sum(len(re.findall(r"(?<!\d),|,(?!\d)", s)) for _, s in sents) / n
        stats["한 문장의 쉼표"] = round(commas, 2)
        joint = [(no, m.group(0)) for no, s in sents for m in JOINT_COMMA.finditer(s)]
        stats["연결 어미 뒤 쉼표"] = len(joint)
        if len(joint) >= 4 and len(joint) / n >= 0.25:
            look.append({"줄": sorted({no for no, _ in joint})[:8], "이름": "연결 어미 뒤마다 쉼표",
                         "본 말": ", ".join(list(dict.fromkeys(w for _, w in joint))[:5]), "번": len(joint),
                         "도움말": "빼고 읽어도 헷갈리지 않으면 뺀다. 이어지는 말이 길면 둔다"})
        elif commas > 1:
            look.append({"줄": [], "이름": "쉼표가 많음", "본 말": f"한 문장에 {commas:.1f}개", "번": 1,
                         "도움말": "늘어놓은 쉼표는 두고 나머지를 본다"})
        first = sents[0][1]
        body = [x for x in sents if not GREETING.search(x[1])] or sents
        last_no, last = body[-1]
        asks = [no for no, s in sents if s.rstrip("\"'”’)").endswith("?")]
        if len(asks) >= 4 and len(asks) / n > 0.25:
            look.append({"줄": sorted(set(asks))[:8], "이름": "묻는 문장이 여럿", "본 말": "", "번": len(asks),
                         "도움말": "묻고 스스로 답하는 것이면 바로 말한다. 글쓴이가 따져 묻는 것이면 둔다"})
        if first.endswith("?") and re.search(r"(적 있|있으신가|계신가|않나|않으신가|아시나|아세요)", first):
            look.append({"줄": [sents[0][0]], "이름": "말을 거는 첫 물음", "본 말": first[-30:], "번": 1, "도움말": "빼고 읽어 본다"})
        if re.search(r"(때입니다|때다|어떨까요|아닐까요?|충분(?:했|하)[가-힣]*|기대(?:됩니다|된다|해 봅니다)|바라보았다|바라봤다|뿐이다|뿐입니다)[.?!]?$"
                     r"|^이처럼|^결국|작은 [^.]*(?:큰|더) |의미 있는|담겨 있", last):
            look.append({"줄": [last_no], "이름": "교훈이나 여운으로 끝남", "본 말": last[:30], "번": 1, "도움말": "빼도 아쉽지 않으면 뺀다"})
    count = len(EMOJI.findall(text))
    if count:
        look.append({"줄": [], "이름": "이모지", "본 말": "", "번": count, "도움말": "원문에 있던 것이고 원래 쓰는 곳이면 둔다"})

    # 같은 기호로 바로 이어진 줄끼리만 끝맺음을 견준다.
    groups = []
    for no, k, t in items:
        if not k.startswith("목록"):
            continue
        level = ending(t)
        name = "명사" if level[0] == "명사" else "-함" if level[0] == "-음" else "문장"
        if groups and groups[-1][0] == k:
            groups[-1][1].append((no, name))
        else:
            groups.append((k, [(no, name)]))
    mixed = [g for _, g in groups if len({name for _, name in g}) > 1]
    if mixed:
        seen = Counter(name for g in mixed for _, name in g)
        look.append({"줄": sorted({no for g in mixed for no, _ in g})[:12], "이름": "목록 끝맺음이 섞임",
                     "본 말": ", ".join(f"{k} {v}줄" for k, v in seen.most_common()), "번": 1,
                     "도움말": "한 목록 안에서만 하나로 맞춘다. 원래 개조식인 문서를 줄글로 바꾸지 않는다"})
    return {"고칠 것": fix, "살필 것": look, "참고 값": stats}


# ---------- 원문 대조 ----------

NUM = re.compile(r"\d+(?:[.,:]\d+)*")
LIMIT = ("이상", "이하", "미만", "초과", "이내", "까지", "부터", "제외", "한해", "최대", "최소", "평균", "반드시",
         "필수", "예정", "로 보인다", "로 보입니다", "추정", "가능성이")
QUOTE = re.compile(r"“([^”]+)”|\"([^\"\n]+)\"|「([^」]+)」|『([^』]+)』|《([^》]+)》")


def clock(m):
    """'오후 3시 30분'을 '15:30'으로 바꿔 같은 시각끼리 견준다."""
    half, hour, minute = m.group(1), int(m.group(2)), int(m.group(3) or 0)
    if half in ("오후", "밤", "저녁", "낮") and hour < 12:
        hour += 12
    return f"{hour}:{minute:02d}"


def numbers(text):
    text = re.sub(r"(?:(오전|오후|낮|밤|저녁|새벽|아침)\s*)?(\d{1,2})시(?!간)(?:\s*(\d{1,2})분)?", clock, text)
    text = re.sub(r"(?<!\d)0(?=\d:\d\d)", "", text)
    text = re.sub(r"^[\s*#]*\d{1,2}[.)]\s+(?=\S)", "", text, flags=re.M)     # 목록 번호는 내용이 아니다
    return Counter(re.sub(r"(?<=\d),(?=\d{3})", "", m) for m in NUM.findall(text))


VOICE = {"나, 저": r"(?<![가-힣])(?:나|저)(?:는|도|를|한테|에게|만)?(?=\s)|(?<![가-힣])(?:난|전|내가|제가|내|제)(?=\s)",
         "그냥, 좀, 진짜": r"(?<![가-힣])(?:그냥|좀|진짜|정말|막|아무튼|사실)(?=\s)", "근데, 그래서": r"(?<![가-힣])(?:근데|그런데|그래서)(?=[\s,])",
         "~것 같다": r"[것거] ?같"}
PAID = re.compile(r"협찬|유료 ?광고|광고 ?포함|소정의|원고료|제공 ?받")


def compare(before, after):
    """원문과 고친 글에서 숫자, 인용, 로마자 이름, 조건 말, 글쓴이 말이 달라졌는지 본다."""
    out = []
    a, b = numbers(before), numbers(after)
    if a - b:
        out.append(("숫자가 빠졌거나 줄었다", sorted((a - b))))
    if set(b) - set(a):
        out.append(("원문에 없던 숫자가 생겼다", sorted(set(b) - set(a))))
    lost = [q for q in ("".join(m.groups(default="")) for m in QUOTE.finditer(before)) if q not in after]
    if lost:
        out.append(("인용이나 제목이 달라졌다", lost))
    latin = lambda t: set(re.findall(r"[A-Za-z][A-Za-z0-9.+-]+", t))
    if latin(before) - latin(after):
        out.append(("로마자 이름이 빠졌다", sorted(latin(before) - latin(after))))
    only = {"필수": "(?!적)", "최대": "(?!한)"}        # '필수적', '최대한'은 조건이 아니라 꾸밈말이다
    count = lambda t: {**{w: len(re.findall(w + only.get(w, ""), t)) for w in LIMIT}, "약": len(re.findall(r"(?<![가-힣])약 (?=\d)", t))}
    x, y = count(before), count(after)
    moved = [f"{w} {x[w]}→{y[w]}" for w in x if x[w] != y[w]]
    j, k = len(JOINT_COMMA.findall(before)), len(JOINT_COMMA.findall(after))
    if k >= j + 2:
        out.append(("고치면서 연결 어미 뒤 쉼표가 늘었다", [f"{j}→{k}"]))
    if moved:
        out.append(("조건이나 단정하는 정도를 나타내는 말의 수가 다르다", moved))
    if PAID.search(before) and not PAID.search(after):
        out.append(("협찬이나 광고를 알리는 말이 빠졌다", [PAID.search(before).group(0)]))
    voice = [(w, len(re.findall(r, before)), len(re.findall(r, after))) for w, r in VOICE.items()]
    faded = [f"{w} {i}→{j}" for w, i, j in voice if i >= 3 and j * 2 <= i]
    if faded:
        out.append(("글쓴이가 쓰던 말이 절반 넘게 줄었다. 직접 쓴 글이면 되살린다", faded))
    return [{"이름": k, "본 말": v} for k, v in out]


# ---------- 출력 ----------

def show(result):
    lines = []
    for box in ("고칠 것", "살필 것"):
        lines.append(f"[{box}] {len(result[box])}가지")
        for x in result[box]:
            where = "줄 " + ", ".join(map(str, x["줄"])) if x["줄"] else "글 전체"
            seen = f" ({x['본 말']})" if x["본 말"] else ""
            times = f" {x['번']}번" if x["번"] > 1 else ""
            lines.append(f"  - {where}: {x['이름']}{times}{seen} → {x['도움말']}")
    if "대조" in result:
        lines.append(f"[원문과 대조] {len(result['대조'])}가지")
        for x in result["대조"]:
            lines.append(f"  - {x['이름']}: {', '.join(x['본 말'])}")
    lines.append("[참고 값] " + ", ".join(f"{k} {v}" for k, v in result["참고 값"].items()))
    lines.append("넘었다고 틀린 글은 아닙니다. '살필 것'은 읽어 보고 괜찮으면 두세요.")
    return "\n".join(lines)


def read(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description="한국어 글에서 걸릴 만한 곳을 알려 줍니다. 고치지는 않습니다.")
    ap.add_argument("file", help="검사할 글 (- 이면 표준 입력)")
    ap.add_argument("--before", help="원문. 주면 숫자, 조건, 인용을 대조한다")
    ap.add_argument("--kind", choices=("auto", "prose", "outline", "casual"), default="auto")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    text = read(a.file)
    result = check(text, a.kind)
    if a.before:
        result["대조"] = compare(read(a.before), text)
    print(json.dumps(result, ensure_ascii=False, indent=1) if a.json else show(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
