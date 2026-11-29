# -*- coding: utf-8 -*-
"""Build training pairs from gold turns plus verified workflow variants."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def main():
    annotation = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    sources = {}
    for line in open(HERE / 'focus-pairs.jsonl', encoding='utf8'):
        row = json.loads(line)
        sources[row['point']] = row['src']
    session_of = {}
    rows = []
    for session in annotation['sessions']:
        for turn in session['turns']:
            session_of[turn['id']] = session['session']
            rows.append({'point': turn['id'], 'session': session['session'],
                         'src': sources[turn['id']], 'tgt': turn['prose'], 'source': 'gold'})
    accepted = [json.loads(line) for line in open(DATA / 'accepted.jsonl', encoding='utf8') if line.strip()]
    for record in accepted:
        turn_id = record['turn']
        if turn_id not in sources:
            continue
        rows.append({'point': turn_id, 'session': session_of.get(turn_id, '?'),
                     'src': sources[turn_id], 'tgt': record['prose'], 'source': 'variant'})
    out = DATA / 'scale-pairs.jsonl'
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf8')
    print(json.dumps({'rows': len(rows), 'gold': sum(1 for r in rows if r['source'] == 'gold'),
                      'variant': sum(1 for r in rows if r['source'] == 'variant'),
                      'turns': len({r['point'] for r in rows})}, ensure_ascii=False))


if __name__ == '__main__':
    main()
