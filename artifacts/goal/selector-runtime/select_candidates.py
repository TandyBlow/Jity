# -*- coding: utf-8 -*-
"""T102: train a verifier on authored narration outputs (accept/reject labels),
then use it to select among 3 runtime candidates per row."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_items(path):
    return {json.loads(l)['id']: json.loads(l) for l in open(path, encoding='utf8') if l.strip()}


def load_labels(path):
    return {json.loads(l)['id']: json.loads(l)['verdict'] for l in open(path, encoding='utf8') if l.strip()}


def authored_sets():
    sets = []
    # T66 I arm (mixed judge set)
    items = load_items(ROOT / '.local/model-eval/judge-K.jsonl')
    labels = load_labels(ROOT / '.local/model-eval/judge-K-out-all.jsonl')
    m = {x['jid']: x for x in json.load(open(ROOT / '.local/model-eval/map-K.json', encoding='utf8'))}
    for jid, it in items.items():
        if m.get(jid, {}).get('arm') == 'I':
            sets.append({'ds': 't66', 'text': it['output'], 'y': 1 if labels[jid] == 'accept' else 0})
    # Salt S/PA
    items = load_items(ROOT / 'artifacts/goal/holdout4-salt/judge-H4.jsonl')
    labels = load_labels(ROOT / 'artifacts/goal/holdout4-salt/judge-H4-out-a.jsonl')
    for it in items.values():
        sets.append({'ds': 'salt', 'text': it['output'], 'y': 1 if labels[it['id']] == 'accept' else 0})
    # Ferry structured
    items = load_items(ROOT / 'artifacts/goal/structured-input/judge-S.jsonl')
    labels = load_labels(ROOT / 'artifacts/goal/structured-input/judge-S-out-a.jsonl')
    for it in items.values():
        sets.append({'ds': 'ferry', 'text': it['output'], 'y': 1 if labels[it['id']] == 'accept' else 0})
    # Mine structured arm
    items = load_items(ROOT / 'artifacts/goal/holdout3-mine/judge-H3.jsonl')
    labels = load_labels(ROOT / 'artifacts/goal/holdout3-mine/judge-H3-out-a.jsonl')
    m = {x['jid']: x['arm'] for x in json.load(open(ROOT / 'artifacts/goal/holdout3-mine/judge-H3-map.json',
                                                    encoding='utf8'))}
    for it in items.values():
        if m.get(it['id']) == 's':
            sets.append({'ds': 'mine', 'text': it['output'], 'y': 1 if labels[it['id']] == 'accept' else 0})
    return sets


def fit(rows):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=6000)
    x = vec.fit_transform([r['text'] for r in rows])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['y'] for r in rows])
    return vec, clf


def main():
    rows = authored_sets()
    domains = sorted({r['ds'] for r in rows})
    lodo = {}
    for d in domains:
        tr = [r for r in rows if r['ds'] != d]
        te = [r for r in rows if r['ds'] == d]
        vec, clf = fit(tr)
        p = clf.predict(vec.transform([r['text'] for r in te]))
        lodo[d] = round(sum(int(v) == r['y'] for v, r in zip(p, te)) / len(te), 3)
    vec, clf = fit(rows)
    cands = {}
    for tag in ('', '-t07', '-t10'):
        path = ROOT / f'artifacts/goal/pipeline-runtime/assembled-split{tag}.jsonl'
        cands[tag or '-t02'] = {r['id']: r['text'] for r in
                                (json.loads(l) for l in open(path, encoding='utf8') if l.strip())}
    selected, stats = [], {}
    for rid in sorted(cands['-t02']):
        best, best_p = None, -1
        for tag, texts in cands.items():
            if rid not in texts:
                continue
            p = float(clf.predict_proba(vec.transform([texts[rid]]))[0, 1])
            if p > best_p:
                best, best_p = {'id': rid, 'text': texts[rid], 'source': tag}, p
        selected.append({'id': rid, 'text': best['text'], 'p': round(best_p, 3),
                         'source': best['source']})
        stats[best['source']] = stats.get(best['source'], 0) + 1
    (HERE / 'selected.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in selected),
                                         encoding='utf8')
    out = {'trainRows': len(rows), 'lodoAcc': lodo, 'selectedFrom': stats,
           'meanP': round(sum(x['p'] for x in selected) / len(selected), 3)}
    (HERE / 'select.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
