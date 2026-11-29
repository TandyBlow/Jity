# -*- coding: utf-8 -*-
"""T23: pick real points with complete result lines for teacher narration.
A result line is kept only if it parses and does not look truncated (mid-word
ending, unbalanced brackets, ASCII leftovers). Points are deduped by their
fragment text so repeated runs do not multiply the corpus."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import renderer_dataset as rd
from role_parse import parse_result

TAIL_BAD = re.compile(r'[的了和与在向把被从对给拿的了着过]$')
ASCII_BAD = re.compile(r'[A-Za-z]{2,}')


def suspicious(line):
    if line.count('（') != line.count('）') or line.count('(') != line.count(')'):
        return True
    if ASCII_BAD.search(line):
        return True
    p = parse_result(line)
    if not p:
        return True
    body = re.sub(r'[（(][^）)]*[）)]', '', p['action']).strip()
    if len(body) < 6:
        return True
    if TAIL_BAD.search(body):
        return True
    return False


def main():
    rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for line in open(SA / name, encoding='utf8'):
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    gold = {r['id'] for r in json.load(open(SA / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')}
    clean, dropped = [], Counter()
    seen = {}
    for pid, row in sorted(rows.items()):
        results = row.get('resultLines') or []
        if not results:
            continue
        if any(suspicious(line) for line in results):
            dropped['truncated'] += 1
            continue
        frags = rd.fragments(row)
        if not any(k == 'result' for k, _ in frags):
            dropped['no_result_fragment'] += 1
            continue
        key = '|'.join(t for _, t in frags)
        if key in seen:
            seen[key]['also'].append(pid)
            continue
        seen[key] = {'id': pid, 'turnId': row['turnId'], 'pointId': row['pointId'],
                     'hasGold': pid in gold, 'fragments': [{'kind': k, 'text': t} for k, t in frags],
                     'also': []}
        clean.append(seen[key])
    (HERE / 'clean-points.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in clean), encoding='utf8')
    summary = {'cleanUnique': len(clean), 'withGold': sum(1 for r in clean if r['hasGold']),
               'withoutGold': sum(1 for r in clean if not r['hasGold']),
               'dropped': dict(dropped),
               'totalResultRows': sum(1 for r in rows.values() if r.get('resultLines'))}
    (HERE / 'clean-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
