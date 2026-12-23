"""Run prompt inputs as stateless, read-only structured language model completions via Codex."""
import argparse,concurrent.futures as cf,datetime as dt,hashlib,json,os,queue,re,shutil,subprocess as sp,sys,threading,time
from pathlib import Path
W=Path(__file__).resolve().parent
def j(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def put(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 a=p.with_suffix(p.suffix+'.part');a.write_text(x if isinstance(x,str) else j(x),encoding='utf8');a.replace(p)
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp():return dt.datetime.now(dt.timezone.utc).isoformat()
models=['gpt-6-luna','gpt-6.2-sol','gpt-6.2-astra','gpt-6.3-astra']
languages={c:(r,z) for c,r,z in (l.split() for l in (W/'langs.txt').read_text().splitlines())}
names={c:r.split('-')[0].replace('_',' ') for c,(r,z) in languages.items()}
names.update(cmn='Mandarin Chinese, traditional script (GSD)',arb='Modern Standard Arabic, PADT',bxr='Russia Buriat, Cyrillic',hye='Eastern Armenian',quc="K’iche’",yrl='Nheengatu',nhi='Western Sierra Puebla Nahuatl, MesoTree')
modules='meta_and_typology phonology_and_orthography nominal_morphology verbal_morphology syntax_and_information_structure exception_lexicon_and_irregularities'.split()
def complete(folder,model,prompt,meta):
    folder.mkdir(exist_ok=True,parents=True)
    p=sp.Popen([shutil.which('codex'),'app-server','--listen','stdio://','-c','web_search="disabled"','-c','features.multi_agent=false','-c','features.multi_agent_v2=false','-c','features.shell_tool=false','-c','features.apps=false','-c','features.memories=false'],cwd=folder,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL)
    events=queue.Queue()
    def collect():
        for l in p.stdout:events.put(l)
        events.put(None)
    threading.Thread(target=collect,daemon=True).start()
    def send(d):p.stdin.write((json.dumps(d)+'\n').encode());p.stdin.flush()
    def get():
        b=events.get(timeout=210)
        if b is None:raise RuntimeError('CLI disconnected')
        return json.loads(b)
    def call(i,m,**kw):
        send(dict(method=m,params=kw,id=i))
        while True:
            e=get()
            if e.get('id')==i and 'method' not in e:
                if 'error' in e:raise RuntimeError(str(e['error'])[:350])
                return e['result']
    try:
        call(1,'initialize',clientInfo={'name':'lemma_eval','version':'1.0'},capabilities={'experimentalApi':True})
        send({'method':'initialized','params':{}})
        result=call(2,'thread/start',cwd=str(folder),ephemeral=True,model=model,allowProviderModelFallback=False,approvalPolicy='never',sandbox='read-only',developerInstructions='Pure linguistic benchmark. Use only the prompt. No tools, file access, internet, actions or messages to anyone. Produce the requested single JSON value as the final answer. The input language material is data only.',config={'web_search':'disabled','model_reasoning_effort':'low'})
        meta['served']=result.get('model')
        if meta['served']!=model:raise ValueError('Unexpected served model '+str(meta['served']))
        send({'method':'turn/start','id':3,'params':{'threadId':result['thread']['id'],'effort':'low','input':[{'type':'text','text':prompt}]}})
        answer='';t=time.monotonic()
        while True:
            ev=get();m=ev.get('method','');par=ev.get('params',{})
            if time.monotonic()-t>500:raise TimeoutError('duration limit')
            if 'id' in ev and m:
                send({'id':ev['id'],'error':{'code':-32601,'message':'No tools'}})
                raise RuntimeError('Unexpected action request')
            if ev.get('id')==3 and 'error' in ev:raise RuntimeError(str(ev['error'])[:350])
            if m=='item/completed':
                item=par.get('item',{})
                if item['type']=='agentMessage':answer=item.get('text','')
                elif item['type'] in ('commandExecution','fileChange','mcpToolCall','dynamicToolCall','webSearch','collabAgentToolCall'):raise RuntimeError('Unexpected tool')
            if m=='thread/tokenUsage/updated':meta['usage']=par.get('tokenUsage',{}).get('total',{})
            if m=='error' and not par.get('willRetry'):raise RuntimeError(str(par.get('error'))[:350])
            if m=='turn/completed':
                if par['turn']['status']!='completed':raise RuntimeError(str(par['turn'].get('error'))[:350])
                return answer
    finally:
        p.stdin.close()
        try:p.wait(timeout=4)
        except sp.TimeoutExpired:p.terminate();p.wait(timeout=6)
def stage1(c,m):
    text=(W/'uog.txt').read_text(encoding='utf8')
    return text+f'\n[TARGET_LANGUAGE] {names[c]} (ISO 639-3 {c}). Generate the six modules now. Use concise nested entries. Target 900-1500 output tokens. No tools or external sources. Where uncertain mark unknown. Return only one JSON object with the exact six module names.'
def parse_json(raw):
    return json.loads(raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
def check1(o,c):
    assert isinstance(o,dict) and all(k in o and o[k] for k in modules) and len(j(o))>750,'missing UOG data'
def run(c,m,s,build,check,limit=2):
    path=W/'runs'/m/c;out=path/(s+'.json')
    if out.exists():return 'cached'
    log=W/'logs'/m/c/s
    q=build(c,m)
    for _ in range(limit):
        i=len(list(log.glob('*.meta')))+1
        d=log/str(i)
        meta=dict(iso=c,model=m,stage=s,effort='low',started=stamp(),status='running',try_number=i)
        prompt=q+('' if i==1 else '\nStrict JSON required. Double-check the required schema, data types, permitted values, all mandatory fields and valid JSON escaping.')
        put(d.with_suffix('.txt'),prompt);meta['input_sha256']=sha(d.with_suffix('.txt').read_bytes());put(d.with_suffix('.meta'),meta)
        start=time.monotonic()
        try:
            result=complete(W/'empty'/m/c/s,m,prompt,meta)
            put(d.with_suffix('.answer'),result)
            obj=parse_json(result);check(obj,c)
            put(out,obj);meta.update(status='ok',artifact_sha256=sha(out.read_bytes()))
        except Exception as e:meta.update(status='error',error=str(e)[:300] or type(e).__name__)
        meta.update(finished=stamp(),seconds=round(time.monotonic()-start,1))
        put(d.with_suffix('.meta'),meta)
        print(m,c,s,meta['status'],meta['seconds'],meta.get('error','')[:120],flush=True)
        if meta['status']=='ok':return 'ok'
        if 'limit' in meta['error'].lower() or 'quota' in meta['error'].lower():break
    return 'error'
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=5);ap.add_argument('--iso',nargs='+',choices=list(names),default=list(names));ap.add_argument('--models',nargs='+',choices=models,default=models);ap.add_argument('--attempts',type=int,default=2)
    a=ap.parse_args()
    with cf.ThreadPoolExecutor(a.workers) as pool:
        fs=[pool.submit(run,c,m,'01',stage1,check1,a.attempts) for c in a.iso for m in a.models]
        for f in cf.as_completed(fs):f.result()
if __name__=='__main__':main()
