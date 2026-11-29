# -*- coding: utf-8 -*-
"""N80: zero-parameter program baseline for the eight evaluation turns.

Fact list + punctuation/boundary rules + metadata removal; no model.
"""
import json
import re
from pathlib import Path

from boundary_fix import fix

HERE = Path(__file__).resolve().parent
IDS = ['s01-act-move', 's05-act-inventory', 's09-confront', 's11-task-ask',
       'sc02-conflict-yard-cover', 'sc07-move-foyer', 'w2-p02-ask', 'w2-p07-tide']


def main():
    data = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    turns = {t['id']: t for s in data['sessions'] for t in s['turns']}
    pairs = {json.loads(line)['point']: json.loads(line)
             for line in open(HERE / 'focus-pairs.jsonl', encoding='utf8') if line.strip()}
    fixed = {r['id']: r['after'] for r in json.load(open(HERE / 'boundary-fix.json', encoding='utf8'))['rows']}
    rows = []
    for pid in IDS:
        text = re.sub(r'（[^）]*）', '', pairs[pid]['src'])
        rows.append({'id': pid, 'program': fix(text), 'model': fixed.get(pid, ''),
                     'reference': turns[pid]['prose']})
    out = {'note': 'program = facts + boundary rules + metadata removal; model = current pipeline output',
           'turns': rows}
    (HERE / 'program-vs-model.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    for row in rows:
        print(row['id'], '|', row['program'])


if __name__ == '__main__':
    main()
