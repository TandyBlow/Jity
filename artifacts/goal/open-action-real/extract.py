# -*- coding: utf-8 -*-
"""Extract real protagonist inputs for independent action parsing.

Dedupes by exact text, excludes test scenarios, samples 50 by text hash, and
writes the program's own structured parse separately as a baseline.
"""
import glob
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / '.local' / 'open-action-real'
TEST = re.compile(r'sc0[1-8]|independent-scenarios|decide-scenarios')


def digest(text):
    return int(hashlib.sha256(text.encode()).hexdigest(), 16) / 16 ** 64


def main():
    inputs = {}
    for path in sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json'))):
        name = Path(path).name
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        for turn in data.get('turns') or []:
            text = (turn.get('input') or '').strip()
            if not text or TEST.search(name + ' ' + str(turn.get('id'))):
                continue
            if text in inputs:
                continue
            transport = (turn.get('snapshotAfterTurn') or {}).get('transport') or {}
            protagonist = (transport.get('state') or {}).get('protagonistId')
            program = []
            for action in turn.get('actions') or []:
                value = action.get('value') or {}
                if not isinstance(value, dict):
                    continue
                structured = value.get('structured') or {}
                if not isinstance(structured, dict):
                    continue
                if structured and structured.get('actorId') == protagonist:
                    program.append({
                        'category': structured.get('category'),
                        'destination': structured.get('destination'),
                        'targetIds': structured.get('targetIds') or [],
                        'itemIds': structured.get('itemIds') or [],
                        'subActions': [s.get('text') for s in structured.get('subActions') or []],
                    })
            inputs[text] = {'text': text, 'sourceTurn': turn.get('id'), 'sourceFile': name,
                            'program': program}
    selected = sorted(inputs.values(), key=lambda r: digest(r['text']))[:50]
    rows, program = [], []
    for i, r in enumerate(selected, 1):
        rid = 'oar-%03d' % i
        rows.append({'id': rid, 'text': r['text'], 'sourceTurn': r['sourceTurn'],
                     'sourceFile': r['sourceFile']})
        program.append({'id': rid, 'program': r['program']})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'input.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows),
                                     encoding='utf8')
    (OUT / 'program.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in program),
                                       encoding='utf8')
    print(len(rows), len({r['sourceFile'] for r in rows}))


if __name__ == '__main__':
    main()
