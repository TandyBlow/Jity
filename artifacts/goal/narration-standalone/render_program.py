# -*- coding: utf-8 -*-
"""N26: end-to-end program renderer on all gold points.
Arm A: one fragment per sentence; arm B: LOPO grouping model; arm C: B plus
the N25 projection rule. Compares with the hand-written gold."""
import difflib
import json
import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression

import renderer_dataset as rd
from edit_rule_prototype import HEAD
from train_renderer_boundary import HASH_DIM, features

HERE = Path(__file__).resolve().parent
EXIST = re.compile(r'^[^，]{0,6}里有(?P<entity>[^，。]+)(?:，(?P<attrs>.+))?$')


def project_v2(text):
    m = EXIST.match(text)
    if not m:
        return None
    attrs = [a for a in (m.group('attrs') or '').split('，') if a]
    if not attrs:
        return None
    head = next((i for i, a in enumerate(attrs) if HEAD.search(a)), 0)
    head_text = re.sub(r'^现', '', attrs[head])
    rest = [a for i, a in enumerate(attrs) if i != head]
    out = m.group('entity') + head_text
    if rest:
        out += '，' + '，'.join(rest)
    out = out.replace('而非', '，而不是')
    out = re.sub(r'无(?=[^，。]{1,4}(?:，|。|$))', '没有', out)
    return out


def strip_end(text):
    return text.rstrip('。')


NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '林亦舟', '楚子航', '凯撒', '顾岚', '唐骁',
         '夏弥', '绘梨衣', '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史', '阿豹', '对方']
LOC = '上内里下外中'
HEAD_V3 = re.compile(HEAD.pattern + '|落在')
VERB_START = re.compile(r'^(?:挂在|挂|扣在|扣|系着|系|压在|压|贴着|贴|挡着|挡|放在|放|落在|落|抽|朝)')


def project_v3(text, names):
    """N27 edit layer: frame drop, repeated-noun handling, attribute order,
    possessor ellipsis for named owners, narrow surface polish."""
    m = EXIST.match(text)
    if not m:
        return None
    entity = m.group('entity')
    attrs = [a for a in (m.group('attrs') or '').split('，') if a]
    if not attrs:
        return None
    head = next((i for i, a in enumerate(attrs) if HEAD_V3.search(a)), None)
    order = ([head] + [i for i in range(len(attrs)) if i != head]) if head is not None else list(range(len(attrs)))
    owner = entity.split('的')[0] if '的' in entity else ''
    tail = next((entity[-n:] for n in (4, 3, 2) if len(entity) > n and attrs[0].startswith(entity[-n:])), '')
    rendered = []
    for pos, idx in enumerate(order):
        attr = re.sub(r'^现(?=挂在|放在|戴在|扣在|系着|挡着|贴着|压在|斜挡|落在)', '', attrs[idx])
        if pos == 0:
            if head is not None:
                cut = next((n for n in (4, 3, 2) if len(attr) > n and attr.startswith(entity[-n:])), 0)
                rendered.append(entity + attr[cut:])
            elif owner in names and tail:
                rendered.append(attr)
            elif len(attr) >= 2 and attr[0] == entity[-1] and attr[1] in LOC:
                rendered.append(entity + attr[1:])
            elif len(attr) >= 3 and attr[1] == entity[-1]:
                rendered.append(entity + attr[2:])
            elif tail:
                rendered.append(entity + '，' + attr[len(tail):])
            else:
                rendered.append(entity + '，' + attr)
        else:
            rest = attr
            for n in (4, 3, 2):
                if len(attr) > n and attr.startswith(entity[-n:]) and VERB_START.match(attr[n:]):
                    rest = attr[n:]
                    break
            rendered.append(rest)
    out = '，'.join(r for r in rendered if r)
    out = out.replace('而非', '，而不是')
    out = re.sub(r'无(?=[^，。]{1,4}(?:，|。|$))', '没有', out)
    return out


def render(frags, joins, project=False, names=None):
    if project == 'v3':
        frags = [(k, project_v3(t, names or NAMES) or t) if k == 'fact' else (k, t) for k, t in frags]
    elif project:
        frags = [(k, project_v2(t) or t) if k == 'fact' else (k, t) for k, t in frags]
    clauses, cur = [], [frags[0]]
    for frag, join in zip(frags[1:], joins):
        if join:
            cur.append(frag)
        else:
            clauses.append(cur)
            cur = [frag]
    clauses.append(cur)
    texts = ['，'.join(f[1] for f in clause) for clause in clauses]
    return '。'.join(strip_end(t) for t in texts) + '。', len(clauses)


def bigrams(text):
    return {text[i:i + 2] for i in range(len(text) - 1)}


def score(rendered, gold):
    cover = bigrams(gold)
    return (round(1 - difflib.SequenceMatcher(None, rendered, gold).ratio(), 3),
            round(len(cover & bigrams(rendered)) / max(1, len(cover)), 3))


def main():
    rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for line in open(HERE / name, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                rows[row['id']] = row
    refs = [r for r in json.load(open(HERE / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    data = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        clause_of = {i: ci for ci, c in enumerate(ref['clauses']) for i in c['sources']}
        pairs = []
        for i in range(len(frags) - 1):
            textA, kindA = frags[i]
            textB, kindB = frags[i + 1]
            pairs.append(({'textA': textA, 'kindA': kindA, 'textB': textB, 'kindB': kindB,
                           'prev': frags[i - 1][1] if i > 0 else '',
                           'next': frags[i + 2][1] if i + 2 < len(frags) else ''},
                          int(clause_of.get(i) == clause_of.get(i + 1))))
        gold = '。'.join(strip_end(c['text']) for c in ref['clauses']) + '。'
        data.append({'id': ref['id'], 'frags': frags, 'pairs': pairs, 'gold': gold,
                     'prose': bool(rows[ref['id']].get('pointProse'))})

    all_pairs = [p for d in data for p, _ in d['pairs']]
    hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
    X = hasher.transform([features(p) for p in all_pairs])
    # LOPO predictions, one fit per point
    Xf = {d['id']: hasher.transform([features(p) for p, _ in d['pairs']]) for d in data}
    for d in data:
        train_ids = [o['id'] for o in data if o['id'] != d['id']]
        trainX = np.vstack([Xf[i].toarray() for i in train_ids])
        trainy = np.array([lab for o in data if o['id'] in train_ids for _, lab in o['pairs']])
        model = LogisticRegression(max_iter=2000, C=0.5, class_weight='balanced').fit(trainX, trainy)
        d['joins'] = [int(v) for v in model.predict(Xf[d['id']])]

    arms = {'A': [], 'B': [], 'C': [], 'D': []}
    per_point = []
    for d in data:
        frags = d['frags']
        join_all = [1] * (len(frags) - 1)
        outs = {
            'A': render(frags, [0] * (len(frags) - 1)),
            'B': render(frags, d['joins']),
            'C': render(frags, d['joins'], project=True),
            'D': render(frags, d['joins'], project='v3'),
        }
        row = {'id': d['id'], 'prose': d['prose'], 'fragments': len(frags)}
        for arm, (text, sentences) in outs.items():
            edit, cover = score(text, d['gold'])
            arms[arm].append((edit, cover, sentences))
            row[arm] = (edit, cover, sentences)
        per_point.append(row)
    summary = {'points': len(data)}
    for subset, filt in (('all', lambda r: True), ('prose8', lambda r: r['prose'])):
        ids = [r['id'] for r in per_point if filt(r)]
        for arm in ('A', 'B', 'C', 'D'):
            vals = [r[arm] for r in per_point if filt(r)]
            summary[f'{subset}-{arm}'] = {
                'editMean': round(sum(v[0] for v in vals) / len(vals), 3),
                'coverMean': round(sum(v[1] for v in vals) / len(vals), 3),
                'sentMean': round(sum(v[2] for v in vals) / len(vals), 2),
            }
    gold_sent = sum(len(r['gold'].split('。')) - 1 for r in data) / len(data)
    summary['goldSentMean'] = round(gold_sent, 2)
    (HERE / 'render-program-summary.json').write_text(
        json.dumps({'summary': summary, 'perPoint': per_point}, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    for r in per_point:
        print(r['id'], f"A {r['A']} B {r['B']} C {r['C']}")


if __name__ == '__main__':
    main()
