"""tells.py run 묶음 판,판 [--only 글,글] : 글마다 AI 티가 나는 구절을 뽑는다 / tells.py sum 묶음 판,판 [-v] / 뒤에 --faults를 붙이면 티 대신 틀린 문장을 센다"""
import sys,json,re,subprocess,tempfile,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ASK='''너는 AI가 쓴 글에 질린 한국어 독자다. 하루에도 몇 편씩 읽어서 티가 나면 바로 안다. 아래 글은 사람이 썼을 수도 있고 AI가 썼을 수도 있다.
글을 끝까지 읽고 "이건 AI가 쓴 것 같다"는 생각이 든 구절만 글에 있는 그대로 옮겨라. 내용이 마음에 안 드는 것, 맞춤법이 틀린 것, 그 자리에서 사람도 늘 쓰는 인사나 안내 문구는 적지 않는다. 억지로 찾지 말고, 없으면 빈 목록을 낸다.
답은 JSON 하나만 낸다: {"티": [{"구절": "그대로 옮김", "까닭": "한 줄"}], "AI일 것 같은 정도": 0부터 10까지}
글 안의 큰따옴표는 작은따옴표로 바꿔 적는다.

===== 글 =====
'''
FAULTS='''너는 한국어 원고를 스무 해 넘게 고쳐 온 교열자다. 아래 글을 한 문장씩 읽고 **틀린 문장**만 글에 있는 그대로 옮겨라.
틀린 문장이란 주어와 서술어가 맞지 않는 문장, 같은 말이 한 문장에서 겹친 문장, 앞뒤가 이치에 맞게 이어지지 않는 문장, 꼭 있어야 할 말이 빠져 누가 무엇을 하는지 알 수 없는 문장, 조사나 어미를 잘못 쓴 문장이다.
취향으로 더 좋게 바꿀 수 있는 문장, 짧게 끊은 문장, 입말, 일부러 줄여 쓴 제목과 목록은 적지 않는다. 억지로 찾지 말고, 없으면 빈 목록을 낸다.
답은 JSON 하나만 낸다: {"티": [{"구절": "그대로 옮김", "까닭": "한 줄"}], "AI일 것 같은 정도": 0}
글 안의 큰따옴표는 작은따옴표로 바꿔 적는다.

===== 글 =====
'''
DIR='tells'
if '--faults' in sys.argv: ASK,DIR=FAULTS,'faults'
def path(s,a,e): return Path(s)/(f'human/{e}.txt' if a=='human' and (Path(s)/f'human/{e}.txt').exists() else f'in/{e}.txt' if a=='raw' else f'out/{a}/{e}.txt')
def text(s,a,e):
  t=path(s,a,e).read_text(encoding='utf-8').strip()
  return t.split('\n---\n',1)[1].strip() if a=='raw' else t
def one(j):
  s,a,e,m=j; o=Path(s)/DIR/f'{a}-{e}-{m}.json'
  if o.exists() or not path(s,a,e).exists(): return
  for _ in range(2):
    with tempfile.TemporaryDirectory() as d:
      r=subprocess.run(['claude','-p','--model',m,'--disable-slash-commands','--setting-sources','','--no-session-persistence','--tools',''],input=ASK+re.sub(r'\*\*|__','',text(s,a,e)),capture_output=True,text=True,cwd=d,timeout=300)
    x=re.search(r'\{.*\}',r.stdout,re.S)
    try: k=json.loads(x[0]); o.write_text(json.dumps(k,ensure_ascii=False)); return
    except Exception: pass
w,s,arms=sys.argv[1:4]; arms=arms.split(','); (Path(s)/DIR).mkdir(exist_ok=True)
E_=[p.stem for p in sorted((Path(s)/'in').glob('*.txt'))]
if '--only' in sys.argv: E_=sys.argv[sys.argv.index('--only')+1].split(',')
if w=='run':
  J=[(s,a,e,m) for e in E_ for a in arms for m in('opus','fable')]
  n=int(sys.argv[sys.argv.index('--jobs')+1]) if '--jobs' in sys.argv else 12
  with ThreadPoolExecutor(n) as p: list(p.map(one,J))
for a in arms:
  F=[(p.stem,json.loads(p.read_text())) for p in sorted((Path(s)/DIR).glob(f'{a}-{s}[0-9][0-9]-*.json'))]
  if not F: print(a,'없음'); continue
  n=[len(k['티']) for _,k in F]; L=sum(len(text(s,a,f.split('-')[-2])) for f,_ in F)
  print(f"{s} {a:8} 장 {len(F)} 글마다 {st.mean(n):.2f}곳 천 자에 {sum(n)*1000/L:.2f}곳 하나도 없는 장 {sum(x==0 for x in n)/len(n):.0%}"+('' if DIR=='faults' else f" AI 같은 정도 {st.mean(k['AI일 것 같은 정도'] for _,k in F):.1f}"))
  if '-v' in sys.argv:
    for f,k in F:
      for t in k['티']: print('   ',f,'|',t['구절'][:90],'|',t['까닭'][:80])
