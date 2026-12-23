"""Offline reproduction, Python 3.11+, standard library. Run inside a fresh checkout."""
import zipfile,csv
from measure import *
def verify():
    for file,digest in read(W/'checksums.json').items():
        x=(W/file).read_bytes()
        if not file.endswith('.zip'):x=x.replace(b'\r\n',b'\n')
        assert sha(x)==digest,file
    for z in sorted(W.glob('*.zip')):
        if z.name not in read(W/'checksums.json'):continue
        with zipfile.ZipFile(z) as archive:
            for rel in archive.namelist():
                path=(W/rel).resolve()
                assert path.is_relative_to(W) and path.relative_to(W).parts[0] in ('runs','predictions','panels','build')
                data=archive.read(rel)
                if path.exists():
                    assert path.read_bytes().replace(b'\r\n',b'\n')==data,rel
                else:
                    path.parent.mkdir(exist_ok=True,parents=True)
                    path.write_bytes(data)
    src=read(W/'sources.json')
    for c in names:
        previous=set(src['exclude'][c])
        for panel,d in src['summary'][c].items():
            path=W/'panels'/panel/(c+'.json')
            assert sha(path.read_bytes())==d['sha256']
            rows=read(path)
            assert len(rows)==d['tokens']
            ids={r[0] for r in rows}
            assert not (ids&previous)
            previous.update(ids)
    calls=list(csv.DictReader((W/'calls.tsv').read_text(encoding='utf8').splitlines(),delimiter='\t'))
    assert len(calls)==len({(a['model'],a['iso'],a['stage']) for a in calls})==480
    for a in calls:
        d=W/'runs'/a['model']/a['iso']
        assert sha((d/(a['stage']+'.json')).read_bytes())==a['output_sha256']
    frozen=read(W/'freeze.json')
    for c in names:
        for m in models:
            rec=frozen[m+'/'+c]
            assert rec['action']==output(c,m,5)['action']
            assert rec['options'][rec['action']]['allowed']
            for v,edit in [('r0','stay'),('r1',rec['action'])]:
                t=fit(revise(output(c,m,3),edit),dev(c))
                assert sha(j(t).encode())==rec[v]['json']
                assert sha((W/'build'/m/c/(v+'.lp')).read_text(encoding='utf8').encode())==rec[v]['lp']
                assert sum(predict(t,r[2])==r[3] for r in diagnostic(c))==rec[v]['diagnostic_correct']
    score(True)
if __name__=='__main__':verify()
