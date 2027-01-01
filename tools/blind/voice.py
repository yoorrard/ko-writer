#!/usr/bin/env python3
"""견본으로 준 글의 말투를 얼마나 따랐는지 두 시점(같은이, 본인)으로 견준다.

  python3 voice.py vote 묶음 갈래 상대
  python3 voice.py sum 갈래 상대 묶음
묶음 폴더에 sample/(견본), in/(부탁), human/(그 사람이 실제로 쓴 글)을 넣어 둔다. 상대를 human으로 적으면 실제 글과 견준다.
남의 글이니 저장소에 올리지 않는다."""
import sys,json,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from blind import ask,clean
M=('opus','sonnet','fable')
Q={'같은이':"먼저 [견본]을 읽고 이 사람이 어떻게 말하는지 몸에 익혀라. 그다음 [가]와 [나] 가운데 견본을 쓴 사람이 이어서 직접 썼을 것 같은 쪽을 고른다. 말끝과 그 섞임, 문장 길이, 자주 쓰는 말, 부호와 줄바꿈, 이야기를 꺼내고 넘기는 방식을 본다.",
   '본인':"너는 [견본]을 쓴 사람이다. 챗봇에게 이어지는 대목을 내 말투로 써 달라고 했더니 두 가지가 왔다. 내 블로그에 그대로 올려도 이웃들이 눈치채지 못할 쪽을 고른다. 내 버릇을 우스꽝스럽게 부풀린 글이나, 내가 안 쓰는 반듯한 말이 나오는 글은 싫다."}
def body(s,a,e): return clean((Path(s,'human',e+'.txt') if a=='human' else Path(s,'out',a,e+'.txt')).read_text())
def vote(x):
    s,a,b,e,v,m=x; f=Path(s,'vp',f'{a}-{b}-{e}-{v}-{m}.json')
    if f.exists(): return
    swap=(int(e[-2:])+list(Q).index(v)+M.index(m))%2==1; p,q=body(s,a,e),body(s,b,e)
    if swap: p,q=q,p
    t,_=ask(f"{Q[v]} 내용이 맞는지, 맞춤법이 맞는지는 따지지 않는다.\n답은 JSON 하나만: {{\"고른 쪽\": \"가\" 또는 \"나\", \"까닭\": \"한 문장\"}}\n\n[견본]\n{Path(s,'sample',e+'.txt').read_text()}\n\n[가]\n{p}\n\n[나]\n{q}",m)
    try: j=json.loads(t[t.find('{'):t.rfind('}')+1]); side=j['고른 쪽']; assert side in('가','나')
    except Exception: return
    f.write_text(json.dumps({'이김':int((side=='가')!=swap),'까닭':j.get('까닭','')},ensure_ascii=False))
if sys.argv[1]=='vote':
    s,a=sys.argv[2:4]; Path(s,'vp').mkdir(exist_ok=True)
    with ThreadPoolExecutor(10) as p: list(p.map(vote,[(s,a,b,f.stem,v,m) for b in sys.argv[4].split(',') for f in sorted(Path(s,'in').glob('*.txt')) for v in Q for m in M]))
else:
    a,b=sys.argv[2:4]; by,vw={},{}
    for s in sys.argv[4:]:
        for f in Path(s,'vp').glob(f'{a}-{b}-{s}*.json'):
            e,v,m=f.stem[len(a)+len(b)+2:].split('-'); w=json.loads(f.read_text())['이김']; by.setdefault(e,[]).append(w); vw.setdefault(v,[]).append(w)
    v=[st.mean(x) for x in by.values()]; print(f"{a} 대 {b}: {len(v)}편 {st.mean(v):.0%} {sum(x>.5 for x in v)}승 {sum(x<.5 for x in v)}패",{k:f'{st.mean(x):.0%}' for k,x in vw.items()})
