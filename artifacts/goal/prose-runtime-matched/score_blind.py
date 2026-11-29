# -*- coding: utf-8 -*-
"""Score the blind verifier against the recorded truth."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[2] / '.local' / 'prose-runtime-matched'


def main():
    truth = json.loads((LOCAL / 'blind-truth.json').read_text(encoding='utf8'))
    out = [json.loads(l) for l in open(LOCAL / 'blind-out.jsonl', encoding='utf8') if l.strip()]
    side_ok = type_ok = 0
    misses = []
    for r in out:
        t = truth.get(r['pairId'])
        if not t:
            continue
        if r.get('defective') == t['side']:
            side_ok += 1
            type_ok += r.get('type') == t['type']
        else:
            misses.append(r['pairId'])
    print(json.dumps({'rows': len(out), 'sideCorrect': side_ok,
                      'typeCorrectWhenSideRight': type_ok,
                      'sideAcc': round(side_ok / max(len(out), 1), 3),
                      'misses': misses}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
