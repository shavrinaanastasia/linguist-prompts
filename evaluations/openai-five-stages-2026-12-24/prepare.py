"""Build a fixed evaluation panel from pinned UD sources. No model access."""
import unicodedata as U, collections as C, urllib.request,sys
from bench import W,read,put,j,sha,languages
def rank(s):return sha(('lex24-v1|'+s).encode())
def n(s):return U.normalize('NFC',s)
def loadfile(c,k,folder,hashes):
    repo,pfx=languages[c]
    if c=='nhi':repo='Western_Sierra_Puebla_Nahuatl-MesoTree'
    fn=pfx+'-ud-'+k+'.conllu'
    path=folder/(c+('' if k=='test' else '_'+k)+'.conllu')
    if not path.exists():
        assert fn in hashes
        path.parent.mkdir(parents=True,exist_ok=True)
        b=urllib.request.urlopen('https://raw.githubusercontent.com/UniversalDependencies/UD_'+repo+'/r2.19/'+fn,timeout=120).read()
        assert sha(b)==hashes[fn]
        path.write_bytes(b)
    b=path.read_bytes()
    assert hashes.setdefault(fn,sha(b))==sha(b),fn
    for i,block in enumerate(b.decode('utf-8-sig').replace('\r\n','\n').strip().split('\n\n'),1):
        sid=fn+':'+str(i)
        rows=[]
        for line in block.splitlines():
            v=line.split('\t')
            if len(v)!=10 or not v[0].isdigit() or v[3] in ('PUNCT','SYM','X','_') or v[1] in ('','_') or v[2] in ('','_'):continue
            rows.append([sid,int(v[0]),n(v[1]),n(v[2]),v[3],v[5]])
        if rows:yield sid,rows
def changed(r):return r[2].lower()!=r[3].lower() and not(r[4]=='NUM' and any(z.isdigit() for z in r[2]))
def key(r):return r[0]+':'+str(r[1])
def make(c,exclude,folder,hashes):
    splits=['test','dev','train'] if c in ('cmn','tam','wol','ind') else ['test']
    data={s:rows for k in splits for s,rows in loadfile(c,k,folder,hashes)}
    sig={s:' '.join(r[2].casefold() for r in v) for s,v in data.items()}
    used={sig[s] for s in exclude if s in data}
    candidates=[]
    for s in sorted(data,key=lambda t:('test.conllu:' not in t,'train.conllu:' in t,rank(t))):
        if sig[s] in used:continue
        candidates.append(s);used.add(sig[s])
    groups={'natural':[],'diagnostic':[],'challenge':[],'development':[]};sids=set()
    for name,size in [('natural',400),('diagnostic',250)]:
        for s in candidates:
            if s in sids:continue
            groups[name].extend(data[s]);sids.add(s)
            if len(groups[name])>=size:break
    hard={s:sorted([r for r in data[s] if changed(r)],key=lambda r:rank(key(r)))[:3] for s in candidates if s not in sids}
    target=min(300,int(sum(map(len,hard.values()))*.30))
    for s,rows in hard.items():
        if len(groups['challenge'])>=target:break
        if not rows:continue
        sids.add(s);groups['challenge'].extend(rows[:target-len(groups['challenge'])])
    dev=groups['development']
    rest=[]
    for s,rows in hard.items():
        if s in sids:continue
        dev.extend(rows[:1000-len(dev)])
        rest.extend(sorted([r for r in data[s] if not changed(r)],key=lambda r:rank(key(r)))[:3-len(rows)])
    dev.extend(sorted(rest,key=lambda r:rank(key(r)))[:1000])
    dev.sort(key=lambda r:rank(key(r)))
    sg=[set(r[0] for r in rows) for rows in groups.values()]
    assert sum(map(len,sg))==len(set.union(*sg))==len({sig[s] for s in set.union(*sg)})
    assert not set(exclude)&set.union(*sg)
    for name,rows in groups.items():
        if name in ('challenge','development'):assert max(C.Counter(r[0] for r in rows).values())<=3
        put(W/'panels'/name/(c+'.json'),rows)
    summary={k:dict(tokens=len(v),sentences=len({r[0] for r in v}),changed=sum(map(changed,v)),sha256=sha((W/'panels'/k/(c+'.json')).read_bytes())) for k,v in groups.items()}
    print(c,*[str(i['tokens'])+'/'+str(i['changed']) for i in summary.values()],flush=True)
    return summary
def main():
    config=read(W/'sources.json')
    summaries={c:make(c,config['exclude'][c],W/'UD',config['sha256']) for c in languages}
    assert summaries==config['summary']
if __name__=='__main__':main()
