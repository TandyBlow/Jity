# -*- coding: utf-8 -*-
"""Build leave-one-session-out SFT files for the NPC proposal generator."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SESSIONS = ('nb2', 'nb3', 'uk')


def session_of(row):
    turn = (row.get('input') or {}).get('sourceTurn') or ''
    if turn.startswith('nb2'):
        return 'nb2'
    if turn.startswith('nb3'):
        return 'nb3'
    return 'uk'


def projection(inp):
    return {
        'actorId': inp['actorId'],
        'actorName': inp['actorName'],
        'personality': inp['personality'],
        'sanity': inp['sanity'],
        'tasks': [{'id': t['id'], 'goal': t['goal'], 'status': t['status']} for t in inp['tasks']],
        'visible': [{'id': v['id'], 'name': v['name']} for v in inp.get('visible') or []],
        'items': [{'id': i['id'], 'name': i['name']} for i in inp.get('items') or []],
        'held': [{'id': h['id'], 'name': h['name']} for h in inp.get('held') or []],
        'recentEvents': inp.get('recentEvents') or [],
        'history': inp.get('history') or [],
    }


def target(row):
    out = []
    for p in row['proposals']:
        item = {'text': p['text'], 'verb': p['verb'], 'category': p['category']}
        for key in ('objectId', 'targetId', 'locationId', 'planStage'):
            if p.get(key):
                item[key] = p[key]
        out.append(item)
    return json.dumps(out, ensure_ascii=False)


def main():
    rows = [json.loads(line) for line in
            (HERE / 'runtime-proposals.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    session = {row['id']: session_of(row) for row in rows}
    assert set(session.values()) == set(SESSIONS)
    for held in SESSIONS:
        out = []
        for row in rows:
            out.append({
                'id': row['id'],
                'prompt': json.dumps(projection(row['input']), ensure_ascii=False),
                'target': target(row),
                'split': 'eval' if session[row['id']] == held else 'train',
            })
        train = sum(1 for r in out if r['split'] == 'train')
        path = HERE / f'gen-fold-{held}.jsonl'
        path.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n', encoding='utf-8')
        print('WROTE', path.name, 'train', train, 'eval', len(out) - train)


if __name__ == '__main__':
    main()
