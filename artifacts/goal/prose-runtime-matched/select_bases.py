# -*- coding: utf-8 -*-
"""Select real runtime accepted prose as defect-pair bases.

One accepted row per turn, turns kept by a hash threshold so the choice is
deterministic; output goes to the local work area.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'artifacts' / 'goal' / 'narration-data' / 'accepted-runtime.jsonl'
OUT = ROOT / '.local' / 'prose-runtime-matched' / 'input.jsonl'


def main():
    rows = [json.loads(l) for l in open(SRC, encoding='utf8') if l.strip()]
    by_turn = {}
    for r in sorted(rows, key=lambda x: x['id']):
        by_turn.setdefault(r['turn'], {})[r.get('style')] = r
    out = []
    for turn, styles in sorted(by_turn.items()):
        digest = int(hashlib.sha256(turn.encode()).hexdigest(), 16) / 16 ** 64
        if digest >= 0.75:
            continue
        keys = sorted(styles)
        r = styles[keys[int(digest * 1000) % len(keys)]]
        out.append({'pairId': 'prm-' + turn, 'turn': turn, 'action': r['action'],
                    'facts': r['facts'], 'style': r.get('style'), 'prose': r['prose']})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out), encoding='utf8')
    print(len(out), Counter(x['style'] for x in out))


if __name__ == '__main__':
    main()
