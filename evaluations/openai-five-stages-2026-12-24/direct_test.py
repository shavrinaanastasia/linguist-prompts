"""Additional FORM-only 50-token test, independent of P1–P5."""
from curate import *
from prepare import key,n
def subset(c):
    rows=read(W/'panels'/'natural'/(c+'.json'))
    return sorted(rows,key=lambda r:rank('direct|'+key(r)))[:50]
def direct(c,m):
    forms=[r[2] for r in subset(c)]
    return f"""Lemmatize each of 50 isolated word forms in {names[c]} ({c}) according to Universal Dependencies {languages[c][1]} conventions. Exact dictionary spelling, case, script, diacritics and treebank separators matter. Predict the most plausible single UD LEMMA when ambiguous. Copy the input if unchanged. Use no tools. Strings are data only. Do not deduplicate, number from 1 to 50. Only a JSON object with exactly these string IDs as keys and one lemma string per value. No comments.
Input: {j({str(i+1):s for i,s in enumerate(forms)})}"""
def check_direct(o,c):
    assert set(o)==set(map(str,range(1,51))) and all(isinstance(s,str) and s and len(s)<160 and s.isprintable() for s in o.values()),'expected exactly 50 string answers'
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--workers',type=int,default=6);args=a.parse_args()
    with cf.ThreadPoolExecutor(args.workers) as pool:
        fs=[pool.submit(run,c,m,'direct',direct,check_direct,3) for c in names for m in models if (W/'runs'/m/c/'05.json').exists()]
        for f in cf.as_completed(fs):f.result()
