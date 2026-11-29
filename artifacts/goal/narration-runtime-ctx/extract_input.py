# -*- coding: utf-8 -*-
"""Build cross-turn narration inputs from real runtime points.

For every point after the first in a session, attach the previous point's
committed prose (last two sentences) as context. Output goes to the local
work area; the authored rows are the tracked artifact.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'artifacts' / 'goal' / 'narration-data' / 'points.jsonl'
OUT = ROOT / '.local' / 'narration-runtime-ctx' / 'input.jsonl'
SPLIT = re.compile(r'(?<=[。！？])')


def last_two(text):
    sents = [s.strip() for s in SPLIT.split(text) if s.strip()]
    return ''.join(sents[-2:])


def main():
    rows = [json.loads(l) for l in open(SRC, encoding='utf8') if l.strip()]
    sessions = {}
    for r in rows:
        sessions.setdefault(r['id'].split('-')[0], []).append(r)
    out = []
    for session, pts in sessions.items():
        if session == 'cap':
            continue
        pts.sort(key=lambda r: r['id'])
        for i, p in enumerate(pts):
            if i == 0 or i > 7:
                continue
            out.append({
                'id': 'nr-' + p['turn'],
                'session': session,
                'turn': p['turn'],
                'prev': last_two(pts[i - 1]['text']),
                'action': p['action'],
                'facts': p['facts'],
            })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out), encoding='utf8')
    print(len(out), sorted({r['session'] for r in out}))


if __name__ == '__main__':
    main()
