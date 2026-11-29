# -*- coding: utf-8 -*-
"""Build six-dimension eval input from an HPC run: model prediction vs one agent prose."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def main(json_path, family):
    data = json.load(open(json_path, encoding='utf8'))
    points = {}
    for line in open(DATA / 'points.jsonl', encoding='utf8'):
        row = json.loads(line)
        points[row['id']] = row
    agent = {}
    for line in open(DATA / 'accepted-runtime.jsonl', encoding='utf8'):
        if not line.strip():
            continue
        row = json.loads(line)
        agent.setdefault(row['turn'], row['prose'])
    out = []
    run = next((r for r in data.get('runs', []) if r['family'] == family), None)
    for index, paragraph in enumerate((run or {}).get('paragraphs') or []):
        point = points.get(paragraph['point'])
        prose = agent.get(paragraph['point'])
        if not point or not prose:
            continue
        candidates = [{'label': 'A', 'text': paragraph['pred']}, {'label': 'B', 'text': prose}]
        mapping = {'A': 'model', 'B': 'agent'}
        if index % 2:
            candidates = [{'label': 'B', 'text': candidates[0]['text']},
                          {'label': 'A', 'text': candidates[1]['text']}]
            mapping = {'A': 'agent', 'B': 'model'}
        out.append({'id': paragraph['point'], 'action': point['action'],
                    'facts': point['facts'], 'candidates': candidates, 'mapping': mapping})
    path = DATA / f'eval-candidates-{family}.jsonl'
    path.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in out) + '\n', encoding='utf8')
    print(json.dumps({'family': family, 'points': len(out)}, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit('usage: python build_eval_from_hpc.py <hpc.json> <family>')
    main(sys.argv[1], sys.argv[2])
