# -*- coding: utf-8 -*-
"""T25: sanity-update contract rows. Valid rows come from the 33 real recalc
events; invalid rows are program mutations that break exactly one contract rule.
The validator in check.py re-derives every label."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVENTS = ROOT / 'artifacts/goal/sanity-recalc/events.jsonl'


def main():
    events = [json.loads(line) for line in open(EVENTS, encoding='utf8') if line.strip()]
    rows = []
    for ev in events:
        owners = [ev['characterId']]
        base = {'sourceEvent': ev['id'], 'owners': owners,
                'personality': {ev['characterId']: ev['personality']}}
        value = ev['sanitySet']
        rows.append({**base, 'id': ev['id'] + '-valid', 'label': 'valid', 'violation': None,
                     'sanities': [{'characterId': ev['characterId'], 'value': value}]})
        rows.append({**base, 'id': ev['id'] + '-no_personality', 'label': 'invalid',
                     'violation': 'no_personality',
                     'personality': {}, 'sanities': [{'characterId': ev['characterId'], 'value': value}]})
        rows.append({**base, 'id': ev['id'] + '-missing_owner', 'label': 'invalid',
                     'violation': 'missing_owner', 'sanities': []})
        rows.append({**base, 'id': ev['id'] + '-out_low', 'label': 'invalid',
                     'violation': 'out_of_range',
                     'sanities': [{'characterId': ev['characterId'], 'value': -1}]})
        rows.append({**base, 'id': ev['id'] + '-out_high', 'label': 'invalid',
                     'violation': 'out_of_range',
                     'sanities': [{'characterId': ev['characterId'], 'value': 101}]})
        rows.append({**base, 'id': ev['id'] + '-non_integer', 'label': 'invalid',
                     'violation': 'non_integer',
                     'sanities': [{'characterId': ev['characterId'], 'value': str(value)}]})
        rows.append({**base, 'id': ev['id'] + '-duplicate', 'label': 'invalid',
                     'violation': 'duplicate_owner',
                     'sanities': [{'characterId': ev['characterId'], 'value': value},
                                  {'characterId': ev['characterId'], 'value': value}]})
        other = 'nono' if ev['characterId'] != 'nono' else 'lu'
        rows.append({**base, 'id': ev['id'] + '-extra_owner', 'label': 'invalid',
                     'violation': 'extra_owner',
                     'sanities': [{'characterId': ev['characterId'], 'value': value},
                                  {'characterId': other, 'value': 50}]})
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    summary = {'rows': len(rows), 'valid': sum(1 for r in rows if r['label'] == 'valid'),
               'invalid': sum(1 for r in rows if r['label'] == 'invalid'),
               'violations': {v: sum(1 for r in rows if r['violation'] == v)
                              for v in ('no_personality', 'missing_owner', 'out_of_range',
                                        'non_integer', 'duplicate_owner', 'extra_owner')}}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
