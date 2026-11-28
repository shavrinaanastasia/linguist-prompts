"""Run `python verify_results.py` alongside the six data files (requires PyYAML)."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
import unicodedata
from zipfile import ZipFile

import yaml


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(directory):
    checksums = json.loads((directory / 'checksums.json').read_bytes())
    for filename, expected in checksums.items():
        assert digest((directory / filename).read_bytes()) == expected, filename
    rows = json.loads((directory / 'metrics.json').read_bytes())
    index = {(r['model'], r['variant'], r['iso']): r for r in rows}
    models = sorted({r['model'] for r in rows})
    variants = ['base1', 'prof1']
    assert len(models) == 3 and len(index) == len(rows) == 60
    lookup = {}
    dev_pairs = {}
    with ZipFile(directory / 'inputs.zip') as archive, ZipFile(directory / 'artifacts.zip') as artifacts:
        manifest = json.loads(archive.read('data/manifest.json'))
        profiles = json.loads(archive.read('profiles/manifest.json'))['languages']
        assert len(manifest) == len(profiles) == 10
        for language in manifest:
            iso = language['iso']
            slug = language['name'].replace(' ', '').lower()
            assert digest(archive.read(f'profiles/{iso}.txt')) == profiles[iso]['sha256']
            used_sentences = set()
            for split, size in language['n'].items():
                raw = archive.read(f'data/{iso}/{split}.yaml')
                assert digest(raw) == language['sha256'][split]
                cases = yaml.load(raw, Loader=getattr(yaml, 'CSafeLoader', yaml.SafeLoader))['cases']
                sentences = {c['sentence_id'] for c in cases}
                assert len(cases) == size and used_sentences.isdisjoint(sentences)
                used_sentences.update(sentences)
                if split == 'dev':
                    dev_pairs[iso] = {(c['form'], c['upos']) for c in cases}
                else:
                    lookup[iso, split] = {(c['sentence_id'], c['token_id']): c for c in cases}
                    assert len(lookup[iso, split]) == size
            for variant in variants:
                ontology = digest(archive.read(f'ontologies/{variant}/{iso}.json'))
                for model in models:
                    row = index[model, variant, iso]
                    assert row['model'] == row['served_model']
                    assert row['ontology_sha256'] == ontology and row['dev_sha256'] == language['sha256']['dev']
                    if 'code_sha256' in row:
                        filename = f'{model}/{variant}/{iso}/{slug}_lemmatizer.py'
                        assert digest(artifacts.read(filename)) == row['code_sha256'], filename
    counts = defaultdict(lambda: [0, 0])
    seen = set()
    with gzip.open(directory / 'predictions.jsonl.gz', 'rt', encoding='utf-8') as stream:
        for line in stream:
            pred = json.loads(line)
            iso, split, mode = pred['iso'], pred['split'], pred['mode']
            run = pred['model'], pred['variant'], iso
            token = pred['sentence_id'], pred['token_id']
            key = run, mode, split, token
            assert key not in seen
            seen.add(key)
            case = lookup[iso, split][token]
            answer = pred['prediction']
            correct = isinstance(answer, str) and unicodedata.normalize('NFC', answer) == unicodedata.normalize('NFC', case['lemma'])
            assert correct == pred['correct']
            measures = ['empty_dev'] if mode == 'empty' else [split]
            if mode == 'full' and split == 'holdout' and (case['form'], case['upos']) not in dev_pairs[iso]:
                measures.append('unseen')
            for measure in measures:
                total = counts[run, measure]
                total[0] += int(correct)
                total[1] += 1
    for run, row in index.items():
        for measure, (good, n) in row['counts'].items():
            assert counts[run, measure] == [good, n], (run, measure)
            if n:
                assert math.isclose(row['metrics'][measure], 100 * good / n)
        if 'holdout' in row['counts']:
            assert row['counts']['holdout'][1] == len(lookup[run[2], 'holdout'])
            assert row['counts']['unseen'][1] == sum((c['form'], c['upos']) not in dev_pairs[run[2]] for c in lookup[run[2], 'holdout'].values())
    assert all(k in index[run]['counts'] for run, k in counts)
    pairs = json.loads((directory / 'paired.json').read_bytes())
    for pair, metrics in pairs.items():
        a, b = pair.split(' minus ')
        for metric, result in metrics.items():
            deltas = []
            for language in manifest:
                iso = language['iso']
                items = [(index[a, v, iso]['metrics'], index[b, v, iso]['metrics']) for v in variants]
                if all(metric in x and metric in y for x, y in items):
                    deltas.append(mean(x[metric] - y[metric] for x, y in items))
            if deltas:
                assert len(deltas) == result['n_languages'] and math.isclose(mean(deltas), result['delta'], abs_tol=1e-9)
            else:
                assert result is None
    print(f'Verified {len(index)} runs, {len(seen)} predictions, {len(manifest)} languages.')
    print('model,holdout,unseen,holdout2,empty_dev')
    for model in models:
        g = [row['metrics'] for row in rows if row['model'] == model]
        print(model, *(f'{mean(r[k] for r in g if k in r):.2f}' for k in ('holdout', 'unseen', 'holdout2', 'empty_dev')), sep=',')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path(__file__).resolve().parent)
    verify(parser.parse_args().directory)
