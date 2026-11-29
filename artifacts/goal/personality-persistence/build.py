# -*- coding: utf-8 -*-
"""T39: personality persistence/replacement/recovery sequences. Each row is a
program-constructed sequence of add/replace/remove operations; the final active
set is re-derived by check.py."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHARACTERS = ['lu', 'caesar', 'chu', 'nono', 'lin', 'zhou']
TRAITS = {
    'steady': '遇事先确认退路', 'rash': '先动手再解释',
    'guarded': '不轻易交出情报', 'loyal': '不丢下同伴',
    'shaken': '听见枪声会僵住', 'calm': '按步骤处理伤口',
}


def main():
    rows, n = [], 0
    for cid in CHARACTERS:
        for scenario in ('persist', 'replace', 'remove', 'recovery'):
            n += 1
            steps = []
            if scenario == 'persist':
                steps = [{'op': 'add', 'id': 'p1', 'text': TRAITS['steady']}]
                final = [{'id': 'p1', 'text': TRAITS['steady'], 'active': True}]
            elif scenario == 'replace':
                steps = [{'op': 'add', 'id': 'p1', 'text': TRAITS['steady']},
                         {'op': 'add', 'id': 'p2', 'text': TRAITS['rash'], 'supersedes': ['p1']}]
                final = [{'id': 'p1', 'text': TRAITS['steady'], 'active': False},
                         {'id': 'p2', 'text': TRAITS['rash'], 'active': True}]
            elif scenario == 'remove':
                steps = [{'op': 'add', 'id': 'p1', 'text': TRAITS['guarded']},
                         {'op': 'remove', 'id': 'p1'}]
                final = [{'id': 'p1', 'text': TRAITS['guarded'], 'active': False}]
            else:
                steps = [{'op': 'add', 'id': 'p1', 'text': TRAITS['shaken']},
                         {'op': 'add', 'id': 'p2', 'text': TRAITS['calm']},
                         {'op': 'remove', 'id': 'p1'}]
                final = [{'id': 'p1', 'text': TRAITS['shaken'], 'active': False},
                         {'id': 'p2', 'text': TRAITS['calm'], 'active': True}]
            rows.append({'id': 'persist-%03d-%s' % (n, scenario), 'characterId': cid,
                         'scenario': scenario, 'steps': steps, 'finalActive': final})
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    summary = {'rows': len(rows), 'scenarios': {s: sum(1 for r in rows if r['scenario'] == s)
                                                for s in ('persist', 'replace', 'remove', 'recovery')},
               'characters': len(CHARACTERS)}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
