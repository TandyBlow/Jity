# -*- coding: utf-8 -*-
"""T34: invariants for the S35 real sanity transitions."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(line) for line in open(HERE / 'transitions.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for r in rows:
        if not isinstance(r.get('before'), int) or not isinstance(r.get('after'), int):
            problems.append(f"non_integer:{r.get('characterId')}:{r.get('turn')}")
            continue
        if r['delta'] != r['after'] - r['before']:
            problems.append(f"delta:{r.get('characterId')}:{r.get('turn')}")
        if not 0 <= r['after'] <= 100:
            problems.append(f"range:{r.get('characterId')}:{r.get('turn')}")
        if r['delta'] not in (-2, -1, 1):
            problems.append(f"unexpected_delta:{r['delta']}")
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
