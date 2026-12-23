from bench import *
from measure import tsv
import csv,random,statistics as stats,collections
def rowid(r):return r['iso'],r['panel'],r['model'],r['version']
data={rowid(r):r for r in csv.DictReader((W/'scores.tsv').read_text(encoding='utf8').splitlines(),delimiter='\t')}
def pct(c,m,v='r1',p='natural',k='all'):
    x=data[c,p,m,v]
    return 100*int(x[k+'_ok'])/int(x[k+'_n'])
def avg(m,v='r1',p='natural',k='all'):
    return stats.mean(pct(c,m,v,p,k) for c in names)
def diff(a,b,p='natural'):
    d=[pct(c,*a,p)-pct(c,*b,p) for c in names];rng=random.Random(24122026)
    dist=sorted(sum(rng.choices(d,k=20))/20 for _ in range(10000))
    return [round(t,3) for t in (stats.mean(d),dist[249],dist[9749])]+[sum(t>0 for t in d),sum(t<0 for t in d)]
if __name__=='__main__':
    for b in [(models[2],'r1'),('default','base'),(models[3],'ablated'),(models[3],'r0')]:
        print(b,diff((models[3],'r1'),b))
    print('direct',diff((models[3],'direct'),(models[1],'direct'),'direct50'))
    print('per model gains',[(m, sum(int(data[c,'natural',m,'r1']['gained']) for c in names),sum(int(data[c,'natural',m,'r1']['lost']) for c in names)) for m in models])
    print('cmn',pct('cmn',models[3],p='challenge'))
    print('dev',[(c,x['development']['changed']) for c,x in read(W/'sources.json')['summary'].items() if x['development']['changed']<1000])
    for p in ['natural','challenge']:
        print('total',p,[(m,sum(int(data[c,p,m,'r1']['all_ok']) for c in names)) for m in models])
    print('direct each', [(c, int(data[c,'direct50',models[-1],'direct']['all_ok'])) for c in names])
    print('actions',collections.Counter(v['action'] for v in read(W/'freeze.json').values()))
