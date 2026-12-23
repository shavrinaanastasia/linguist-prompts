"""Deterministic FORM-only interpreter for the P3 language."""
from collections import Counter,defaultdict
import unicodedata as U
def n(s):return U.normalize('NFC',s)
def top(hist):return hist.most_common(1)[0]
def lower(a,case):
    if case=='turkish':a=a.replace('I','ı').replace('İ','i')
    return n(a.lower())
def orient(v,d):return v if d=='S' else v[::-1]
def fit(program,rows):
    p=program
    exact=defaultdict(Counter);folded=defaultdict(Counter)
    for r in rows:
        a,b=r[2:4]
        exact[a][b]+=1
        folded[lower(a,p['case'])][b]+=1
    exact={k:top(v)[0] for k,v in exact.items()}
    folded={k:top(v)[0] for k,v in folded.items()}
    freq=defaultdict(Counter)
    for a,b in folded.items():
        for side in p['direction']:
            if side not in ('P','S'):continue
            x=orient(a,side);y=orient(lower(b,p['case']),side)
            k=0
            while k<min(len(x),len(y)) and x[k]==y[k]:k+=1
            # Non-generalizable pairs vote against edits matching this edge.
            edit=(len(x)-k,y[k:]) if k>=p['stem'] and len(x)-k<=7 else None
            for z in range(1,min(7,len(x))+1):
                freq[side+x[-z:]][edit if edit and edit[0]<=z else None]+=1
    learned={}
    for k,cnt in freq.items():
        edit,sup=top(cnt)
        if edit and sup>=p['support'] and 100*sup>=p['confidence']*sum(cnt.values()):
            learned[k]=[*edit,sup]
    return dict(program=p,exact=exact,folded=folded,exceptions={lower(a,p['case']):b for a,b in p['exceptions']},learned=learned)
def infer(t,form):
    p=t['program'];a=n(form);b=lower(a,p['case'])
    if a in t['exact']:return t['exact'][a],'exact'
    if (p['case']!='keep' or a==b) and b in t['folded']:return t['folded'][b],'folded'
    if b in t['exceptions']:return n(t['exceptions'][b]),'exception'
    def manual():
        for i,(s,x,y,k) in sorted(enumerate(p['rules']),key=lambda e:-len(e[1][1])):
            w=orient(b,s)
            if len(w)-len(x)>=k and w.endswith(orient(x,s)):
                return n(orient(w[:-len(x)]+orient(y,s),s)),'rule'+str(i)
    def learned():
        cand=[]
        for side in ['S','P']:
            u=orient(b,side)
            for z in range(1,min(7,len(u))+1):
                rule=t['learned'].get(side+u[-z:])
                if rule:
                    cut,end,sup=rule
                    if len(u)-cut>=p['stem']:
                        cand.append((z,sup,n(orient(u[:len(u)-cut]+end,side))))
        if cand:return max(cand)[-1],'induced'
    out=manual() or learned() if p['priority']=='manual' else learned() or manual()
    return out or (a if p['case']=='keep' else b,'fallback')
def predict(t,form):return infer(t,form)[0]
def revise(p,key):
    changes={'stay':{},'lower':{'case':'lower'},'keep':{'case':'keep'},'no_manual':{'rules':[]},'no_learned':{'direction':'off'},'learnt_first':{'priority':'learned'},'manual_first':{'priority':'manual'},'cautious':{'confidence':95,'support':3,'stem':3},'liberal':{'confidence':67,'support':1,'stem':2},'both':{'direction':'SP'},'prefix':{'direction':'P'},'suffix':{'direction':'S'},'no_exceptions':{'exceptions':[]}}
    return p|changes[key]
def choices(p):
    options=['stay','lower','keep','no_manual','no_learned','learnt_first','manual_first','cautious','liberal','both','prefix','suffix','no_exceptions']
    return [k for k in options if k=='stay' or revise(p,k)!=p]
if __name__=='__main__':
    import sys,json
    from pathlib import Path
    t=json.loads(Path(sys.argv[1]).read_bytes())
    for form in sys.argv[2:]:print(form,*infer(t,form),sep='\t')
