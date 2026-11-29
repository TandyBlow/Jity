# -*- coding: utf-8 -*-
"""T38: verify each parse against the surface sentence: act verbs/objects and
order, negation marker, condition marker, reference pronoun/antecedent."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for r in rows:
        s, parse = r['surface'], r['parse']
        positions = []
        for act in parse.get('acts') or []:
            if act['verb'] not in s or act['object'] not in s:
                problems.append(f"act:{r['id']}")
                continue
            positions.append(s.index(act['verb']))
        if positions != sorted(positions):
            problems.append(f"order:{r['id']}")
        if parse.get('negation'):
            neg = parse['negation']
            if '不' not in s or neg['verb'] not in s or neg['object'] not in s:
                problems.append(f"negation:{r['id']}")
        if parse.get('condition'):
            if '如果' not in s or parse['condition']['state'] not in s:
                problems.append(f"condition:{r['id']}")
        if parse.get('reference'):
            ref = parse['reference']
            if ref['pronoun'] not in s or ref['antecedent'] not in s:
                problems.append(f"reference:{r['id']}")
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
