# -*- coding: utf-8 -*-
"""Build six-dimension blind evaluation input: model text vs agent prose per point."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def main():
    points = {}
    for line in open(DATA / 'points.jsonl', encoding='utf8'):
        row = json.loads(line)
        points[row['id']] = row
    accepted = {}
    for line in open(DATA / 'accepted-runtime.jsonl', encoding='utf8'):
        if not line.strip():
            continue
        row = json.loads(line)
        accepted.setdefault(row['turn'], []).append(row)
    out = []
    for index, (pid, point) in enumerate(points.items()):
        if pid not in accepted or not point.get('text'):
            continue
        candidates = [{'label': 'A', 'text': point['text']},
                      {'label': 'B', 'text': accepted[pid][0]['prose']}]
        mapping = {'A': 'model', 'B': 'agent'}
        if index % 2:
            candidates = [{'label': 'B', 'text': candidates[0]['text']},
                          {'label': 'A', 'text': candidates[1]['text']}]
            mapping = {'A': 'agent', 'B': 'model'}
        out.append({'id': pid, 'action': point['action'], 'facts': point['facts'],
                    'candidates': candidates, 'mapping': mapping})
    (DATA / 'eval-candidates.jsonl').write_text(
        '\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n', encoding='utf8')
    print(json.dumps({'points': len(out)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
