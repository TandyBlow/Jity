# -*- coding: utf-8 -*-
"""Extract per-turn settlement text from recorded narration prompts.

The evidence stores the narration prompt under product.pointPrompts; the brief
format is deterministic, so the settlement sentence sits between
'这一回合的结算结果：' and the next '。时间到了' / '。路明非现在在'. The probe
(gap-probe.test.ts) feeds this text back as resultsText so the projection emits
the same result facts the runtime would.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = ROOT / '.local/real-runs/raw'
OUT = ROOT / '.local/e2-gap'
SESSIONS = ['session-abnormal-20261130.json', 'session-ops-20261130.json', 'session-plan-20261130.json',
            'session-push-20261130.json', 'session-talk-20261130.json', 'smoke-20261130-1.json']


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    settled = {}
    for name in SESSIONS:
        evidence = json.loads((SRC / name).read_text(encoding='utf-8'))
        for turn in evidence.get('turns') or []:
            prompts = (turn.get('product') or {}).get('pointPrompts') or []
            prompt = '\n'.join(p.get('prompt') or '' for p in prompts)
            marker = '这一回合的结算结果：'
            index = prompt.find(marker)
            if index < 0:
                continue
            rest = prompt[index + len(marker):]
            ends = [j for j in (rest.find('。时间到了'), rest.find('。路明非现在在')) if j >= 0]
            end = min(ends) if ends else rest.find('。')
            if end >= 0:
                settled[turn['id']] = rest[:end]
    (OUT / 'settled.json').write_text(json.dumps(settled, ensure_ascii=False, indent=1), encoding='utf-8')
    print('WROTE', OUT / 'settled.json', len(settled), 'turns')


if __name__ == '__main__':
    main()
