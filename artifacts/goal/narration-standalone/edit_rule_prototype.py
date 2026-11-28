# -*- coding: utf-8 -*-
"""N25: how much of the in-clause rewrite can a deterministic rule do?
Projects '屋里有X，A，B' into 'X + head attribute + other attributes' and
compares it with the hand-written gold clause."""
import difflib
import json
import re
import statistics
from pathlib import Path

import renderer_dataset as rd

HERE = Path(__file__).resolve().parent
EXIST = re.compile(r'^(?:屋里|房间里有|屋内有)?有?(?P<entity>[^，。]+)，(?P<attrs>.+)$')
HEAD = re.compile(r'挂在|放在|戴在|扣在|系着|挡着|贴着|压在|斜挡')


def project(text):
    m = re.match(r'^[^，]{0,6}里有(?P<entity>[^，。]+)(?:，(?P<attrs>.+))?$', text)
    if not m:
        return None
    entity = m.group('entity')
    attrs = [a for a in (m.group('attrs') or '').split('，') if a]
    if not attrs:
        return None
    head = next((i for i, a in enumerate(attrs) if HEAD.search(a)), 0)
    order = [head] + [i for i in range(len(attrs)) if i != head]
    return entity + '，'.join([''] + [attrs[i] for i in order]).replace('，', '，', 1)


def main():
    rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for line in open(HERE / name, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                rows[row['id']] = row
    refs = [r for r in json.load(open(HERE / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    rule_scores, base_scores, n = [], [], 0
    examples = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        for clause in ref['clauses']:
            if len(clause['sources']) != 1:
                continue
            i = clause['sources'][0]
            if frags[i][0] != 'fact':
                continue
            projected = project(frags[i][1])
            if not projected:
                continue
            n += 1
            rule_scores.append(difflib.SequenceMatcher(None, projected, clause['text']).ratio())
            base_scores.append(difflib.SequenceMatcher(None, frags[i][1], clause['text']).ratio())
            if len(examples) < 3:
                examples.append({'source': frags[i][1][:60], 'rule': projected[:60], 'gold': clause['text'][:60]})
    out = {
        'clauses': n,
        'ruleSimilarityMedian': round(statistics.median(rule_scores), 3) if rule_scores else None,
        'ruleSimilarityMean': round(sum(rule_scores) / len(rule_scores), 3) if rule_scores else None,
        'sourceSimilarityMedian': round(statistics.median(base_scores), 3) if base_scores else None,
        'ruleAtLeast08': sum(1 for s in rule_scores if s >= 0.8),
        'examples': examples,
    }
    (HERE / 'edit-rule-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({k: v for k, v in out.items() if k != 'examples'}, ensure_ascii=False))
    for e in examples:
        print('SRC:', e['source'])
        print('RULE:', e['rule'])
        print('GOLD:', e['gold'])


if __name__ == '__main__':
    main()
