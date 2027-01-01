#!/usr/bin/env python3
"""말끝을 센다. 존댓말 글에서 -습니다류와 -요류의 섞임, 가장 긴 같은 말끝 줄, 말끝 가짓수.

  python3 ends.py "0.16판=새글/out/old/*.txt" "지금=새글/out/now/*.txt"
사람이 존댓말로 쓴 블로그 글은 가장 흔한 말끝이 54%이고 57%가 -습니다와 -어요를 섞는다(docs/evidence.md 8번)."""
import re,sys,glob,statistics as st,collections
from pathlib import Path
def kind(s):
    s=re.sub(r'[^가-힣]+$','',s.strip())
    if not s: return None
    for p,k in ((r'거든요$','거든요'),(r'네요$','네요'),(r'(더라고요|더라구요|던데요)$','더라고요'),(r'(잖아요|죠|지요)$','죠'),(r'(ㄹ게요|[가-힣]게요)$','ㄹ게요'),(r'(는데요|은데요|ㄴ데요|인데요|한데요)$','는데요'),(r'(나요|까요|가요)$','까요'),(r'세요$','세요'),(r'답니다$','답니다'),(r'니다$','니다'),(r'니까$','니까'),(r'십시오$','십시오'),(r'요$','어요'),(r'다$','다')):
        if re.search(p,s): return k
    return '토막'
def stat(t):
    t=re.sub(r'^\s*[-•#*\d.]+\s.*$','',t,flags=re.M)
    e=[kind(x) for x in re.split(r'(?<=[.!?~])\s+|\n+',t) if len(x.strip())>3]; e=[x for x in e if x]
    return e
def rep(name,texts):
    R=[]
    for t in texts:
        e=stat(t); n=len(e)
        if n<5: continue
        yo=sum(x in('어요','네요','더라고요','죠','ㄹ게요','는데요','까요','세요','거든요') for x in e)/n; ni=sum(x in('니다','답니다','니까','십시오') for x in e)/n
        if yo+ni<.6: continue
        m=c=1
        for a,b in zip(e,e[1:]):
            c=c+1 if a==b else 1; m=max(m,c)
        top=collections.Counter(e).most_common(1)[0][1]/n
        R.append((yo,ni,m,top,len(set(e))/n**.5, 0.15<yo<.85 and .1<ni))
    if not R: return print(name,'없음')
    only=[r for r in R if r[0]>.85]; print(f"{name}: {len(R)}편 | -요만 {len(only)/len(R):.0%} 섞음 {sum(r[5] for r in R)/len(R):.0%} -니다만 {sum(r[1]>.85 for r in R)/len(R):.0%} | 가장 흔한 말끝 몫 {st.mean(r[3] for r in R):.0%} | 같은 말끝 가장 길게 {st.mean(r[2] for r in R):.1f}번", f"| -요 쓰는 글에서 '-어요' 몫 {st.mean(r[3] for r in R if r[0]>.5):.0%} 줄 {st.mean(r[2] for r in R if r[0]>.5):.1f} ({sum(r[0]>.5 for r in R)}편)" if any(r[0]>.5 for r in R) else '')
TAIL={'-거든요':r'거든요$','-고요':r'(?<!더라)[고구]요$','-더라고요':r'더라[고구]요$','-네요':r'네요$','-죠, -잖아요':r'(죠|지요|잖아요)$'}
def tail(name,texts):
    """'-요'를 섞어 쓴 글에서 이 말끝으로 끝난 문장이 백에 몇인지"""
    C=collections.Counter(); N=k=0
    for t in texts:
        t=re.sub(r'^\s*[-•#*\d.]+\s.*$','',t,flags=re.M)
        e=[x for x in (re.sub(r'[^가-힣]+$','',x.strip()) for x in re.split(r'(?<=[.!?~])\s+|\n+',t) if len(x.strip())>3) if x]
        if len(e)<5 or sum(bool(re.search('(요|니다|니까|시오)$',x)) for x in e)<.6*len(e) or sum(x.endswith('요') for x in e)<.15*len(e): continue
        k+=1; N+=len(e)
        for x in e:
            for n,r in TAIL.items(): C[n]+=bool(re.search(r,x))
    print(f'{name}: {k}편',*(f'{n} {100*C[n]/N:.1f}' for n in TAIL) if N else '')
if __name__=='__main__':
    f=tail if '--tail' in sys.argv else rep
    for a in sys.argv[1:]:
        if a=='--tail': continue
        n,_,g=a.partition('='); f(n,[Path(q).read_text() for p in g.split(',') for q in glob.glob(p)])
