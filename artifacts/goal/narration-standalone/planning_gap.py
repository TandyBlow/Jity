# -*- coding: utf-8 -*-
"""N50: paragraph-level gap between the program sentences and the gold clauses.
Quantifies merge degree, omissions, ordering and surface edits so a planning
model's decision space is explicit."""
import difflib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import renderer_dataset as rd

refs = [r for r in json.load(open(HERE / 'natural-reference.json', encoding='utf8'))
        if not r['note'].startswith('策略 B')]
pairs = {r['id']: r for name in ('pairs.jsonl', 'inputs.jsonl')
         for r in (json.loads(l) for l in open(HERE / name, encoding='utf8') if l.strip())}

merge_hist = Counter()
omitted = cited = 0
clause_counts, sentence_counts = [], []
surface = []
order_inversions = 0
multi_clause_points = 0
for ref in refs:
    frags = rd.fragments(pairs[ref['id']])
    sentence_counts.append(len(frags))
    clause_counts.append(len(ref['clauses']))
    seen = set()
    last_indices = []
    for clause in ref['clauses']:
        merge_hist[len(clause['sources'])] += 1
        for i in clause['sources']:
            seen.add(i)
        cited += len(clause['sources'])
        src = '，'.join(frags[i][1] for i in clause['sources'])
        gold = clause['text'].rstrip('。')
        surface.append(1 - difflib.SequenceMatcher(None, src, gold).ratio())
        if clause['sources'] != sorted(clause['sources']):
            order_inversions += 1
        if len(clause['sources']) > 1:
            multi_clause_points += 1
    omitted += len(frags) - len(seen)

out = {
    'points': len(refs),
    'programSentences': sum(sentence_counts),
    'goldClauses': sum(clause_counts),
    'sentencesPerPoint': round(sum(sentence_counts) / len(refs), 2),
    'clausesPerPoint': round(sum(clause_counts) / len(refs), 2),
    'mergeHistogram': dict(sorted(merge_hist.items())),
    'mergedClauses': sum(v for k, v in merge_hist.items() if k > 1),
    'mergeRate': round(sum(v for k, v in merge_hist.items() if k > 1) / sum(merge_hist.values()), 3),
    'citedFragments': cited,
    'omittedFragments': omitted,
    'orderInvertedClauses': order_inversions,
    'surfaceEditMedian': round(statistics.median(surface), 3),
}
print(json.dumps(out, ensure_ascii=False))
(HERE / 'planning-gap-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
