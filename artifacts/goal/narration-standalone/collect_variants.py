# -*- coding: utf-8 -*-
"""Collect workflow-generated variants and their verdicts into JSONL.

Usage: python collect_variants.py <journal.jsonl>
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'narration-data'
DEFAULT_JOURNAL = (r'C:\Users\26494\.claude\projects\D--others-Jity'
                   r'\f84e81ae-daf2-469c-a40e-ec6aa6653adf\subagents\workflows'
                   r'\wf_96210ac4-290\journal.jsonl')


def main():
    paths = [Path(p) for p in sys.argv[1:]] or [Path(DEFAULT_JOURNAL)]
    data = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    turns = {t['id']: t for s in data['sessions'] for t in s['turns']}
    generated, verdicts = {}, {}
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
    accepted, rejected = [], []
    for turn_id, variants in generated.items():
        turn = turns.get(turn_id)
        if not turn:
            continue
        for variant in variants:
            verdict = next((v for v in verdicts.get(turn_id, []) if v['style'] == variant['style']), None)
            record = {'id': f"{turn_id}-{variant['style']}", 'turn': turn_id,
                      'action': turn['action'], 'known': turn['known'], 'new': turn['new'],
                      'literary_allowed': turn['literary'], 'prose': variant['text'],
                      'style': variant['style'], 'source': 'agent',
                      'verification': verdict}
            if verdict and verdict['verdict'] == 'accept':
                accepted.append(record)
            else:
                rejected.append(record)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (('accepted.jsonl', accepted), ('rejected.jsonl', rejected)):
        (OUT / name).write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n',
                                encoding='utf8')
    print(json.dumps({'generated': len(generated), 'variants': len(accepted) + len(rejected),
                      'accepted': len(accepted), 'rejected': len(rejected)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
