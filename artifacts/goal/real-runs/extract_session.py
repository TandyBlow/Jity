# -*- coding: utf-8 -*-
"""Normalize a product-acceptance evidence JSON into per-turn real-run records.

Each output row keeps the raw capture fields the data pipeline needs (input,
before/after snapshot, deltas, NPC decisions, settlement calls, narration input,
prose, problems). Values are copied, never judged; annotation happens elsewhere.
"""
import argparse
import json
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def active(records):
    superseded = set()
    for record in records or []:
        if isinstance(record, dict):
            superseded.update(record.get('supersedes') or [])
    return [record for record in (records or [])
            if isinstance(record, dict) and record.get('id') not in superseded]


def state_view(snapshot):
    state = ((snapshot or {}).get('transport') or {}).get('state') or {}
    characters = {}
    for cid, character in (state.get('characters') or {}).items():
        characters[cid] = {
            'position': character.get('position'),
            'sanity': character.get('sanity'),
            'personalityChanges': active(character.get('personalityChanges')),
            'appearanceChanges': active(character.get('appearanceChanges')),
            'tasks': {tid: {'goal': task.get('goal'), 'status': task.get('status'),
                            'parentTaskId': task.get('parentTaskId')}
                      for tid, task in (character.get('tasks') or {}).items()},
        }
    items = {}
    for iid, item in (state.get('items') or {}).items():
        items[iid] = {'position': item.get('position'),
                      'appearanceChanges': active(item.get('appearanceChanges'))}
    locations = {}
    for lid, location in (state.get('locations') or {}).items():
        locations[lid] = {'appearanceChanges': active(location.get('appearanceChanges'))}
    return {'time': state.get('time'), 'protagonistId': state.get('protagonistId'),
            'worldId': state.get('worldId'), 'characters': characters,
            'items': items, 'locations': locations}


def diff(before, after):
    if not before or not after:
        return None
    out = {'characters': {}, 'items': {}, 'locations': {}}
    for cid, after_c in after['characters'].items():
        before_c = before['characters'].get(cid)
        if before_c is None:
            out['characters'][cid] = {'added': True}
            continue
        changes = {}
        if before_c.get('position') != after_c.get('position'):
            changes['position'] = {'before': before_c.get('position'), 'after': after_c.get('position')}
        if before_c.get('sanity') != after_c.get('sanity'):
            changes['sanity'] = {'before': before_c.get('sanity'), 'after': after_c.get('sanity')}
        if before_c.get('personalityChanges') != after_c.get('personalityChanges'):
            changes['personalityChanges'] = {'before': len(before_c.get('personalityChanges') or []),
                                             'after': len(after_c.get('personalityChanges') or [])}
        if before_c.get('appearanceChanges') != after_c.get('appearanceChanges'):
            changes['appearanceChanges'] = {'before': len(before_c.get('appearanceChanges') or []),
                                            'after': len(after_c.get('appearanceChanges') or [])}
        if before_c.get('tasks') != after_c.get('tasks'):
            changes['tasks'] = {'before': before_c.get('tasks'), 'after': after_c.get('tasks')}
        if changes:
            out['characters'][cid] = changes
    for iid, after_i in after['items'].items():
        before_i = before['items'].get(iid)
        if before_i is None:
            out['items'][iid] = {'added': True, 'after': after_i}
            continue
        changes = {}
        if before_i.get('position') != after_i.get('position'):
            changes['position'] = {'before': before_i.get('position'),
                                   'after': after_i.get('position')}
        if before_i.get('appearanceChanges') != after_i.get('appearanceChanges'):
            changes['appearanceChanges'] = {'before': len(before_i.get('appearanceChanges') or []),
                                            'after': len(after_i.get('appearanceChanges') or [])}
        if changes:
            out['items'][iid] = changes
    for lid, after_l in after['locations'].items():
        before_l = before['locations'].get(lid)
        if before_l is None or before_l.get('appearanceChanges') != after_l.get('appearanceChanges'):
            out['locations'][lid] = {'before': before_l, 'after': after_l}
    return out


def decisions(entry):
    rows = []
    for row in (entry.get('actions') or []):
        if not isinstance(row, dict):
            continue
        if row.get('task') != 'action':
            continue
        if row.get('recordKind') not in (None, 'result') and row.get('source') is None:
            continue
        value = row.get('value') if isinstance(row.get('value'), dict) else None
        rows.append({'actorId': row.get('key'), 'source': row.get('source'),
                     'recordKind': row.get('recordKind'),
                     'decision': (value or {}).get('kind'),
                     'text': (value or {}).get('text'),
                     'issues': row.get('issues'), 'fallback': row.get('fallback'),
                     'error': row.get('error'), 'ms': row.get('ms')})
    return rows


def settlement(entry):
    submission = entry.get('submission') or {}
    calls = []
    for call in (submission.get('calls') or []):
        if not isinstance(call, dict):
            continue
        calls.append({'task': call.get('task'), 'key': call.get('key'),
                      'stage': call.get('stage'), 'ms': call.get('ms'),
                      'promptChars': call.get('promptChars'),
                      'prompt': call.get('prompt'),
                      'raw': call.get('raw'),
                      'fallback': call.get('fallback'), 'error': call.get('error'),
                      'stages': call.get('stages'), 'coverage': call.get('coverage')})
    return {'inputText': submission.get('inputText'),
            'resultsCalls': submission.get('resultsCalls'),
            'updatesCalls': submission.get('updatesCalls'),
            'continuationCalls': submission.get('continuationCalls'),
            'continuationDecision': submission.get('continuationDecision'),
            'stops': submission.get('stops'), 'calls': calls}


def narration(entry):
    product = entry.get('product') or {}
    record = product.get('narration') or {}
    points = product.get('pointPrompts')
    return {'prompt': record.get('prompt'),
            'rawAttempts': record.get('rawAttempts'),
            'text': entry.get('text'),
            'note': entry.get('note'),
            'source': entry.get('textSource'),
            'modelId': entry.get('modelId'),
            'narrationModel': product.get('narrationModel'),
            'promptShape': product.get('promptShape'),
            'pointPrompts': points,
            'problems': entry.get('problems'),
            'rejections': entry.get('narrationRejections')}


def initial_view(path):
    world = json.loads(Path(path).read_text(encoding='utf8'))
    ini = world.get('initial') or {}
    characters = {}
    for cid, character in (ini.get('characters') or {}).items():
        characters[cid] = {
            'position': character.get('initialPosition'),
            'sanity': character.get('initialSanity'),
            'initialPersonality': character.get('initialPersonality'),
            'initialAppearance': character.get('initialAppearance'),
            'personalityChanges': [], 'appearanceChanges': [],
            'tasks': {tid: {'goal': task.get('goal'), 'status': task.get('status'),
                            'parentTaskId': task.get('parentTaskId')}
                      for tid, task in (character.get('tasks') or {}).items()},
        }
    items = {iid: {'position': item.get('initialPosition'),
                   'initialAppearance': item.get('initialAppearance'),
                   'appearanceChanges': []}
             for iid, item in (ini.get('items') or {}).items()}
    locations = {lid: {'appearanceChanges': []} for lid in (ini.get('locations') or {})}
    return {'time': ini.get('initialTime'), 'protagonistId': ini.get('protagonistId'),
            'worldId': ini.get('worldId'), 'characters': characters,
            'items': items, 'locations': locations}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--evidence', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--world', default='frontend/public/worlds/dragon-raja-free-day.world.json')
    args = ap.parse_args()
    evidence = load(args.evidence)
    turns = evidence.get('turns') or []
    rows = []
    previous = initial_view(args.world) if Path(args.world).exists() else None
    for turn in turns:
        snap = turn.get('snapshotAfterTurn')
        before = previous
        after = state_view(snap) if snap else None
        rows.append({
            'session': evidence.get('runId'), 'turn': turn.get('turn'),
            'id': turn.get('id'), 'world': (after or {}).get('worldId'),
            'input': turn.get('input'), 'purpose': turn.get('purpose'),
            'before': before, 'after': after,
            'delta': diff(before, after) if (before and after) else None,
            'npc': {'decisions': decisions(turn)},
            'settlement': settlement(turn),
            'narration': narration(turn),
            'timings': turn.get('timings'),
            'modelId': turn.get('modelId'),
            'problems': turn.get('problems'),
            'beforeUI': turn.get('before'), 'afterUI': turn.get('after'),
        })
        previous = after
    Path(args.out).write_text(
        ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf8')
    print(len(rows), 'turns ->', args.out)


if __name__ == '__main__':
    main()
