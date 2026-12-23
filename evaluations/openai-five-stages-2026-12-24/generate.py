"""Inverse generation with Clingo 5.8 and the same edge inventory as the Python analyzer."""
from engine import orient,n,lower
def edits(t):
    yield from t['program']['rules']
    for edge,(drop,end,sup) in sorted(t['learned'].items()):
        d,x=edge[0],edge[1:]
        remain=len(x)-drop
        yield d,orient(x,d),orient(x[:remain]+end,d),max(0,t['program']['stem']-remain)
def program(t):
    import clingo
    def q(s):return str(clingo.String(s))
    lines=['% Ground with generate.py. lemma(L) is the query. FORM generation only.',
           '#defined edit/5.','#defined irregular/2.',
           'form(L,L,copy) :- lemma(L).',
           'form(L,F,irregular) :- lemma(L), irregular(L,F).',
           'form(L,F,N) :- lemma(L), edit(N,D,A,B,K), F=@inverse(L,D,A,B,K).',
           '#show form/3.']
    for i,(s,a,b,k) in enumerate(edits(t)):
        lines.append(f'edit({i},{q(s)},{q(a)},{q(b)},{k}).')
    for a,b in sorted(t['exceptions'].items()):
        lines.append(f'irregular({q(b)},{q(a)}).')
    return '\n'.join(lines)+'\n'
class Operations:
    def __init__(self,case):self.case=case
    def inverse(self,L,D,A,B,K):
        import clingo
        side=D.string;x=orient(lower(L.string,self.case),side)
        y=orient(B.string,side);k=len(x)-len(y)
        if k<K.number or not x.endswith(y):return []
        return [clingo.String(n(orient(x[:k]+orient(A.string,side),side)))]
def generate(source,t,lemmas):
    import clingo
    ctl=clingo.Control(['--models=1'])
    ctl.add('base',[],source+'\n'+'\n'.join('lemma('+str(clingo.String(a))+').' for a in sorted(set(lemmas))))
    ctl.ground([('base',[])],context=Operations(t['program']['case']))
    pairs=set()
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            for a in model.symbols(shown=True):
                l,f,i=a.arguments
                pairs.add((l.string,f.string,str(i)))
        assert handle.get().satisfiable
    return pairs
def test(lp,t,rows):
    from prepare import changed
    probes=rows[:5]
    results=generate(lp,t,[r[3] for r in probes])
    assert all((r[3],r[3],'copy') in results for r in probes)
    forms={(l,f) for l,f,i in results if i!='copy'}
    hard=[r for r in probes if changed(r)]
    return dict(queries=len(probes),nontrivial=len(hard),generated=sum((r[3],r[2]) in forms for r in hard),candidates=len(forms))
if __name__=='__main__':
    from bench import read,sys,Path
    t=read(Path(sys.argv[1]))
    for row in sorted(generate(program(t),t,sys.argv[2:])):print(*row,sep='\t')
