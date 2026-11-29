# -*- coding: utf-8 -*-
"""N52: cross-world narration evaluation. World 1 = drill world data used by
N16-N51; world 2 = hand-authored mistport set (points.jsonl + references.json).
Arms: verbatim source concat, N27 projection, N51 lexicon trained on world 1;
grouping model trained on world 1 and tested on world 2."""
import difflib
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import check_natural as cn
import edit_lexicon as el
import render_program as rp
import renderer_dataset as rd

HASH_DIM = 1 << 12
W1_NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '林亦舟', '楚子航', '凯撒', '顾岚', '唐骁', '夏弥', '绘梨衣',
            '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史', '阿豹', '对方']
W1_PLACES = ('屋', '右', '左', '巷')
W2_NAMES = ['沈砚', '阿莉亚', '博林', '卡斯', '温婆婆']
W2_PLACES = ('北', '仓', '灯', '栈', '礁')


def load_jsonl(path):
    return [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]


def rows_of(rows):
    return {r['id']: r for r in rows}


def grams(text):
    return [text[i:i + 2] for i in range(len(text) - 1)]


def features(pair, names, places, structured=False):
    a, b = pair['textA'], pair['textB']
    out = [f'k:{pair["kindA"]}>{pair["kindB"]}', f'la:{min(len(a) // 8, 6)}', f'lb:{min(len(b) // 8, 6)}',
           'bname' if any(b.startswith(n) for n in names) else '',
           'aname' if any(a.startswith(n) for n in names) else '',
           'bplace' if b.startswith(places) else '',
           'bos' if not pair.get('prev') else '',
           'eos' if not pair.get('next') else '']
    if not structured:
        out += ['ga:' + g for g in grams(a)[:40]]
        out += ['gb:' + g for g in grams(b)[:40]]
        out += ['gp:' + g for g in grams(pair.get('prev', ''))[:20]]
        out += ['gn:' + g for g in grams(pair.get('next', ''))[:20]]
    return [x for x in out if x]


def build_pairs(refs, rows, names, places):
    data = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        clause_of = {}
        for ci, clause in enumerate(ref['clauses']):
            for i in clause['sources']:
                clause_of[i] = ci
        for i in range(len(frags) - 1):
            if i not in clause_of or i + 1 not in clause_of:
                continue
            data.append({'point': ref['id'], 'textA': frags[i][1], 'kindA': frags[i][0],
                         'textB': frags[i + 1][1], 'kindB': frags[i + 1][0],
                         'prev': frags[i - 1][1] if i > 0 else '',
                         'next': frags[i + 2][1] if i + 2 < len(frags) else '',
                         'join': int(clause_of[i] == clause_of[i + 1])})
    return data


def train(pairs, names, places, structured=False):
    hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
    X = hasher.transform([features(p, names, places, structured) for p in pairs])
    y = np.array([p['join'] for p in pairs])
    model = LogisticRegression(max_iter=2000, C=0.5, class_weight='balanced')
    model.fit(X, y)
    return model, X, y


def predict(model, pairs, names, places, structured=False):
    hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
    X = hasher.transform([features(p, names, places, structured) for p in pairs])
    return model.predict(X)


def lopo(pairs, names, places, structured=False):
    points = sorted({p['point'] for p in pairs})
    preds, ys = [], []
    for point in points:
        tr = [p for p in pairs if p['point'] != point]
        te = [p for p in pairs if p['point'] == point]
        if len({p['join'] for p in tr}) < 2:
            pred = np.ones(len(te), dtype=int)
        else:
            model, _, _ = train(tr, names, places, structured)
            pred = predict(model, te, names, places, structured)
        preds.extend(int(x) for x in pred)
        ys.extend(p['join'] for p in te)
    return {'acc': round(accuracy_score(ys, preds), 3), 'f1': round(f1_score(ys, preds), 3),
            'pairs': len(ys), 'joinPred': int(sum(preds))}


def sim(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def join_prf(y, pred):
    tp = sum(1 for a, b in zip(y, pred) if a == 1 and b == 1)
    fp = sum(1 for a, b in zip(y, pred) if a == 0 and b == 1)
    fn = sum(1 for a, b in zip(y, pred) if a == 1 and b == 0)
    p = tp / max(1, tp + fp)
    r = tp / max(1, tp + fn)
    return {'joinP': round(p, 3), 'joinR': round(r, 3)}


def arm_rows(ref, frags, names, lexicon):
    out = []
    for clause in ref['clauses']:
        src = '，'.join(frags[i][1] for i in clause['sources'])
        proj = '，'.join((rp.project_v3(frags[i][1], names) or frags[i][1]) if frags[i][0] == 'fact'
                        else frags[i][1] for i in clause['sources'])
        lex = el.apply_ops(src, lexicon['dels'], lexicon['inss'])
        out.append({'gold': clause['text'].rstrip('。'), 'src': src, 'proj': proj, 'lex': lex,
                    'projChanged': proj != src})
    return out


def summarize_arms(rows):
    summary = {}
    for arm in ('src', 'proj', 'lex'):
        scores = [sim(r[arm], r['gold']) for r in rows]
        lengths = [len(r[arm]) / max(1, len(r['gold'])) for r in rows]
        summary[arm] = {'charSim': round(statistics.mean(scores), 3),
                        'median': round(statistics.median(scores), 3),
                        'lenRatio': round(statistics.mean(lengths), 2),
                        'exact': sum(1 for s in scores if s == 1.0)}
    return summary


def main():
    world = json.load(open(HERE / 'world.json', encoding='utf8'))
    w2_rows = load_jsonl(HERE / 'points.jsonl')
    w2_map = rows_of(w2_rows)
    refs = json.load(open(HERE / 'references.json', encoding='utf8'))
    refs_a = [r for r in refs if r['ref'] == 'A']

    # 1. gold checks (N16 checker with this world's names)
    cn.NAMES = W2_NAMES
    checks = []
    for ref in refs:
        res = cn.check_ref(ref, w2_map)
        checks.append({'id': ref['id'], 'ref': ref['ref'], 'clauses': res['clauses'],
                       'omitted': len(res['omitted']), 'problems': res['problems']})
    bad = sum(len(c['problems']) for c in checks)

    # 2. surface arms on world 2 (ref A) and world 1 calibration
    w1_rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for row in load_jsonl(SA / name):
            w1_rows[row['id']] = row
    w1_refs = [r for r in json.load(open(SA / 'natural-reference.json', encoding='utf8'))
               if not r['note'].startswith('策略 B')]
    w1_pairs = el.pairs_of(w1_refs, w1_rows)
    from collections import Counter
    del_counts, ins_counts = Counter(), Counter()
    for d in w1_pairs:
        for kind, span in el.extract(d['src'], d['tgt']):
            (del_counts if kind == 'del' else ins_counts)[span] += 1
    lexicon = {'dels': [s for s, n in del_counts.most_common() if n >= 2],
               'inss': {s: s for s, n in ins_counts.most_common() if n >= 2}}

    w2_frags = {r['id']: rd.fragments(w2_map[r['id']]) for r in refs_a}
    w2_surface = {r['id']: arm_rows(r, w2_frags[r['id']], W2_NAMES, lexicon) for r in refs_a}
    flat_w2 = [row for rows in w2_surface.values() for row in rows]
    changed = [r for r in flat_w2 if r['projChanged']]
    projection_subset = {'clauses': len(changed),
                         'src': round(statistics.mean(sim(r['src'], r['gold']) for r in changed), 3),
                         'proj': round(statistics.mean(sim(r['proj'], r['gold']) for r in changed), 3)}
    w1_frags = {r['id']: rd.fragments(w1_rows[r['id']]) for r in w1_refs}
    w1_flat = [row for r in w1_refs for row in arm_rows(r, w1_frags[r['id']], W1_NAMES, lexicon)]

    # 3. grouping: world 1 train -> world 2 test
    g1 = build_pairs(w1_refs, w1_rows, W1_NAMES, W1_PLACES)
    g2 = build_pairs(refs_a, w2_map, W2_NAMES, W2_PLACES)
    y2 = np.array([p['join'] for p in g2])
    def kind_stats(pairs):
        stats = {}
        for p in pairs:
            key = f"{p['kindA']}->{p['kindB']}"
            hit, total = stats.get(key, (0, 0))
            stats[key] = (hit + p['join'], total + 1)
        return {k: f'{v[0]}/{v[1]}' for k, v in sorted(stats.items())}

    grouping = {'w1': {'pairs': len(g1), 'joinRate': round(sum(p['join'] for p in g1) / len(g1), 3),
                       'lopo': lopo(g1, W1_NAMES, W1_PLACES), 'byKind': kind_stats(g1)},
                'w2': {'pairs': len(g2), 'joinRate': round(float(y2.mean()), 3),
                       'byKind': kind_stats(g2),
                       'alwaysJoin': {'acc': round(accuracy_score(y2, np.ones_like(y2)), 3),
                                      'f1': round(f1_score(y2, np.ones_like(y2)), 3)}}}
    for key, names, places, structured in (
            ('deployed', W1_NAMES, W1_PLACES, False),
            ('entityAware', W2_NAMES, W2_PLACES, False),
            ('structOnly', W2_NAMES, W2_PLACES, True)):
        model, _, _ = train(g1, names if key != 'deployed' else W1_NAMES,
                            places if key != 'deployed' else W1_PLACES, structured)
        pred = predict(model, g2, names, places, structured)
        hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
        X2 = hasher.transform([features(p, names, places, structured) for p in g2])
        proba = model.predict_proba(X2)[:, 1]
        top = np.zeros(len(y2), dtype=int)
        top[np.argsort(-proba)[:int(y2.sum())]] = 1
        grouping['w2'][key] = {'acc': round(accuracy_score(y2, pred), 3),
                               'f1': round(f1_score(y2, pred), 3),
                               'auc': round(roc_auc_score(y2, proba), 3),
                               'joinPred': int(pred.sum()), **join_prf(list(y2), list(pred)),
                               'topK': {'acc': round(accuracy_score(y2, top), 3),
                                        'f1': round(f1_score(y2, top), 3)}}
    model, _, _ = train(g2, W2_NAMES, W2_PLACES, False)
    pred = predict(model, g2, W2_NAMES, W2_PLACES, False)
    grouping['w2']['insample'] = {'acc': round(accuracy_score(y2, pred), 3),
                                  'f1': round(f1_score(y2, pred), 3)}
    grouping['w2']['lopo'] = lopo(g2, W2_NAMES, W2_PLACES)

    # 4. two references for the same point
    multi = []
    by_id = {}
    for ref in refs:
        by_id.setdefault(ref['id'], []).append(ref)
    for point_id, pair in by_id.items():
        if len(pair) < 2:
            continue
        a, b = pair[0], pair[1]
        frags = rd.fragments(w2_map[point_id])
        arms_a, arms_b = arm_rows(a, frags, W2_NAMES, lexicon), arm_rows(b, frags, W2_NAMES, lexicon)
        labels = {}
        for ref in (a, b):
            cited = {i for c in ref['clauses'] for i in c['sources']}
            labels[ref['ref']] = {(i, i + 1): int(any(i in c['sources'] and i + 1 in c['sources']
                                                       for c in ref['clauses']))
                                  for i in range(len(frags) - 1) if i in cited and i + 1 in cited}
        common = set(labels['A']) & set(labels['B'])
        agree = sum(1 for k in common if labels['A'][k] == labels['B'][k])
        multi.append({'id': point_id,
                      'clausesA': len(a['clauses']), 'clausesB': len(b['clauses']),
                      'verbatimA': round(statistics.mean(sim(r['src'], r['gold']) for r in arms_a), 3),
                      'verbatimB': round(statistics.mean(sim(r['src'], r['gold']) for r in arms_b), 3),
                      'projectedA': round(statistics.mean(sim(r['proj'], r['gold']) for r in arms_a), 3),
                      'projectedB': round(statistics.mean(sim(r['proj'], r['gold']) for r in arms_b), 3),
                      'commonPairs': len(common), 'labelAgree': f'{agree}/{len(common)}'})

    multi_summary = None
    if multi:
        pairs = sum(m['commonPairs'] for m in multi)
        agree = sum(int(m['labelAgree'].split('/')[0]) for m in multi)
        deltas = [abs(m['verbatimA'] - m['verbatimB']) for m in multi]
        multi_summary = {'points': len(multi), 'commonPairs': pairs,
                         'labelAgreement': round(agree / pairs, 3),
                         'meanAbsVerbatimDelta': round(statistics.mean(deltas), 3),
                         'maxAbsVerbatimDelta': round(max(deltas), 3)}
    out = {
        'world': {'id': world['id'], 'characters': len(world['characters']),
                  'locations': len(world['locations']), 'items': len(world['items']),
                  'points': len(w2_rows)},
        'goldCheck': {'refs': len(refs), 'problems': bad, 'byRef': checks},
        'surfaceW2': {'clauses': len(flat_w2), 'arms': summarize_arms(flat_w2),
                      'projectionSubset': projection_subset},
        'surfaceW1': {'clauses': len(w1_flat), 'arms': summarize_arms(w1_flat)},
        'lexicon': {'delSpans': len(lexicon['dels']), 'insSpans': len(lexicon['inss'])},
        'grouping': grouping,
        'multiRef': multi,
        'multiRefSummary': multi_summary,
    }
    (HERE / 'summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
