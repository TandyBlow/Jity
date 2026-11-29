# -*- coding: utf-8 -*-
"""Collect runtime-point variants and verdicts from workflow journals.

Usage: python collect_points.py <journal.jsonl> [...]
Reads points.jsonl for the fact sets; writes accepted/rejected JSONL with
`src` = runtime facts so the pair builder can consume them directly.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def main(paths):
    points = {}
    for line in open(DATA / 'points.jsonl', encoding='utf8'):
        row = json.loads(line)
        points[row['id']] = row
    generated, verdicts, layers = {}, {}, {}
    for path in paths:
        for line in open(path, encoding='utf8'):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get('type') != 'result':
                continue
            result = event.get('result') or {}
            if 'variants' in result:
                generated[result['id']] = result['variants']
            if 'verdicts' in result:
                verdicts[result['id']] = result['verdicts']
            if 'layers' in result:
                layers[result['id']] = result['layers']
            elif 'known' in result and 'new' in result:
                layers[result['id']] = {'known': result.get('known') or [],
                                        'new': result.get('new') or [],
                                        'literary': result.get('literary') or []}
    accepted, rejected = [], []
    focus_rows = []
    for point_id, variants in generated.items():
        point = points.get(point_id)
        if not point:
            continue
        point_layers = layers.get(point_id)
        keep = False
        for variant in variants:
            verdict = next((v for v in verdicts.get(point_id, []) if v['style'] == variant['style']), None)
            record = {'id': f"{point_id}-{variant['style']}", 'turn': point_id,
                      'action': point['action'], 'facts': point['facts'],
                      'literary': (point_layers or {}).get('literary') or [],
                      'prose': variant['text'], 'style': variant['style'],
                      'source': 'runtime', 'verification': verdict}
            if verdict and verdict['verdict'] == 'accept':
                accepted.append(record)
                keep = True
            else:
                rejected.append(record)
        if keep and point_layers:
            focus_rows.append({'id': point_id, 'point': point_id,
                               'session': (point.get('turn') or '').split('-')[0],
                               'action': point['action'],
                               'src': point['facts'],
                               'tgt': '；'.join(point_layers['new']),
                               'literary': point_layers['literary'], 'source': 'runtime'})
    for name, rows in (('accepted-runtime.jsonl', accepted), ('rejected-runtime.jsonl', rejected)):
        (DATA / name).write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n',
                                 encoding='utf8')
    (DATA / 'focus-rows-runtime.jsonl').write_text(
        ('\n'.join(json.dumps(r, ensure_ascii=False) for r in focus_rows) + '\n') if focus_rows else '',
        encoding='utf8')
    print(json.dumps({'generated': len(generated), 'variants': len(accepted) + len(rejected),
                      'accepted': len(accepted), 'rejected': len(rejected)}, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('usage: python collect_points.py <journal.jsonl> [...]')
    main(sys.argv[1:])
