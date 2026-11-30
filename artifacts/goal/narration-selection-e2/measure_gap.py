# -*- coding: utf-8 -*-
"""Quantify the representation gap: labeled brief fragments vs runtime SceneFact texts.

Inputs: labels-abn{,-2,-3}.jsonl (brief fragments, turn-level) and
.local/e2-gap/scene-facts.json (constrained projection of the same turns).
Metric per fragment: best longest-common-substring (LCS, punctuation stripped)
and best char-bigram Jaccard against the turn's runtime text pool
(facts + place/present/objects notes + licensed details/quotes).
"""
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GAP = ROOT / '.local/e2-gap/scene-facts.json'
STRIP = re.compile(r'[\s，,。；;：:、！？!?（）()「」“”"\'·…—\-]+')


def squash(text):
    return STRIP.sub('', text or '')


def bigrams(text):
    return {text[i:i + 2] for i in range(len(text) - 1)}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def lcs(a, b):
    if not a or not b:
        return 0
    return SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b)).size


def main():
    labels = []
    for name in ('labels-abn.jsonl', 'labels-abn2.jsonl', 'labels-abn3.jsonl'):
        for line in (HERE / name).read_text(encoding='utf-8').splitlines():
            if line.strip():
                labels.append(json.loads(line))
    runtime = {}
    for row in json.loads(GAP.read_text(encoding='utf-8')):
        if row.get('error'):
            continue
        texts = [f['text'] for f in row['facts']]
        if row.get('place'):
            texts.append(row['place'].get('note') or '')
        texts += [p.get('note') or '' for p in row.get('present') or []]
        texts += [o.get('note') or '' for o in row.get('objects') or []]
        licensed = row.get('licensed') or {}
        texts += licensed.get('details') or []
        texts += licensed.get('quotes') or []
        pool = runtime.setdefault(row['turn'], [])
        pool += [squash(t) for t in texts if t and squash(t)]
    report = {'turnsLabeled': len(labels), 'turnsWithRuntime': len(runtime),
              'turnsMatched': 0, 'fragments': 0, 'byClass': {}, 'unmatchedTurns': []}
    stats = {}
    for row in labels:
        turn = row['turn']
        pool = runtime.get(turn)
        if not pool:
            report['unmatchedTurns'].append(turn)
            continue
        report['turnsMatched'] += 1
        for fact in row['facts']:
            frag = squash(fact['text'])
            if not frag:
                continue
            best_l = max(lcs(frag, t) for t in pool)
            frag_bg = bigrams(frag)
            best_j = max(jaccard(frag_bg, bigrams(t)) for t in pool)
            bucket = stats.setdefault(fact['select'], {'n': 0, 'lcs8': 0, 'j50': 0, 'lcs': [], 'j': []})
            bucket['n'] += 1
            bucket['lcs8'] += int(best_l >= 8)
            bucket['j50'] += int(best_j >= 0.5)
            bucket['lcs'].append(best_l)
            bucket['j'].append(round(best_j, 3))
            report['fragments'] += 1
    for key, bucket in stats.items():
        lcs_sorted = sorted(bucket['lcs'])
        j_sorted = sorted(bucket['j'])
        mid = len(lcs_sorted) // 2
        report['byClass'][key] = {
            'n': bucket['n'],
            'lcs8Rate': round(bucket['lcs8'] / bucket['n'], 3),
            'jaccard50Rate': round(bucket['j50'] / bucket['n'], 3),
            'lcsMedian': lcs_sorted[mid],
            'jaccardMedian': j_sorted[mid],
        }
    (HERE / 'representation-gap-report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report['byClass'], ensure_ascii=False, indent=1))
    print('turns', report['turnsLabeled'], 'matched', report['turnsMatched'],
          'unmatched', report['unmatchedTurns'])
    print('WROTE', HERE / 'representation-gap-report.json')


if __name__ == '__main__':
    main()
