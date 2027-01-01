#!/usr/bin/env python3
"""플러그인으로 설치한 스킬을 /ko-writer로 불러 쓰게 한다. blind.py보다 실제로 쓰는 꼴에 가깝다.

  python3 real.py 묶음 갈래 ../../skills/ko-writer opus 6
토큰, 시간, 차례 수의 평균도 낸다. 스킬은 처음 부를 때 plug-갈래/에 옮겨 두고 쓴다.
같은 갈래를 한꺼번에 둘 돌리면 그 폴더를 서로 지우니 하나씩 돌린다."""
import os,re,sys,json,shutil,subprocess,tempfile
import statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); from blind import texts
d,arm,sk,model=Path(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4]; n=int(sys.argv[5])
o=d/'out'/arm; o.mkdir(parents=True,exist_ok=True); full=d/'full'/arm; full.mkdir(parents=True,exist_ok=True)
T='Read,Glob,Write,Edit,Agent,Skill'
P=Path(f'plug-{arm}').resolve()
if not (P/'skills/ko-writer/SKILL.md').exists() or (P/'skills/ko-writer/SKILL.md').read_text()!=Path(sk,'SKILL.md').read_text():
    shutil.rmtree(P,ignore_errors=True); (P/'.claude-plugin').mkdir(parents=True); shutil.copytree(sk,P/'skills/ko-writer')
    (P/'.claude-plugin/plugin.json').write_text(json.dumps({"name":"ko-writer","version":"0.0.1","description":"t"}))
ONLY=os.environ.get('KOW_ONLY','답은 글 본문만 낸다. 되물을 수 없으니 바로 쓴다. 바꾼 곳, 확인할 것은 붙이지 않는다.')
def one(e):
    if (o/f'{e}.txt').exists(): return
    job=re.sub(r"\n\n---\n\[[^\]]*\] ","\n\n",(d/f'in/{e}.txt').read_text().strip())+'\n\n'+ONLY
    with tempfile.TemporaryDirectory() as w:
        x=['--tools',T,'--allowedTools',T,'--permission-mode','acceptEdits','--plugin-dir',str(P)]; p='/ko-writer:ko-writer '+job
        r=subprocess.run(['claude','-p','--model',model,'--setting-sources','','--no-session-persistence','--output-format','json',*x],input=p,capture_output=True,text=True,cwd=w,timeout=590)
    try: j=json.loads(r.stdout); t=j['result']
    except Exception: print('실패',e,r.stdout[:150],r.stderr[:150]); return
    (full/f'{e}.json').write_text(json.dumps({'tok':j['usage']['output_tokens'],'sec':j['duration_ms']/1000,'turns':j['num_turns'],'text':t},ensure_ascii=False))
    t=re.split(r'^[#*\s]*(?:확인할 것|바꾼 곳)',t,flags=re.M)[0].strip().strip('-').strip()
    if len(t)>80: (o/f'{e}.txt').write_text(t+'\n')
with ThreadPoolExecutor(n) as p: list(p.map(one,texts(d)))
a=[json.loads(f.read_text()) for f in full.glob('*.json')]; print(arm,len(a),'출력',round(st.mean(x['tok'] for x in a)),'초',round(st.mean(x['sec'] for x in a)),'차례',round(st.mean(x['turns'] for x in a),1))
