"""Fixed predictions and paired counts. No call to a language model."""
from direct_test import subset,check_direct
from diagnose import *
from prepare import key,n
from baseline import module
import csv,io
BASE=['copy','lower','denis','lexicon','default']
def tsv(path,rows):
    dest=io.StringIO(newline='')
    writer=csv.DictWriter(dest,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    put(path,dest.getvalue())
def table(rows,pred,seen,iso,panel):
    res=[]
    ids=[key(r) for r in rows]
    assert len(set(ids))==len(rows)
    meta={key(r):r for r in rows}
    for system,byid in pred.items():
        assert list(byid)==ids
        model,_,rev=system.partition('/')
        f=dict(iso=iso,panel=panel,model=model,version=rev or 'base')
        hits={i:n(v)==meta[i][3] for i,v in byid.items()}
        for tag,subset_ids in [('all',ids),('changed',[i for i in ids if changed(meta[i])]),('unseen',[i for i in ids if (meta[i][2],meta[i][4]) not in seen]),('newform',[i for i in ids if meta[i][2] not in seen])]:
            n_total=len(subset_ids);yes=sum(hits[i] for i in subset_ids)
            f.update({tag+'_n':n_total,tag+'_ok':yes,tag+'_pct':round(100*yes/n_total,5) if n_total else ''})
        f['gained']=f['lost']=''
        if rev=='r1':
            prev=pred[model+'/r0']
            f['gained']=sum(hits[i] and n(prev[i])!=meta[i][3] for i in ids)
            f['lost']=sum(not hits[i] and n(prev[i])==meta[i][3] for i in ids)
        res.append(f)
    return res
def score(use_saved=False):
    pinned=read(W/'freeze.json')
    results=[]
    for c in names:
        devrows=dev(c);seen={r[2] for r in devrows}|{(r[2],r[4]) for r in devrows}
        recipe=dict(case='lower',direction='S',confidence=80,support=2,stem=3,priority='learned',rules=[],exceptions=[])
        algos={'lexicon':fit(recipe|{'direction':'off'},devrows),'default':fit(recipe,devrows)}
        for m in models:
            d=W/'build'/m/c
            for rev in ['r0','r1']:
                t=read(d/(rev+'.json'))
                assert sha(j(t).encode())==pinned[m+'/'+c][rev]['json']
                algos[m+'/'+rev]=t
                if rev=='r1':
                    algos[m+'/ablated']=fit(t['program']|{'rules':[],'exceptions':[]},devrows)
        denis=module(c) if not use_saved else None
        for panel in ['natural','challenge','direct50']:
            rows=subset(c) if panel=='direct50' else read(W/'panels'/panel/(c+'.json'))
            ids=[key(r) for r in rows]
            forms={key(r):r[2] for r in rows}
            pred={'copy':forms,'lower':{i:w.lower() for i,w in forms.items()}}
            path=W/'predictions'/panel/(c+'.json')
            pred['denis']=read(path)['denis'] if use_saved else {i:denis(w) for i,w in forms.items()}
            for system,t in algos.items():pred[system]={i:predict(t,w) for i,w in forms.items()}
            if panel=='direct50':
                for m in models:
                    direct=read(W/'runs'/m/c/'direct.json')
                    check_direct(direct,c)
                    pred[m+'/direct']={i:direct[str(jj)] for jj,i in enumerate(ids,1)}
            if not use_saved:put(path,pred)
            pred_saved=read(path)
            assert pred==pred_saved
            results.extend(table(rows,pred_saved,seen,c,panel))
        print(c,len(results),flush=True)
    if use_saved:
        ref=list(csv.DictReader(io.StringIO((W/'scores.tsv').read_text(encoding='utf8')),delimiter='\t'))
        assert [{k:str(v) for k,v in r.items()} for r in results]==ref
        print('All scores verified.')
    else:tsv(W/'scores.tsv',results)
if __name__=='__main__':score('--offline' in sys.argv)
