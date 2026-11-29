# -*- coding: utf-8 -*-
"""T21: invariants for the extracted sanity recalc events."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(line) for line in open(HERE / 'events.jsonl', encoding='utf8') if line.strip()]
    problems = []
    ids = set()
    for r in rows:
        if not isinstance(r.get('sanitySet'), int) or not 0 <= r['sanitySet'] <= 100:
            problems.append(f"range:{r.get('id')}")
        if not r.get('personality'):
            problems.append(f"no_personality:{r.get('id')}")
        if r.get('sanitySet') != r.get('currentSanity'):
            problems.append(f"changed_value:{r.get('id')}")
        if r.get('id') in ids:
            problems.append(f"duplicate_id:{r.get('id')}")
        ids.add(r.get('id'))
    print(json.dumps({'rows': len(rows), 'problems': problems}, ensure_ascii=False))
    print('total problems', len(problems))


if __name__ == '__main__':
    main()
