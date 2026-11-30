# -*- coding: utf-8 -*-
"""T107: build the interleaved blind set (T105 10e vs real-prose 10e) for the
19 held-out runtime prompts."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / '.local/model-eval'


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]


def main():
    test = {r['id']: r for r in load(HERE / 'test-real.jsonl')}
    a = {r['id']: r['pred'] for r in load(ROOT / 'artifacts/goal/t5-runtime/ft-preds-10e.jsonl')}
    b = {r['id']: r['pred'] for r in load(HERE / 'ft-preds-10e.jsonl')}
    items, mapping, n = [], [], 0
    for k in sorted(a):
        for arm, d in (('t105', a), ('real', b)):
            n += 1
            jid = f'jRP-{n:03d}'
            mapping.append({'jid': jid, 'arm': arm, 'row': k})
            items.append({'id': jid, 'src': test[k]['prompt'], 'output': d[k]})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'judge-RP.jsonl').write_text(
        ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in items), encoding='utf8')
    (OUT / 'map-RP.json').write_text(json.dumps(mapping, ensure_ascii=False, indent=1), encoding='utf8')
    print(len(items), 'items', len(a), 't105', len(b), 'real')


if __name__ == '__main__':
    main()
