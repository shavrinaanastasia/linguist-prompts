"""Rebuild and fingerprint both versions before scoring. Never reads final test data."""
from diagnose import *
import clingo,generate as gen
def freeze():
    metadata={}
    for c in names:
        for m in models:
            data=dev(c)
            d=W/'build'/m/c
            o=[output(c,m,n) for n in range(1,6)]
            check1(o[0],c);check2(o[1],c);check3(o[2],c);valid4(c,m,o[3]);valid5(c,m,o[4])
            probes=fixtures(c,m)
            info=dict(stages=[sha((W/'runs'/m/c/('%02d.json'%n)).read_bytes()) for n in range(1,6)],
                      checks=[[r[0],r[1]] for r in probes],diagnostic=digest(c,m),options=variants(c,m),
                      action=o[4]['action'],clingo=clingo.__version__)
            for rev,k in [('r0','stay'),('r1',o[4]['action'])]:
                p=revise(o[2],k)
                t=fit(p,data)
                lp=gen.program(t)
                put(d/(rev+'.json'),t);put(d/(rev+'.lp'),lp)
                assert len(t['exact'])>0
                assert all(isinstance(predict(fit(p,[]),r[2]),str) for r in probes)
                test=gen.test(lp,t,probes)
                res=run_diag(c,m,k)
                info[rev]=dict(json=sha(j(t).encode()),lp=sha(lp.encode()),checks=sum(res['fixtures']),inverse=test,diagnostic_correct=res['correct'])
            metadata[m+'/'+c]=info
        print(c,len(metadata),flush=True)
    put(W/'freeze.json',metadata)
if __name__=='__main__':freeze()
