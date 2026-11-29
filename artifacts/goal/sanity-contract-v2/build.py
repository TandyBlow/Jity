# -*- coding: utf-8 -*-
"""T30: sanity contract rows under the S35 rule (sanity may change independently
of personality). Structural rules only: the value set equals the requested
owners, integers 0-100, no duplicates."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVENTS = ROOT / 'artifacts/goal/sanity-recalc/events.jsonl'


def main():
    events = [json.loads(line) for line in open(EVENTS, encoding='utf8') if line.strip()]
    rows = []
    for ev in events:
        cid, value = ev['characterId'], ev['sanitySet']
        base = {'sourceEvent': ev['id'], 'owners': [cid]}
        rid = ev['id']
        rows.append({**base, 'id': rid + '-valid', 'kind': 'valid',
                     'sanities': [{'characterId': cid, 'value': value}]})
        rows.append({**base, 'id': rid + '-independent', 'kind': 'valid',
                     'sanities': [{'characterId': cid, 'value': 50}]})
        other = 'nono' if cid != 'nono' else 'lu'
        rows.append({**base, 'id': rid + '-extra_owner', 'kind': 'extra_owner',
                     'sanities': [{'characterId': cid, 'value': value},
                                  {'characterId': other, 'value': 50}]})
        rows.append({**base, 'id': rid + '-missing_owner', 'kind': 'missing_owner', 'sanities': []})
        rows.append({**base, 'id': rid + '-out_low', 'kind': 'out_of_range',
                     'sanities': [{'characterId': cid, 'value': -1}]})
        rows.append({**base, 'id': rid + '-out_high', 'kind': 'out_of_range',
                     'sanities': [{'characterId': cid, 'value': 101}]})
        rows.append({**base, 'id': rid + '-non_integer', 'kind': 'non_integer',
                     'sanities': [{'characterId': cid, 'value': str(value)}]})
        rows.append({**base, 'id': rid + '-duplicate', 'kind': 'duplicate_owner',
                     'sanities': [{'characterId': cid, 'value': value},
                                  {'characterId': cid, 'value': value}]})
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    summary = {'rows': len(rows),
               'valid': sum(1 for r in rows if r['kind'] == 'valid'),
               'invalid': sum(1 for r in rows if r['kind'] != 'valid'),
               'kinds': {k: sum(1 for r in rows if r['kind'] == k)
                         for k in ('valid', 'extra_owner', 'missing_owner', 'out_of_range',
                                   'non_integer', 'duplicate_owner')}}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
