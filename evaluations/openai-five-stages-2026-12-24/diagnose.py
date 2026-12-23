"""P4 validation and P5 handoff on diagnostic data only."""
from engine import fit,infer,predict,choices,revise
from induce import *
@lru_cache(None)
def diagnostic(c):return read(W/'panels'/'diagnostic'/(c+'.json'))
@lru_cache(None)
def run_diag(c,m,key):
    p=revise(output(c,m,3),key)
    t=fit(p,dev(c));checks=fixtures(c,m)
    test=diagnostic(c)
    results=[infer(t,r[2]) for r in test]
    hits=[a==r[3] for (a,_),r in zip(results,test,strict=True)]
    return dict(correct=sum(hits),n=len(test),fixtures=[predict(t,r[2])==r[3] for r in checks],answers=results,hits=hits)
def digest(c,m):
    base=run_diag(c,m,'stay');rows=diagnostic(c)
    errs=Counter();ok=Counter();samples={}
    for r,(answer,route),correct in zip(rows,base['answers'],base['hits'],strict=True):
        k=route+'/'+r[4]
        (ok if correct else errs)[k]+=1
        if not correct:samples.setdefault(k,[]).append([r[2],answer,r[3]])
    groups={k:dict(errors=n,correct=ok[k],examples=samples[k][:3]) for k,n in errs.most_common(12)}
    return dict(n=len(rows),correct=base['correct'],copy=sum(r[2]==r[3] for r in rows),lower=sum(r[2].lower()==r[3] for r in rows),groups=groups)
def stage4(c,m):
    return f"""P4 — independent diagnostic validation, compact edition 1. {names[c]} ({c}). No external data. Compare the measured result with copy and lowercase baselines. Choose one exact group key from groups to investigate (or "none" if empty). "ruleN" means zero-based manual rule. Group examples [form,predicted,gold] are errors. Distinguish observations from hypotheses, avoid asserting causes for all examples. Return only JSON {{"group":"route/UPOS","observation":"...","hypothesis":"...","alternative":"..."}}. Use one short sentence in Russian per text field. Do not propose a dictionary of fixes.
Analyzer spec: {j(output(c,m,3))}
Independent counts on diagnostic (not final test): {j(digest(c,m))}"""
def check4(o,c):
    assert all(isinstance(o[k],str) and o[k] for k in ['group','observation','hypothesis','alternative'])
def valid4(c,m,o):
    check4(o,c)
    assert o['group'] in (list(digest(c,m)['groups']) or ['none']),'use exact group key'
@lru_cache(None)
def variants(c,m):
    base=run_diag(c,m,'stay')
    stats={}
    for k in choices(output(c,m,3)):
        a=run_diag(c,m,k) if k!='stay' else base
        gain=sum(i and not b for i,b in zip(a['hits'],base['hits'],strict=True))
        lost=base['correct']+gain-a['correct']
        regression=sum(i and not b for i,b in zip(base['fixtures'],a['fixtures'],strict=True))
        stats[k]=dict(correct=a['correct'],gained=gain,lost=lost,fixture_loss=regression,allowed=k=='stay' or (gain>lost and regression==0))
    return stats
def stage5(c,m):
    return f"""P5 — handoff to a deterministic rebuild, compact edition 1. Language {names[c]} ({c}). Choose one allowed operation from diagnostics. Prefer a defensible net improvement; stay if evidence is weak. No combined edits, new exceptions or copying gold. Verify using the development checks, give a counterexample or a risk to review. "cautious" uses 95%/3/3, "liberal" 67%/1/2 (confidence/support/stem). Other actions only toggle the named feature. Only strict gains with zero loss of previously passed P2 checks can be accepted, "stay" is always allowed. No holdout data. Only JSON {{"action":"exact key","reason":"...","risk":"..."}}. Use one short sentence in Russian per text field.
P2 regression checks: {show(fixtures(c,m))}
P3: {j(output(c,m,3))}
P4: {j(output(c,m,4))}
Diagnostic alternatives: {j(variants(c,m))}"""
def valid5(c,m,o):
    assert all(isinstance(o[k],str) and o[k] for k in ['action','reason','risk'])
    assert variants(c,m).get(o['action'],{}).get('allowed'),'choose an allowed action'
def finish(c,m,limit):
    if not (W/'runs'/m/c/'03.json').exists():return
    s=run(c,m,'04',stage4,lambda o,c:valid4(c,m,o),limit)
    if s!='error':run(c,m,'05',stage5,lambda o,c:valid5(c,m,o),limit)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--workers',type=int,default=6);a.add_argument('--attempts',type=int,default=2)
    args=a.parse_args()
    with cf.ThreadPoolExecutor(args.workers) as pool:
        fs=[pool.submit(finish,c,m,args.attempts) for c in names for m in models]
        for f in cf.as_completed(fs):f.result()
