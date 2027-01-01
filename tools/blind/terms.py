"""멀쩡한 업무 말을 괜히 풀어 쓴 곳을 센다. python3 terms.py 묶음 갈래,갈래"""
import sys,json; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor; from blind import ask,body,texts
Q='''너는 아래 [원문]이 쓰인 그 업계에서 십 년 넘게 일한 사람이다. 같은 일을 하는 사람들이 평소 문서에 그냥 쓰는 용어나 문장을, [고친 글]이 괜히 풀어 쓴 곳을 모두 찾아라. 풀어 쓴 탓에 말이 길어졌거나, 일을 모르는 사람이 쓴 것 같거나, 뜻이 흐려진 곳이다. 빈말, 번역투, 꾸밈말을 바꾸거나 뺀 것은 세지 않는다. 바꾼 말도 그 업계에서 흔히 쓰면 세지 않는다. 답은 JSON 하나만: {"곳":[{"전":"","후":""}]}. 없으면 빈 목록.'''
s=sys.argv[1]; A=sys.argv[2].split(','); O=Path(s,'terms'); O.mkdir(exist_ok=True)
def one(x):
    a,e,m=x; f=O/f'{a}-{e}-{m}.json'
    if f.exists(): return
    t,_=ask(f"{Q}\n\n[원문]\n{body(Path(s),e,'raw')}\n\n[고친 글]\n{body(Path(s),e,a)}",m); j=json.loads(t[t.find('{'):t.rfind('}')+1]); f.write_text(json.dumps(j,ensure_ascii=False))
L=[(a,e,m) for a in A for e in texts(Path(s)) for m in ('opus','sonnet') if (len(sys.argv)<4 or e in sys.argv[3].split(',')) and Path(s,'out',a,e+'.txt').exists()]
with ThreadPoolExecutor(8) as p: list(p.map(one,L))
for a in A:
    F=[json.loads(f.read_text())['곳'] for f in sorted(O.glob(a+'-*.json'))]; print(s,a,'답',len(F),'곳',sum(map(len,F)),'편당',round(sum(map(len,F))/max(1,len(F)),2))
