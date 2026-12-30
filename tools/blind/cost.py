"""판마다 글 한 편에 토큰과 시간을 얼마나 쓰나. cost.py 묶음/글,묶음/글 판,판"""
import sys,json,subprocess,tempfile,re,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def one(j):
    a,t=j; s,e=t.split('/'); job=re.sub(r"\n\n---\n\[[^\]]*\] ","\n\n",(Path(s)/f'in/{e}.txt').read_text().strip()); T="Read,Glob,Write,Edit"+("" if a.startswith('혼자') or a=='없음' else ",Agent")
    k=Path(a.replace('혼자','')).resolve(); p=job if a=='없음' else f"먼저 {k}/SKILL.md 를 읽고 그 글쓰기 지침을 그대로 따라 아래 부탁을 해라. 거기서 읽으라고 하는 참고 파일도 이 부탁에 필요한 것은 읽는다. 딸린 프로그램은 돌리지 말고 직접 읽어서 대신한다. 답은 글 본문만 낸다.\n\n===== 부탁 =====\n{job}"
    t0=time.time()
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(["claude","-p","--model","opus","--disable-slash-commands","--setting-sources","","--no-session-persistence","--tools",T,"--allowedTools",T,"--add-dir",str(k if a!='없음' else d),"--permission-mode","acceptEdits","--output-format","json"],input=p,capture_output=True,text=True,cwd=d,timeout=900)
    x=json.loads(r.stdout); x=x[-1] if isinstance(x,list) else x; o=i=c=w=0
    for m in x['modelUsage'].values(): o+=m['outputTokens']; i+=m['inputTokens']; c+=m['cacheReadInputTokens']; w+=m['cacheCreationInputTokens']
    return a,t,round(time.time()-t0),o,i,w,c,round(x['total_cost_usd'],3)
J=[(a,t) for t in sys.argv[1].split(',') for a in sys.argv[2].split(',')]
print('판 글 초 나온토큰 새입력 캐시쓰기 캐시읽기 비용($)')
with ThreadPoolExecutor(8) as p:
    for r in p.map(one,J): print(*r,flush=True)
