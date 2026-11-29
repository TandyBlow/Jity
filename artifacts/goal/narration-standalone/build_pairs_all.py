# -*- coding: utf-8 -*-
"""Merge annotation pairs (118) with runtime-point pairs into one training file."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def main():
    rows = []
    for line in open(DATA / 'scale-pairs.jsonl', encoding='utf8'):
        row = json.loads(line)
        row['corpus'] = 'annotation'
        rows.append(row)
    teacher_path = DATA.parent / 'narration-teacher' / 'scale-pairs-harbor.jsonl'
    if teacher_path.exists():
        for line in open(teacher_path, encoding='utf8'):
            if not line.strip():
                continue
            row = json.loads(line)
            row['corpus'] = 'teacher'
            rows.append(row)
    runtime_path = DATA / 'accepted-runtime.jsonl'
    if runtime_path.exists():
        points = {}
        for line in open(DATA / 'points.jsonl', encoding='utf8'):
            point = json.loads(line)
            points[point['id']] = point
        for line in open(runtime_path, encoding='utf8'):
            record = json.loads(line)
            point = points.get(record['turn'])
            if not point:
                continue
            session = (point.get('turn') or '').split('-')[0]
            rows.append({'point': record['turn'], 'session': session,
                         'src': point['facts'], 'tgt': record['prose'],
                         'source': 'runtime', 'style': record['style'],
                         'corpus': 'runtime'})
    out = DATA / 'scale-pairs-all.jsonl'
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf8')
    print(json.dumps({'rows': len(rows),
                      'annotation': sum(1 for r in rows if r['corpus'] == 'annotation'),
                      'runtime': sum(1 for r in rows if r['corpus'] == 'runtime'),
                      'points': len({r['point'] for r in rows})}, ensure_ascii=False))


if __name__ == '__main__':
    main()
