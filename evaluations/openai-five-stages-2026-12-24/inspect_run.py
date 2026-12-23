"""Inspect one run. No model calls. Run verify.py first."""
from measure import *
from direct_test import direct
def main():
    a=argparse.ArgumentParser()
    a.add_argument('iso',choices=names);a.add_argument('model',choices=models)
    a.add_argument('--prompt',choices=['01','02','03','04','05','direct'])
    a.add_argument('--panel',choices=['natural','challenge','direct50'],default='natural')
    a.add_argument('--limit',type=int,default=8)
    x=a.parse_args();c=x.iso;m=x.model;p=x.panel
    if x.prompt:
        fn={'01':stage1,'02':stage2,'03':stage3,'04':stage4,'05':stage5,'direct':direct}[x.prompt]
        raw=fn(c,m)
        rows=csv.DictReader((W/'calls.tsv').read_text(encoding='utf8').splitlines(),delimiter='\t')
        a=next(r for r in rows if (r['iso'],r['model'],r['stage'])==(c,m,x.prompt))
        if int(a['attempt'])>1:
            raw+='\nStrict JSON required. Double-check the required schema, data types, permitted values, all mandatory fields and valid JSON escaping.'
        assert sha(raw.encode())==a['input_LF_sha256']
        print(raw);return
    print('ISO',c,m,p)
    for k in [2,3,4,5]:
        o=output(c,m,k);print('P'+str(k),j({a:b for a,b in o.items() if a not in ('rules','exceptions')}))
    rows=subset(c) if p=='direct50' else read(W/'panels'/p/(c+'.json'))
    preds=read(W/'predictions'/p/(c+'.json'))
    def pair(r):return [n(preds[m+'/'+v][key(r)]) for v in ('r0','r1')]
    print('Верно r0, r1, всего',*[sum(pair(r)[i]==r[3] for r in rows) for i in [0,1]],len(rows))
    if p=='direct50':
        import unicodedata as U
        strip=lambda a:''.join(ch for ch in U.normalize('NFD',a) if U.category(ch)!='Mn')
        ans=preds[m+'/direct']
        wrong=[r for r in rows if n(ans[key(r)])!=r[3]]
        print('Прямые ответы, верно',len(rows)-len(wrong),'из',len(rows))
        print('Совпадают после удаления Mn',sum(strip(ans[key(r)])==strip(r[3]) for r in rows))
        print('Ошибки прямого ответа · ID · FORM · LEMMA · ответ модели · r1')
        for r in wrong[:x.limit]:print(key(r),r[2],r[3],ans[key(r)],pair(r)[1],sep=' · ')
    for label,cond in [('Исправления',(False,True)),('Ухудшения',(True,False)),('Остались ошибки',(False,False))]:
        selected=[r for r in rows if tuple(a==r[3] for a in pair(r))==cond]
        print(label,len(selected),'ID · FORM · UPOS · LEMMA · r0 · r1')
        for r in selected[:x.limit]:print(key(r),r[2],r[4],r[3],*pair(r),sep=' · ')
if __name__=='__main__':main()
