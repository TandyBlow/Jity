# -*- coding: utf-8 -*-
"""T47: merge the authored injury slices and check schema/invariants."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = ['synonym', 'degree', 'negation', 'pretense', 'role', 'temporal']
VALS = {
    'self_injured': {'yes', 'no', 'unknown'},
    'other_injured': {'yes', 'no', 'unknown'},
    'certainty': {'certain', 'uncertain', 'unknown'},
    'temporal': {'current', 'past', 'healed'},
    'severity': {'none', 'mild', 'moderate', 'severe', 'unknown'},
}


def main():
    rows, bad = [], []
    for name in PARTS:
        path = HERE / 'parts' / f'{name}.jsonl'
        part = [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]
        if len(part) != 60:
            bad.append(f'{name}:rows={len(part)}')
        for row in part:
            labels = row.get('labels') or {}
            for key, allowed in VALS.items():
                if labels.get(key) not in allowed:
                    bad.append(f'{row["id"]}:{key}={labels.get(key)}')
            if not isinstance(labels.get('negated'), bool) or not isinstance(labels.get('hypothetical'), bool):
                bad.append(f'{row["id"]}:bool')
            if not isinstance(row.get('evidence'), str):
                bad.append(f'{row["id"]}:evidence')
            elif row['evidence'] and row['evidence'] not in row['text']:
                bad.append(f'{row["id"]}:evidence-not-substring')
            if row.get('slice') != name:
                bad.append(f'{row["id"]}:slice={row.get("slice")}')
            if not 8 <= len(row.get('text', '')) <= 80:
                bad.append(f'{row["id"]}:len={len(row.get("text", ""))}')
            rows.append(row)
    ids = [r['id'] for r in rows]
    texts = [r['text'] for r in rows]
    if len(ids) != len(set(ids)):
        bad.append('duplicate-id')
    if len(texts) != len(set(texts)):
        bad.append(f'duplicate-text:{len(texts) - len(set(texts))}')
    for row in rows:
        labels = row['labels']
        if labels['self_injured'] == 'yes' and labels['severity'] == 'none':
            bad.append(f'{row["id"]}:injured-but-none')
        if labels['self_injured'] == 'no' and labels['severity'] not in ('none', 'unknown'):
            bad.append(f'{row["id"]}:not-injured-but-severity')
        if labels['self_injured'] == 'yes' and labels['temporal'] != 'current':
            bad.append(f'{row["id"]}:injured-not-current')
    by_slice = {}
    for row in rows:
        by_slice.setdefault(row['slice'], []).append(row)
    for part in by_slice.values():
        part.sort(key=lambda r: hashlib.sha256(r['id'].encode()).hexdigest())
        for i, row in enumerate(part):
            row['split'] = 'test' if i >= 50 else 'train'
    (HERE / 'injury-v1.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n'
                for name in PARTS for r in sorted(by_slice[name], key=lambda x: x['id'])),
        encoding='utf8')
    summary = {'rows': len(rows), 'splits': dict(Counter(r['split'] for r in rows)),
               'slices': dict(Counter(r['slice'] for r in rows)),
               'self': dict(Counter(r['labels']['self_injured'] for r in rows)),
               'other': dict(Counter(r['labels']['other_injured'] for r in rows)),
               'temporal': dict(Counter(r['labels']['temporal'] for r in rows)),
               'severity': dict(Counter(r['labels']['severity'] for r in rows)),
               'problems': bad[:40], 'problemCount': len(bad)}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
