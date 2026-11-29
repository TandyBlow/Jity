# -*- coding: utf-8 -*-
"""Build a blind comparison of two architecture arms from one HPC arch run."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def facts_table():
    table = {}
    annotation = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    for session in annotation['sessions']:
        for turn in session['turns']:
            table[turn['id']] = {'facts': '；'.join(turn['known'] + turn['new'] + turn['literary']),
                                 'agent': turn['prose']}
    for line in open(DATA / 'points.jsonl', encoding='utf8'):
        row = json.loads(line)
        table.setdefault(row['id'], {})['facts'] = row['facts']
    for line in open(DATA / 'accepted-runtime.jsonl', encoding='utf8'):
        if not line.strip():
            continue
        row = json.loads(line)
        table.setdefault(row['turn'], {}).setdefault('agent', row['prose'])
    return table


def main(json_path, arm_a, arm_b):
    data = json.load(open(json_path, encoding='utf8'))
    run = next(iter(data['runs'].values()))
    table = facts_table()
    preds_a = {p['point']: p['pred'] for p in run[arm_a]['preds']}
    preds_b = {p['point']: p['pred'] for p in run[arm_b]['preds']}
    out = []
    for index, point in enumerate(sorted(preds_a)):
        if point not in preds_b or point not in table or 'facts' not in table[point]:
            continue
        candidates = [{'label': 'A', 'text': preds_a[point]}, {'label': 'B', 'text': preds_b[point]}]
        mapping = {'A': arm_a, 'B': arm_b}
        if index % 2:
            candidates = [{'label': 'B', 'text': preds_a[point]},
                          {'label': 'A', 'text': preds_b[point]}]
            mapping = {'A': arm_b, 'B': arm_a}
        out.append({'id': point, 'facts': table[point]['facts'],
                    'candidates': candidates, 'mapping': mapping})
    path = DATA / f'eval-candidates-{arm_a}-vs-{arm_b}.jsonl'
    path.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in out) + '\n', encoding='utf8')
    print(json.dumps({'points': len(out), 'arms': [arm_a, arm_b]}, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit('usage: python build_eval_arch.py <arch.json> <armA> <armB>')
    main(sys.argv[1], sys.argv[2], sys.argv[3])
