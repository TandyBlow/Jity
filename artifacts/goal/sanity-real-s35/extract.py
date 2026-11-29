# -*- coding: utf-8 -*-
"""T34: extract the first real sanity changes from the S35 page evidence
(programSanity rule: failure -2, danger partial -1, care +1). Reads the
semantic branch's smoke file through git show; no checkout."""
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COMMIT = '3ad3dcc1'
PATH = 'results/product/evidence/smoke-sanity3-extra6-20261129.json'


def main():
    raw = subprocess.check_output(['git', 'show', f'{COMMIT}:{PATH}'], cwd=str(ROOT))
    data = json.loads(raw.decode('utf8'))
    turns = data.get('turns') or []
    transitions, sequences = [], defaultdict(list)
    prev = None
    for idx, turn in enumerate(turns, 1):
        state = (((turn.get('snapshotAfterTurn') or {}).get('transport') or {}).get('state') or {})
        chars = state.get('characters') or {}
        cur = {cid: c.get('sanity') for cid, c in chars.items() if isinstance(c, dict)}
        if prev is not None:
            for cid, value in cur.items():
                before = prev.get(cid)
                if before is not None and value is not None and value != before:
                    transitions.append({'turn': idx, 'turnId': turn.get('id'), 'characterId': cid,
                                        'before': before, 'after': value, 'delta': value - before,
                                        'mechanism': 'programSanity (S35)', 'source': 'smoke-sanity3'})
        for cid, value in cur.items():
            sequences[cid].append(value)
        prev = cur
    (HERE / 'transitions.jsonl').write_text(
        ''.join(json.dumps(t, ensure_ascii=False) + '\n' for t in transitions), encoding='utf8')
    summary = {
        'turns': len(turns), 'characters': len(sequences),
        'transitions': len(transitions),
        'deltaCounts': dict(Counter(t['delta'] for t in transitions)),
        'perCharacter': dict(Counter(t['characterId'] for t in transitions)),
        'sequences': {cid: vals for cid, vals in sequences.items()},
        'mechanism': 'S35 programSanity: failure -2, danger partial -1, care +1, else 0',
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'sequences'}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
