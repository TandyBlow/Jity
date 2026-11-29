# -*- coding: utf-8 -*-
"""N51: learn a surface edit lexicon (keep/delete/insert) from clause pairs and
apply it leave-one-point-out. The first rung of the LaserTagger-style route."""
import difflib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import renderer_dataset as rd

MAX_SPAN = 4


def pairs_of(refs, rows):
    out = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        for clause in ref['clauses']:
            src = '，'.join(frags[i][1] for i in clause['sources'])
            out.append({'point': ref['id'], 'src': src, 'tgt': clause['text'].rstrip('。')})
    return out


def extract(src, tgt):
    ops = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, src, tgt).get_opcodes():
        if tag == 'equal':
            continue
        d, ins = src[i1:i2], tgt[j1:j2]
        if tag in ('delete', 'replace') and 0 < len(d) <= MAX_SPAN:
            ops.append(('del', d))
        if tag in ('insert', 'replace') and 0 < len(ins) <= MAX_SPAN:
            ops.append(('ins', ins))
    return ops


def apply_ops(text, dels, inss):
    out = []
    i = 0
    while i < len(text):
        matched = False
        for span in dels:
            if span and text.startswith(span, i):
                i += len(span)
                matched = True
                break
        if matched:
            continue
        inserted = inss.get(text[i:i + 1])
        if inserted:
            out.append(inserted)
        out.append(text[i])
        i += 1
    return ''.join(out)


def main():
    refs = [r for r in json.load(open(HERE / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    rows = {r['id']: r for name in ('pairs.jsonl', 'inputs.jsonl')
            for r in (json.loads(l) for l in open(HERE / name, encoding='utf8') if l.strip())}
    data = pairs_of(refs, rows)
    points = sorted({d['point'] for d in data})
    f1s, exact, ratios, copy_f1 = [], 0, [], []
    for point in points:
        train = [d for d in data if d['point'] != point]
        test = [d for d in data if d['point'] == point]
        del_counts, ins_counts = Counter(), Counter()
        for d in train:
            for kind, span in extract(d['src'], d['tgt']):
                (del_counts if kind == 'del' else ins_counts)[span] += 1
        dels = [s for s, n in del_counts.most_common() if n >= 2]
        inss = {s: s for s, n in ins_counts.most_common() if n >= 2}
        for d in test:
            pred = apply_ops(d['src'], dels, inss)
            f1s.append(difflib.SequenceMatcher(None, pred, d['tgt']).ratio())
            copy_f1.append(difflib.SequenceMatcher(None, d['src'], d['tgt']).ratio())
            exact += pred == d['tgt']
            ratios.append(len(pred) / max(1, len(d['tgt'])))
    out = {'clauses': len(data), 'points': len(points),
           'lexiconCharSim': round(statistics.mean(f1s), 3),
           'copyCharSim': round(statistics.mean(copy_f1), 3),
           'exact': exact, 'lenRatio': round(statistics.mean(ratios), 2)}
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'edit-lexicon-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
