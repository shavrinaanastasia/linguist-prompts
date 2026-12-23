"""Run the original standalone lemmatize_word function, pinned and hash checked."""
from bench import W,sha,read
import ast,zipfile,urllib.request
REV='a48807db54d76aacefde550e5b25fb50abaa0bdd'
def module(c):
    z=W.parent/'denis.zip'
    if z.exists():
        with zipfile.ZipFile(z) as pack:
            raw=pack.read('universal-lemmatizer-'+REV+'/lemmatizers/'+c+'.py')
    else:
        path=W/'denis'/f'{c}.py'
        if not path.exists():
            raw=urllib.request.urlopen('https://raw.githubusercontent.com/DenisBaliuckij/universal-lemmatizer/'+REV+'/lemmatizers/'+c+'.py',timeout=60).read()
            assert sha(raw)==read(W/'modules.json')[c]['sha256']
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(raw)
        raw=path.read_bytes()
    assert sha(raw)==read(W/'modules.json')[c]['sha256']
    src=raw.decode()
    body=src[src.index('_BY_ENDING ='):]
    assert sha(body.encode())=='91228ad541609c486b187a39b6011b43f4044a8b75f3806602d9c5f90c769a5a'
    scope={t.targets[0].id:ast.literal_eval(t.value) for t in ast.parse(src).body if isinstance(t,ast.Assign) and isinstance(t.targets[0],ast.Name) and t.targets[0].id in ('LANGUAGE','EXCEPTIONS','LEMMAS','RULES','GUESS')}
    assert scope['LANGUAGE']['iso639_3']==c
    exec(body[:body.index('def lemmatize(text)')],scope)
    return lambda word:scope['lemmatize_word'](word)[0]
