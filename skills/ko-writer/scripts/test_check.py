#!/usr/bin/env python3
"""검사 프로그램의 짧은 시험. python3 test_check.py"""
import datetime
import unittest

from check import check, compare, ending, parse, split_sentences, weekdays


def names(result, box):
    return [x["이름"] for x in result[box]]


class SinceGptAndGemini(unittest.TestCase):
    """0.4판에서 더한 규칙. 울려야 할 글과 울리면 안 될 글을 함께 본다."""

    def hit(self, name, text, yes=True):
        (self.assertIn if yes else self.assertNotIn)(name, names(check(text), "살필 것"), text)

    def test_important(self):
        self.hit("중요하다고만 말하기", "꾸준히 연습하는 것이 매우 중요합니다.")
        self.hit("중요하다고만 말하기", "소통은 팀에서 핵심적인 역할을 한다.")
        self.hit("중요하다고만 말하기", "보안은 선택이 아닌 필수다.")
        self.hit("중요하다고만 말하기", "중요한 서류는 금고에 넣어 두었다. 신분증은 필수입니다.", False)

    def test_jeok(self):
        self.hit("'-적인, -적으로'가 줄줄이", "체계적인 계획과 효과적인 운영으로 지속적으로 구체적인 성과를 내고 전략적인 판단과 혁신적인 시도를 했다.")
        self.hit("'-적인, -적으로'가 줄줄이", "연구 목적으로 사회적인 문제를 살폈다.", False)

    def test_if(self):
        self.hit("'~하면'이 든 문장이 많음", "비가 오면 천막이 무겁다. 무거우면 혼자 걷지 못한다. 그날은 동생을 불렀다. 둘이 들면 금방 끝난다. "
                 "일이 끝나면 국수를 먹는다. 국수는 늘 불어 있다. 동생은 말이 없다. 나는 그릇을 치웠다.")
        self.hit("'~하면'이 든 문장이 많음", "그 장면 하나가 남았다. 반면 동생은 다 잊었다. 겉면 칠은 벗겨졌다. 냉면 두 그릇을 시켰다. 비가 오면 천막이 무겁다. "
                 "동생을 불렀다. 둘이 들었다. 금방 끝났다. 국수를 먹었다. 나는 그릇을 치웠다.", False)

    def test_image_line(self):
        found = check("가게를 새로 열었습니다.\n\n![고치기 전과 고친 뒤. 가격이 적혀 있다](before.png)\n\n매주 월요일은 쉽니다.")
        self.assertNotIn("말투 섞임", names(found, "고칠 것"))

    def test_mood_words(self):
        self.hit("감성으로 흐린 말", "정답을 말하는 자리가 아니라 서로의 온도를 나누는 자리입니다.")
        self.hit("감성으로 흐린 말", "지친 하루에 쉼표를 선물하는 공간입니다.")
        self.hit("감성으로 흐린 말", "물의 온도가 낮아서 양말에 스며든 물이 얼었다. 쉼표를 하나 뺐다.", False)
        self.hit("뜻이 옅은 꾸밈말", "저희 모임은 결이 다릅니다.")
        self.hit("뜻이 옅은 꾸밈말", "나뭇결이 다르다. 해결이 비슷하게 늦었다.", False)

    def test_exaggeration(self):
        self.hit("과장하는 꾸밈말", "완벽한 휴식과 잊지 못할 추억을 드립니다.")
        self.hit("과장하는 꾸밈말", "바다는 감동을 선사하고 마음을 사로잡는다.")
        self.hit("과장하는 꾸밈말", "대형 조선사 두 곳과 해운사가 선사시대 유물을 기증했다. 주선사도 참여했다.", False)
        self.hit("과장하는 꾸밈말", "연주가 완벽했다고 했다. 완벽하게 외웠다.", False)

    def test_comma_and(self):
        self.hit("'A, B, 그리고 C'", "사과, 배, 그리고 감을 샀다.")
        self.hit("'A, B, 그리고 C'", "사과와 배를 샀다. 그리고 감도 샀다.", False)

    def test_connective_comma_reported_once(self):
        text = "또한, 비용이 줄었다. 하지만, 시간은 늘었다. 따라서, 다시 정했다."
        found = names(check(text), "살필 것")
        self.assertIn("이음말 뒤마다 쉼표", found)
        self.assertNotIn("이음말", found)

    def test_closing_notice(self):
        self.hit("맺음을 알리는 말", "결론적으로 운동은 좋다.")
        self.hit("맺음을 알리는 말", "여러 의견을 종합적으로 고려해 정했다.", False)

    def test_specific(self):
        self.hit("'특정 ~'", "특정 음식이나 특정 상황을 피한다.")
        self.hit("'특정 ~'", "우리 부서는 특정했다.", False)

    def test_colon_lines(self):
        text = "1. 준비: 재료를 모두 꺼내 놓습니다.\n2. 반죽: 물을 조금씩 넣고 치댑니다.\n3. 굽기: 미리 데운 오븐에 넣습니다."
        self.hit("줄마다 '이름: 설명 문장'", text)
        self.hit("줄마다 '이름: 설명 문장'", "- 일시: 3월 2일 오전 10시\n- 장소: 시청 대강당 2층 회의실\n- 준비물: 필기도구와 신분증", False)

    def test_foreign_letters(self):
        self.hit("한글에 섞인 한자", "내일 회의를準備했습니다.")
        self.hit("한글에 섞인 한자", "서류가 必要합니다.")
        self.hit("한글에 섞인 한자", "지난해 中매출이 늘었고 에코젠社가 샀다. 고(故)인의 뜻이다.", False)

    def test_compare_ignores_decoration(self):
        self.assertEqual(compare("예약은 필수적입니다. 최대한 빨리 오세요.", "예약하고 빨리 오세요."), [])
        self.assertEqual(compare("창가에서 바다를 볼 수 있습니다.\n**1. 길이**: 짧게 씁니다.", "창가에서 바다가 보입니다. 짧게 씁니다."), [])
        self.assertTrue(compare("영향이 큰 것으로 보인다.", "영향이 크다."))
        self.assertTrue(compare("신분증 지참은 필수입니다.", "신분증을 가져오셔도 됩니다."))

    def test_even_length(self):
        same = "운동은 몸을 튼튼하게 만들어 주는 좋은 습관입니다. " * 9
        self.hit("문장 길이가 다 비슷함", same)


class Endings(unittest.TestCase):
    def test_batchim(self):
        self.assertEqual(ending("문을 엽니다."), ("-습니다", "합쇼"))
        self.assertEqual(ending("오늘은 월요일입니다."), ("-습니다", "합쇼"))
        self.assertEqual(ending("사실이 아니다."), ("-다", "해라"))
        self.assertEqual(ending("비가 온다."), ("-다", "해라"))

    def test_polite(self):
        self.assertEqual(ending("입구에서 빌려 드리거든요."), ("-거든요", "해요"))
        self.assertEqual(ending("월요일이 가장 길죠."), ("-지요", "해요"))
        self.assertEqual(ending("언제 가면 될까요?"), ("-까요", "해요"))

    def test_questions_are_not_nouns(self):
        for s in ("왜 둥글까?", "해 본 적 있으신가요?", "하늘은 언제 푸를까?"):
            self.assertNotEqual(ending(s)[1], "명사", s)
        self.assertEqual(ending("요즘 듣는 옛날 가요.")[1], "명사")

    def test_noun(self):
        for s in ("접수는 월요일부터.", "세상에 하나뿐인 그릇.", "안내서 제작이 필요.", "참가자는 34."):
            self.assertEqual(ending(s)[1], "명사", s)

    def test_suggestion_and_command(self):
        for s in ("한번 생각해 보자.", "그냥 사지 말자.", "일찍 일어나라.", "그걸 왜 하냐."):
            self.assertEqual(ending(s)[1], "해라", s)
        for s in ("이번 행사 참가자.", "맨 처음 제보자.", "가고 싶은 나라."):
            self.assertEqual(ending(s)[1], "명사", s)

    def test_parenthesis(self):
        self.assertEqual(ending("금요일에 마감합니다(오후 6시)."), ("-습니다", "합쇼"))


class Splitting(unittest.TestCase):
    def test_quote(self):
        self.assertEqual(len(split_sentences("그는 “늦었다. 먼저 가라.”라고 말했다. 나는 뛰었다.")), 2)
        self.assertEqual(len(split_sentences("그는 \"늦었다. 먼저 가라.\"라고 말했다. 나는 뛰었다.")), 2)

    def test_dates_and_decimals(self):
        self.assertEqual(len(split_sentences("2026. 12. 6.(일) 10:00에 시작합니다. 비용은 3.5배입니다.")), 2)
        self.assertEqual(len(split_sentences("기간은 2027. 3. 2.~3. 5.까지입니다.")), 1)

    def test_initials(self):
        self.assertEqual(len(split_sentences("그는 John F. Kennedy 공항에 내렸다. 비가 왔다.")), 2)

    def test_lists_are_not_prose(self):
        prose, items = parse("추진 배경\n○ 업무 지식 공유 미흡\n- 안내서 제작(6월)\n1. 접수\n| 구분 | 내용 |")
        self.assertEqual((len(prose), len(items)), (0, 5))


class Findings(unittest.TestCase):
    def test_translationese(self):
        r = check("결과가 보여집니다. 교육에 있어서의 문제는 큽니다. 예약하는 것이 가능합니다. 휴식을 필요로 합니다.")
        self.assertEqual(len(r["고칠 것"]), 4)

    CHOPPED = ("저희 동네에는 놀이터가 있습니다. 놀이터는 낡았습니다. 그네는 줄이 끊어졌습니다. 미끄럼틀은 금이 갔습니다. "
               "아이들이 다칠까 걱정됩니다. 구청에 전화했습니다. 답은 없었습니다. 다시 전화했습니다. 이번에도 답이 없었습니다.")
    JOINED = ("저희 동네 놀이터는 그네 줄이 끊어지고 미끄럼틀에 금이 갈 만큼 낡아서 아이들이 다칠까 걱정됩니다. "
              "구청에 두 번이나 전화해서 고쳐 달라고 부탁드렸는데 그때마다 담당자에게 전하겠다는 말뿐이었고 "
              "한 달이 지난 지금까지 아무 답을 듣지 못했습니다. 저는 이 동네에 삽니다. 아이가 둘입니다. 날마다 그 앞을 지납니다. "
              "놀이터가 언제 고쳐지는지 알려 주십시오. 고치는 동안 쓸 곳도 알려 주십시오. 답을 기다리겠습니다.")

    def test_chopped_text(self):
        name = "짧은 문장만 이어지고 긴 문장이 하나도 없음"
        self.assertIn(name, names(check(self.CHOPPED), "살필 것"))
        self.assertNotIn(name, names(check(self.JOINED), "살필 것"))

    def test_shape(self):
        r = names(check("바라는 것은 세 가지입니다. 첫째, 길을 고쳐 주십시오. 둘째, 불을 켜 주십시오. 셋째, 차를 막아 주십시오. "
                        "운전자를 탓하려는 것이 아닙니다."), "살필 것")
        for name in ("개수부터 알리기", "'첫째, 둘째'로 나누기", "하지 않은 말을 미리 막기"):
            self.assertIn(name, r)

    def test_joint_comma(self):
        r = names(check("비가 오면, 실내에서 열립니다. 길이 좁고, 차가 많습니다. 멀지만, 걸을 만합니다. 짐을 싸서, 나갔습니다."), "살필 것")
        self.assertIn("연결 어미 뒤마다 쉼표", r)

    def test_noun_comma_is_fine(self):
        r = check("보고서, 계획서, 안내서, 광고, 화면, 신고, 하나, 재고, 라면을 챙겼습니다. 비가 왔습니다. 해가 났습니다. 길이 막혔습니다.")
        self.assertEqual(r["참고 값"]["연결 어미 뒤 쉼표"], 0)

    def test_note_style(self):
        t = "가계부를 1년째 쓰고 있음. 예전엔 밀리면 포기했음. 지금은 5분만 훑어봄. 안 맞아도 그냥 넘어감. 적는 데 1분도 안 걸림. 다들 가계부 써?"
        self.assertEqual(names(check(t), "고칠 것"), [])

    def test_crying_is_not_a_noun(self):
        self.assertEqual(ending("아시는 분 있으면 알려 주세요ㅠㅠ"), ("-세요", "해요"))

    def test_chatbot_leftovers(self):
        r = names(check("물론입니다! 아래는 안내문입니다.\n**공사 안내**를 드립니다.\n[회사명]에서 알려 드립니다.\n원하시면 더 줄여 드리겠습니다."), "살필 것")
        for name in ("챗봇이 답한 흔적", "마크다운 기호", "채우지 않은 곳"):
            self.assertIn(name, r)

    def test_human_words_are_fine(self):
        text = "물론 쉬운 일은 아닙니다. 비가 왔기 때문에 늦었습니다. 이 규칙은 회의에서 정한 것입니다. 왜 우리만 안 됩니까? 해 보고 있습니다."
        r = check(text)
        self.assertEqual(r["고칠 것"], [])
        self.assertEqual(r["살필 것"], [])

    def test_normal_passive_is_fine(self):
        self.assertEqual(check("아직 준비가 되지 않았습니다. 그 말은 사실로 여겨집니다. 문이 열려 있습니다.")["고칠 것"], [])

    def test_being_somewhere_is_fine(self):
        self.assertEqual(check("그날은 집에 있어서 택배를 받았습니다.")["고칠 것"], [])

    def test_noun_ending_only_in_prose(self):
        self.assertIn("조사로 끊은 문장", names(check("행사를 엽니다. 접수는 월요일부터."), "고칠 것"))
        self.assertEqual(check("안녕하세요, 팀장님. 자료를 보내 드립니다.")["고칠 것"], [])
        self.assertEqual(check("○ 안내서 제작\n○ 멘토링 운영\n○ 결과 공유")["고칠 것"], [])

    def test_list_endings(self):
        self.assertIn("목록 끝맺음이 섞임", names(check("○ 안내서 제작\n○ 교육을 매달 운영함"), "살필 것"))
        self.assertEqual(check("□ 문제점\n○ 창구 이원화\n○ 조도 부족\n□ 향후 계획\n○ 창구 일원화")["살필 것"], [])

    def test_mixed_level(self):
        self.assertIn("말투 섞임", names(check("문을 엽니다. 월요일은 쉰다. 주말에는 엽니다."), "고칠 것"))
        self.assertNotIn("말투 섞임", names(check("문을 엽니다. 월요일은 쉬거든요. 주말에는 엽니다."), "고칠 것"))

    def test_choppy(self):
        text = "문을 엽니다. 책이 있습니다. 자리가 넓습니다. 물도 있습니다. 주차도 됩니다. 무료입니다. 월요일은 쉽니다."
        self.assertIn("짧은 문장이 같은 어미로 줄지음", names(check(text), "살필 것"))

    def test_trailing_condition_and_moral(self):
        r = names(check("책은 1회 연장됩니다. 단, 예약자가 있는 책은 제외됩니다. 작은 실천이 큰 변화를 만듭니다. 감사합니다."), "살필 것")
        self.assertIn("뒤에 붙은 조건", r)
        self.assertNotIn("뒤에 붙은 조건", names(check("기계가 단 댓글로 보인다. 사람이 단 댓글은 짧다."), "살필 것"))
        self.assertIn("교훈이나 여운으로 끝남", r)

    def test_once_is_fine(self):
        text = ("지난달 주민 설명회에서는 주차장 공사에 대해 질문이 많았습니다. 공사 기간은 구청 누리집을 통해 알려 드리고 "
                "있으며 소음이 큰 작업은 평일 낮에만 합니다. 그래도 불편하신 점이 있으면 관리사무소로 말씀해 주십시오.")
        r = check(text)
        self.assertEqual((r["고칠 것"], r["살필 것"]), ([], []))

    def test_number_comma_not_counted(self):
        self.assertEqual(check("값은 1,000원입니다. 회원은 2,000원입니다. 어린이는 3,000원입니다.")["참고 값"]["한 문장의 쉼표"], 0)


class Casual(unittest.TestCase):
    SHORT = "퇴근했다. 비가 왔다. 우산이 없었다. 그냥 뛰었다. 신발이 젖었다. 집에 왔다. 라면을 먹었다. 맛있었다. 잤다."

    def test_short_is_fine(self):
        self.assertTrue(check(self.SHORT)["살필 것"])
        r = check(self.SHORT, "casual")
        self.assertEqual((r["고칠 것"], r["살필 것"]), ([], []))
        self.assertEqual(check(self.SHORT + " 피곤 ㅠㅠ")["참고 값"]["글 꼴"], "편하게 쓴 글")

    def test_mixed_endings_are_fine(self):
        self.assertEqual(check("오늘 다녀왔어요. 진짜 좋았음. 추천합니다 ㅎㅎ 다음엔 평일에 간다.")["고칠 것"], [])

    def test_habits(self):
        r = names(check("화분을 돌보는 줄 알았는데 화분이 나를 돌보는 거였다. 손이 멈췄다. 한참을 서 있었다. "
                        "여러분은 어떤 식물을 키우시나요?", "casual"), "살필 것")
        for name in ("착각했다가 깨닫는 틀", "멈추고, 한참 보고, 말이 없음", "끝에서 읽는 사람을 부름"):
            self.assertIn(name, r)
        self.assertEqual(check("버스에서 한참 졸았다. 내릴 데를 지났다. 걸어서 왔다.", "casual")["살필 것"], [])

    def test_habits_only_in_casual(self):
        r = names(check("설명회에서 한참 기다렸습니다. 직원은 말없이 서류를 건넸습니다. 다시 안내해 주시기 바랍니다."), "살필 것")
        self.assertNotIn("멈추고, 한참 보고, 말이 없음", r)


class Comparing(unittest.TestCase):
    def test_same(self):
        self.assertEqual(compare("값은 1,000원, 10명까지입니다.", "10명까지 1000원에 받습니다."), [])

    def test_changed(self):
        out = [x["이름"] for x in compare("30% 이상 줄었다고 “확인했다.”라고 했다.", "35% 줄었다.")]
        self.assertEqual(len(out), 4)

    def test_same_clock(self):
        self.assertEqual(compare("10:00~15:30, 09:00 접수", "오전 10시부터 오후 3시 30분까지, 오전 9시 접수"), [
            {"이름": "조건이나 단정하는 정도를 나타내는 말의 수가 다르다", "본 말": ["까지 0→1", "부터 0→1"]}])
        self.assertTrue(compare("10:00에 엽니다.", "오후 10시에 엽니다."))

    def test_list_numbers_are_not_facts(self):
        self.assertEqual(compare("1. 5분만 본다\n2. 항목은 3개다", "5분만 보고 항목은 3개다"), [])

    def test_more_commas(self):
        a = "비가 왔다. 길이 막혔다. 늦게 도착했다. 회의는 끝났다."
        b = "비가 왔고, 길이 막혀서, 늦게 도착했는데, 회의는 끝났다."
        self.assertIn("고치면서 연결 어미 뒤 쉼표가 늘었다", [x["이름"] for x in compare(a, b)])

    def test_hedge(self):
        self.assertEqual(compare("예약 필수", "꼭 예약 필수입니다"), [])
        self.assertTrue(compare("약 30명", "30명"))
        self.assertTrue(compare("연장한 영향으로 보인다.", "연장한 영향이다."))


class RepeatedCanAndDates(unittest.TestCase):
    """0.5판: '~할 수 있습니다' 되풀이와 요일 대조."""

    def test_can_repeated(self):
        t = "앱에서 매출을 확인할 수 있습니다. 쿠폰도 받을 수 있습니다. 포인트는 현금처럼 쓸 수 있습니다. 가입은 무료입니다."
        self.assertIn("'~할 수 있다'가 되풀이됨", names(check(t), "살필 것"))
        t = "신청은 월요일부터 받습니다. 회원은 두 권까지 빌릴 수 있습니다. 반납은 문 옆 상자에 하시면 됩니다. 늦으면 문자를 보내 드립니다."
        self.assertNotIn("'~할 수 있다'가 되풀이됨", names(check(t), "살필 것"))

    def test_various(self):
        self.assertIn("'다양한'이 되풀이됨", names(check("다양한 상품을 다양한 방법으로 팝니다."), "살필 것"))
        self.assertNotIn("'다양한'이 되풀이됨", names(check("다양한 상품을 팝니다."), "살필 것"))

    def test_weekday(self):
        day = datetime.date(2026, 12, 26)
        self.assertEqual(weekdays("2027년 1월 23일(토) 오전 10시에 모입니다.", day), ([], []))
        self.assertEqual(len(weekdays("2027년 1월 23일(금)에 모입니다.", day)[0]), 1)
        self.assertEqual(weekdays("1월 23일 토요일, 12. 28.(월)에 모입니다.", day), ([], []))
        self.assertEqual(len(weekdays("1월 23일 일요일에 모입니다.", day)[1]), 1)
        self.assertEqual(weekdays("13월 40일(월), 3.5.(수치)", day), ([], []))


class LengthVoiceAndSpelling(unittest.TestCase):
    """0.5판: 긴 글의 문턱, 사라진 글쓴이 말, 협찬 표시, 틀림없는 맞춤법."""

    def test_long_text_needs_more_hits(self):
        two = "다양한 상품을 팝니다. 다양한 방법으로 보냅니다."
        rest = "가게는 월요일에 쉽니다. 주차장은 건물 뒤에 있습니다. " * 100
        self.assertIn("'다양한'이 되풀이됨", names(check(two), "살필 것"))
        self.assertNotIn("'다양한'이 되풀이됨", names(check(two + rest), "살필 것"))

    def test_voice(self):
        a = "나는 그냥 집에 갔다. 나는 좀 피곤했다. 내가 왜 그랬는지 그냥 모르겠다."
        self.assertTrue(any("글쓴이" in x["이름"] for x in compare(a, "집에 갔다. 피곤했다. 이유는 모르겠다.")))
        self.assertFalse(any("글쓴이" in x["이름"] for x in compare(a, "나는 그냥 집에 갔다. 나는 좀 피곤했다. 왜 그랬는지 그냥 모르겠다.")))

    def test_paid_notice(self):
        a = "업체에서 제품을 제공받아 쓴 후기입니다. 가볍습니다."
        self.assertIn("협찬이나 광고를 알리는 말이 빠졌다", [x["이름"] for x in compare(a, "가볍습니다.")])
        self.assertEqual(compare(a, "제품을 제공받아 쓴 후기입니다. 가볍습니다."), [])

    def test_spelling(self):
        for t in ("몇일 걸려요.", "그러면 되요.", "혼자 할수 있어요.", "그렇게 됬다."):
            if t.startswith("혼자"):
                t = "일을 할수 있어요."
            self.assertIn("맞춤법", names(check(t), "살필 것"), t)
        for t in ("며칠 걸려요.", "그러면 돼요.", "일을 할 수 있어요.", "되요구르트를 샀다.", "금새우를 봤다."):
            self.assertNotIn("맞춤법", names(check(t), "살필 것"), t)


if __name__ == "__main__":
    unittest.main()
