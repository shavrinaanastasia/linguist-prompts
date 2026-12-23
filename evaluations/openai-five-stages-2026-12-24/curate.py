"""P2. Select regression examples from observed UD annotations."""
from bench import *
from prepare import changed,rank
from collections import Counter
from functools import lru_cache
@lru_cache(None)
def dev(c):return read(W/'panels'/'development'/(c+'.json'))
@lru_cache(None)
def output(c,m,n):return read(W/'runs'/m/c/('%02d.json'%n))
@lru_cache(None)
def candidates(c):
    rows=dev(c)
    freq=Counter((r[2].lower(),r[4]) for r in rows)
    pool=[];seen=set()
    for diff,limit in [(True,24),(False,32)]:
        counts=Counter()
        for limit_pos in [3,32]:
            for r in sorted(rows,key=lambda r:(-freq[r[2].lower(),r[4]],rank(r[2]))):
                k=r[2],r[4]
                if len(pool)>=limit:break
                if k in seen or counts[r[4]]>=limit_pos or changed(r)!=diff:continue
                pool.append(r);seen.add(k);counts[r[4]]+=1
    return pool
def show(rows):return j([[i+1,*row[2:]] for i,row in enumerate(rows)])
def stage2(c,m):
    rows=dev(c)
    return f"""P2 — UD use case curation, constrained edition 1. Language {names[c]} ({c}).
Use the UOG as hypotheses, not evidence. Check against observed development ({len(rows)} tokens, {sum(map(changed,rows))} nontrivial). A fixed sampler capped at 3 tokens per sentence did the split. Gold may have annotation artifacts. You cannot see diagnostic or test.
Select exactly FIVE distinct integer row IDs from the numbered menu as regression checks. Prefer different operations, parts of speech, at least one unchanged if possible and an exception or counterexample. Do not change labels. Describe a corpus-specific risk and testable coverage in Russian, one short sentence each. Only JSON with keys ids (array of 5 integers), coverage (string), risk (string).
UOG: {j(output(c,m,1))}
Observed [id,FORM,LEMMA,UPOS,FEATS]: {show(candidates(c))}"""
def check2(o,c):
    v=o['ids'];assert len(v)==len(set(v))==5 and all(type(i)==int and 1<=i<=len(candidates(c)) for i in v),'invalid selection'
    assert all(isinstance(o[k],str) and o[k] for k in ['coverage','risk'])
def fixtures(c,m):
    p=candidates(c);return [p[i-1] for i in output(c,m,2)['ids']]
def batch(n,build,check):
    a=argparse.ArgumentParser()
    a.add_argument('--workers',type=int,default=6);a.add_argument('--attempts',type=int,default=2)
    a.add_argument('--iso',nargs='+',choices=list(names),default=list(names))
    a.add_argument('--models',nargs='+',choices=models,default=models)
    args=a.parse_args()
    with cf.ThreadPoolExecutor(args.workers) as pool:
        jobs=[pool.submit(run,c,m,'%02d'%n,build,check,args.attempts) for c in args.iso for m in args.models if (W/'runs'/m/c/('%02d.json'%(n-1))).exists()]
        for f in cf.as_completed(jobs):f.result()
if __name__=='__main__':batch(2,stage2,check2)
