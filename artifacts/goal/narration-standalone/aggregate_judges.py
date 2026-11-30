# -*- coding: utf-8 -*-
"""Aggregate six-dimension judge results by arm.

Usage: python aggregate_judges.py <journal.jsonl>
"""
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'
DIMS = ('fact', 'info', 'permission', 'natural', 'literary', 'coherence')


def main(path):
    entries = {}
    for line in open(DATA / 'eval-candidates.jsonl', encoding='utf8'):
        row = json.loads(line)
        mapping = row.get('mapping') or {}
        arms = {}
        for candidate in row['candidates']:
            label = candidate['label']
            arm = mapping.get(label)
            if not arm:
                sig = ('这一回合的结算结果', '时间到了', '玩家这回合让')
                arm = 'model' if any(text in candidate['text'] for text in sig) else 'agent'
            arms[label] = {'text': candidate['text'], 'arm': arm}
        entries[row['id']] = {'mapping': mapping, 'candidates': arms}

    def arm_of(point_id, label, head):
        info = entries[point_id]
        norm = lambda value: ''.join(ch for ch in value if ch not in ' \n\r“”"')
        head = norm(head or '')
        if head:
            for cand in info['candidates'].values():
                if norm(cand['text']).startswith(head[:10]):
                    return cand['arm']
        return (info['mapping'] or {}).get(label)

    scores = []
    for line in open(path, encoding='utf8'):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get('type') != 'result':
            continue
        result = event.get('result') or {}
        if 'scores' not in result or result.get('id') not in entries:
            continue
        heads = result.get('heads') or {}
        for label, dims in result['scores'].items():
            arm = arm_of(result['id'], label, heads.get(label))
            if arm:
                scores.append({'id': result['id'], 'arm': arm, 'dims': dims})
    summary = {}
    for arm in sorted({s['arm'] for s in scores}):
        rows = [s['dims'] for s in scores if s['arm'] == arm]
        if not rows:
            continue
        summary[arm] = {dim: round(statistics.mean(r.get(dim, 0) for r in rows), 2) for dim in DIMS}
        summary[arm]['n'] = len(rows)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    per_point = {}
    for s in scores:
        per_point.setdefault(s['id'], {}).setdefault(s['arm'], []).append(s['dims'])
    for pid, arms in per_point.items():
        line = {}
        for arm, rows in arms.items():
            line[arm] = round(statistics.mean(sum(r.values()) / len(DIMS) for r in rows), 2)
        print(pid, json.dumps(line, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('usage: python aggregate_judges.py <journal.jsonl>')
    main(sys.argv[1])
