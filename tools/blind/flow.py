"""절차를 하나씩 빼거나 바꿔 본다. 이미 만든 글을 받아 다음 단계만 돌리므로 토큰을 아낀다.

  python3 flow.py 단계 묶음 새이름 앞이름[,앞이름,앞이름] [한꺼번에 돌릴 수]
  단계: read(처음 읽는 이) merge(셋을 하나로) pick(셋에서 고르기) pickm(뜻이 덜 달라진 쪽으로 고르기) narrow(뜻이 달라진 데만 맞추기) fill(채우기, FILL=파일)
"""
import sys,re,json
sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent)); from blind import ask,body
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
MODEL=__import__('os').environ.get('MODEL','opus')
step,s,new,src=sys.argv[1:5]; src=src.split(','); jobs=int(sys.argv[5]) if len(sys.argv)>5 else 8
END=" 답은 글 본문만 낸다. 파일로 저장하지 않는다."
R0="위 부탁을 받아 동료가 아래 글을 썼다. 너는 이 글을 처음 보는 사람이다. 받을 사람이 되어 소리 내듯 한 번 읽고, 걸리는 문장, 늘어지는 문장, 설명하려 드는 문장, 그 사람이 입으로는 하지 않을 낱말을 찾아 그 자리에서 정말 할 말로 바꿔라."
IF=" '~하면 ~한다'로 이치를 푸는 문장이 자꾸 나오면, 진짜 조건이나 안내만 남기고 있었던 일이나 내 생각으로 바로 말한다."
R1=" 멀쩡한 문장은 그대로 둔다. [부탁]에 없는 사실은 넣지 않고, [부탁]에 있는 사실은 빼지 않는다."
KEEP=" 바꾼 문장은 앞뒤 뜻이 꼭 같은지 다시 본다. 단정을 더 세게도 약하게도 하지 않고, 부탁을 지시로, 생각을 약속으로 바꾸지 않는다."
M=("위 부탁을 받아 세 사람이 따로 글을 썼다. 너는 이 글을 받을 사람이고, 처음 읽는다. 셋을 소리 내듯 한 번씩 죽 읽고, 덜 걸리고 그 사람이 정말 할 말 같은 글 하나를 바탕으로 삼아라. 다른 두 글에 더 와닿는 대목, 더 자연스러운 문장, 바탕 글에 없는 쓸모 있는 내용이 있으면 그 자리에 옮겨 넣는다. 옮긴 자리는 말끝과 흐름을 맞춘다. 같은 말이 겹치거나 글이 늘어지면 덜어 낸다. 바탕 글의 멀쩡한 문장은 그대로 둔다. 부탁에 없는데 있었던 일처럼 쓴 것은 옮기지 않는다.")
MQ=" 읽고도 이어서 물을 것이 남으면 [부탁]에 있는 것이나 누구나 아는 것으로 그 자리에 한두 문장 답한다. 겪은 일, 그때 든 마음, 약속, 이름, 금액은 만들지 않는다."
CK=("위 [원문]을 동료가 아래 [고친 글]로 다듬었다. 너는 뜻만 맞추는 사람이다. 한 문장씩 짝지어 보고, 뜻이 달라진 데만 찾아라.\n- 숫자, 날짜, 이름, 조건의 범위가 넓어지거나 좁아졌다\n- 단정하는 정도가 세지거나 약해졌다. 예정, 추정, 기대가 확정이 되었다\n- 권유가 지시로, 부탁이 요구로, 생각이 약속으로 바뀌었다\n- 까닭이나 일의 차례가 바뀌었다. 사실이 빠졌거나 없던 말이 들어갔다\n말이 쉬워진 것, 문장을 잇거나 나눈 것, 빈말과 되풀이를 뺀 것은 뜻이 같으면 넘어간다.\n"
 "답은 JSON 목록 하나만 낸다: [{\"고친 글\": \"고친 글에서 그대로 옮긴 구절\", \"바꿀 말\": \"뜻을 맞춘 구절\"}]. 바꿀 말은 고친 글의 말투 그대로, 낱말 몇 개만 손본다. 원문 문장을 도로 옮겨 적지 않는다. 고칠 데가 없으면 [].")
CN='위 [원문]을 동료가 아래 [고친 글]로 다듬었다. 너는 원문을 쓴 사람이다. 고친 글을 읽고 "내 말은 그게 아닌데" 싶은 데만 짚어라.\n- 숫자, 날짜, 조건, 범위가 달라졌다("서른 명쯤"이 "서른 명 가까이"로)\n- 예정, 추정, 기대가 확정이 되었거나 그 반대다\n- 하지 않은 약속이나 하지 않은 말이 생겼다. 있던 사실이나 까닭이 빠졌다\n말투가 부드러워지거나 또렷해진 것, 쉬운 말로 바뀐 것, 빈말이 빠진 것은 짚지 않는다. 대개 없거나 한두 곳이고, 많아도 세 곳이다.\n답은 JSON 목록 하나만 낸다: [{"고친 글": "고친 글에서 그대로 옮긴 구절", "바꿀 말": "뜻을 맞춘 구절"}]. 바꿀 말은 고친 글처럼 입에 붙는 말로 짧게 쓴다. 원문 문장을 도로 옮겨 적지 않는다. 없으면 [].'
def one(e):
    d=Path(s); o=d/'out'/new/f'{e}.txt'; o.parent.mkdir(parents=True,exist_ok=True)
    if o.exists(): return e,0
    full=(d/f'in/{e}.txt').read_text().strip(); kind=(re.search(r'\n---\n\[([^\]]*)\]',full) or [0,''])[1]; job=re.sub(r"\n\n---\n\[[^\]]*\] ","\n\n",full)
    X=[(d/'out'/a/f'{e}.txt').read_text().strip() for a in src]; n=0
    if step in('read','keep'):
        p=f"[부탁]\n{job}\n\n{R0}{IF if kind in ('수필','칼럼','인사말','자기소개서','발표대본') else ''}{KEEP if step=='keep' else ''}{R1}{END}\n\n[글]\n{X[0]}"; t,_=ask(p,MODEL)
    elif step=='fill':
        F=Path(__import__('os').environ['FILL']).read_text().split('있다.\n\n',1)[1]; t,_=ask(f"[부탁]\n{job}\n\n{F}\n\n[글]\n{X[0]}",MODEL)
    elif step in('merge','mergeq'):
        q=MQ if step=='mergeq' and kind not in ('후기','SNS','수필','칼럼','단편소설','인사말') else ''
        p=f"[부탁]\n{job}\n\n{M}{q}{END}\n\n"+"\n\n".join(f"[글 {k}]\n{x}" for k,x in zip('가나다',X)); t,_=ask(p,MODEL)
    elif step in('pick','pickm'):
        P="위 부탁을 받아 여러 사람이 따로 글을 냈다. 너는 이 글을 받을 사람이고, 처음 읽는다. 소리 내듯 한 번씩 죽 읽고, 덜 걸리고 그 사람이 정말 할 말 같으며 그대로 내도 좋은 쪽을 고른다. 답은 한 글자만 낸다."
        if step=='pickm': P="위 부탁을 받아 여러 사람이 따로 글을 냈다. 너는 원문을 쓴 사람이다. 원문과 한 문장씩 맞춰 보고, 내가 하지 않은 말을 했거나 내 말을 바꾼 데(바람이 약속으로, 짐작이 단정으로, 한 번 있던 일이 늘 있던 일로, 빠진 까닭)를 글마다 센다. 그런 데가 가장 많은 글은 빼고, 남은 글을 받을 사람이 되어 소리 내듯 읽어 덜 걸리고 그 사람이 정말 할 말 같으며 그대로 내도 좋은 쪽을 고른다. 답은 한 글자만 낸다."
        k=sum(map(ord,e))%len(X); X=X[k:]+X[:k]
        r,_=ask(f"[부탁]\n{job}\n\n{P}\n\n"+"\n\n".join(f"[{c}]\n{x}" for c,x in zip('가나다',X)),MODEL)
        t=X['가나다'.index((re.search('[가나다]',r) or ['가'])[0])]
    elif step in('check','narrow'):
        raw=body(d,e,'raw'); t=X[0]; r,_=ask(f"[원문]\n{raw}\n\n[고친 글]\n{t}\n\n{CK if step=='check' else CN}",MODEL)
        try: L=json.loads(r[r.find('['):r.rfind(']')+1])
        except ValueError: L=[]
        for c in L:
            if t.count(c.get('고친 글',''))==1 and c['고친 글']: t=t.replace(c['고친 글'],c['바꿀 말']); n+=1
    if len(re.sub(r'\s','',t))>15: o.write_text(t+'\n')
    return e,n
E=sorted(f.stem for f in Path(s,'in').glob('*.txt') if all(Path(s,'out',a,f.name).exists() for a in src))
R=list(ThreadPoolExecutor(jobs).map(one,E)); print(step,s,new,len(R),'고친 데',sum(n for _,n in R))
