# -*- coding: utf-8 -*-
"""Check the new independent snow-station test set: schema, free-text checks,
name extension, and leakage against the harbor/mistport sets."""
import argparse
import difflib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-teacher'))
import check_freetext as cf

NAMES = ['岑野', '罗晴', '老葛', '小满']
ACTIONS = ['铲雪', '检查缆绳', '启动发电机', '包扎冻伤', '发信号弹', '修闸门', '搜寻背包', '拉缆车']


def longest_shared(a, b):
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best


def load(base, name):
    path = base / name
    return [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=str(HERE))
    ap.add_argument('--min-points', type=int, default=8)
    args = ap.parse_args()
    base = Path(args.dir)
    points = {p['id']: p for p in load(base, 'points.jsonl')}
    refs = {r['id']: r['text'] for r in load(base, 'refs.jsonl')}
    cf.NAMES = cf.NAMES + NAMES
    problems = []
    if len(points) < args.min_points:
        problems.append(f'points:{len(points)}')
    if set(points) != set(refs):
        problems.append(f'id_mismatch:{sorted(set(points) ^ set(refs))}')
    for pid, point in points.items():
        text = refs.get(pid, '')
        if not text:
            continue
        for issue in cf.check(point, text):
            problems.append(f'{pid}:{issue}')
    actions = {p.get('action') for p in points.values()}
    if actions != set(ACTIONS):
        problems.append(f'actions:{sorted(actions ^ set(ACTIONS))}')
    # leakage against harbor and mistport corpora
    other = []
    for path in (ROOT / 'artifacts/goal/narration-teacher/synth-points.jsonl',
                 ROOT / 'artifacts/goal/narration-teacher/teacher-checked.jsonl',
                 ROOT / 'artifacts/goal/narration-teacher/me-teacher/batch1.jsonl',
                 ROOT / 'artifacts/goal/narration-teacher/me-teacher/batch2.jsonl',
                 ROOT / 'artifacts/goal/narration-teacher/me-teacher/batch3.jsonl',
                 ROOT / 'artifacts/goal/cross-world/points.jsonl'):
        for line in open(path, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                other.append(row.get('text') or row.get('factsText') or '')
    max_ratio, max_span = 0.0, 0
    for pid, text in refs.items():
        for corpus in other:
            max_ratio = max(max_ratio, difflib.SequenceMatcher(None, text, corpus).ratio())
            max_span = max(max_span, longest_shared(text, corpus))
    if max_span >= 20:
        problems.append(f'leak_span:{max_span}')
    print(json.dumps({'points': len(points), 'problems': problems,
                      'maxRatio': round(max_ratio, 3), 'maxSpan': max_span}, ensure_ascii=False))


if __name__ == '__main__':
    main()
