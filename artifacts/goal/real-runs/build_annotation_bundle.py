# -*- coding: utf-8 -*-
"""Build compact per-turn annotation bundles from normalized real-run rows."""
import argparse
import json
from pathlib import Path


def settled_block(prompt):
    if not prompt:
        return None
    marker = '这一回合的结算结果：'
    start = prompt.find(marker)
    if start >= 0:
        end = prompt.find('时间到了', start)
        return prompt[start + len(marker):end if end > start else None].strip()
    if '事实：' in prompt:
        body = prompt.split('事实：', 1)[1]
        body = body.split('正文：', 1)[0]
        return body.strip()
    return None


def container(position):
    if isinstance(position, dict):
        return position.get('containerId')
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--blind', action='store_true')
    ap.add_argument('--world', default='frontend/public/worlds/dragon-raja-free-day.world.json')
    args = ap.parse_args()
    world = json.loads(Path(args.world).read_text(encoding='utf8'))
    names = {cid: c.get('name') for cid, c in (world.get('initial') or {}).get('characters', {}).items()}
    locations = {lid: loc.get('name') for lid, loc in (world.get('initial') or {}).get('locations', {}).items()}
    initial_personality = {cid: c.get('initialPersonality')
                           for cid, c in (world.get('initial') or {}).get('characters', {}).items()}

    def place(position):
        if not isinstance(position, dict):
            return position
        return {'containerId': position.get('containerId'),
                'containerName': locations.get(position.get('containerId')),
                'slotId': position.get('slotId')}
    rows = [json.loads(line) for line in open(args.rows, encoding='utf8') if line.strip()]
    out = []
    for row in rows:
        before = row.get('before') or {}
        chars = before.get('characters') or {}
        protagonist_id = before.get('protagonistId')
        protagonist = chars.get(protagonist_id) or {}
        here = container(protagonist.get('position'))
        nearby = {cid: {'name': names.get(cid), 'position': place(c.get('position')), 'sanity': c.get('sanity'),
                        'tasks': c.get('tasks'), 'personalityChanges': c.get('personalityChanges'),
                        'initialPersonality': initial_personality.get(cid)}
                  for cid, c in chars.items()
                  if cid != protagonist_id and here is not None and container(c.get('position')) == here}
        out.append({
            'session': row.get('session'), 'turn': row.get('turn'), 'id': row.get('id'),
            'input': row.get('input'),
            'protagonist': {'id': protagonist_id,
                            'name': names.get(protagonist_id),
                            'position': place(protagonist.get('position')),
                            'sanity': protagonist.get('sanity'),
                            'personalityChanges': protagonist.get('personalityChanges'),
                            'initialPersonality': protagonist.get('initialPersonality') or initial_personality.get(protagonist_id),
                            'tasks': protagonist.get('tasks')},
            'nearby': nearby,
            'nearbyUI': (row.get('beforeUI') or {}).get('nearby'),
            'settled': settled_block((row.get('narration') or {}).get('prompt')),
            'narrationPrompt': (row.get('narration') or {}).get('prompt'),
            'prose': (row.get('narration') or {}).get('text'),
            'delta': row.get('delta'),
            'problems': row.get('problems'),
            'npcDecisions': (row.get('npc') or {}).get('decisions'),
        })
        if args.blind:
            for key in ('settled', 'prose', 'delta', 'problems', 'npcDecisions', 'narrationPrompt'):
                out[-1].pop(key, None)
    Path(args.out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out),
                              encoding='utf8')
    print(len(out), 'bundles ->', args.out)


if __name__ == '__main__':
    main()
