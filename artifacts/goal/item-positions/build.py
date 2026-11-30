# -*- coding: utf-8 -*-
"""Expand seed.json into the S55 item-effect input rows and pairwise rows.

rows.jsonl: one row per seed row, with the exact fields the browser port's
ItemEffectInput sees (facts, named items with current positions, containers).
pairs.jsonl: for rows whose target moves at least one item, one row per
(item, container) with label 1 for the labelled container and 0 otherwise.
Negative seed rows stay in rows.jsonl as abstention checks; they emit no pairs.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORLD = ROOT / 'frontend/public/worlds/dragon-raja-free-day.world.json'


def world_space():
    world = json.loads(WORLD.read_text(encoding='utf-8'))
    initial = world.get('initial') or world
    containers = []
    for cid, row in (initial.get('locations') or {}).items():
        containers.append({'id': cid, 'name': row.get('name') or cid, 'kind': 'location',
                           'slots': [{'id': s['id'], 'label': s['label']} for s in (row.get('slots') or [])]})
    for iid, row in (initial.get('items') or {}).items():
        if (row.get('slots') or []):
            containers.append({'id': iid, 'name': row.get('name') or iid, 'kind': 'item',
                               'slots': [{'id': s['id'], 'label': s['label']} for s in row['slots']]})
    for cid, row in (initial.get('characters') or {}).items():
        containers.append({'id': cid, 'name': row.get('name') or cid, 'kind': 'character',
                           'slots': [{'id': s['id'], 'label': s['label']} for s in (row.get('slots') or [])]})
    items = {}
    for iid, row in (initial.get('items') or {}).items():
        items[iid] = {'id': iid, 'name': row.get('name') or iid,
                      'position': row.get('initialPosition') or {'containerId': None, 'slotId': None}}
    return containers, items


def scene_space(scene):
    containers = [dict(c) for c in scene['containers']]
    items = {i['id']: dict(i) for i in scene['items']}
    return containers, items


def named(items, fact):
    out = []
    for iid, item in items.items():
        name = item.get('name') or ''
        if iid in fact or (len(name) >= 2 and name in fact):
            out.append(item)
    return out


def main():
    seed = json.loads((HERE / 'seed.json').read_text(encoding='utf-8'))
    dragon_containers, dragon_items = world_space()
    rows_out, pairs_out = [], []
    for row in seed['rows']:
        containers, items = scene_space(seed['scenes'][row['scene']])
        items_list = [items[i] for i in row.get('items') or []] or named(items, row['fact'])
        rows_out.append({'id': row['id'], 'scene': row['scene'], 'split': row['split'], 'source': 'authored',
                         'facts': [row['fact']], 'items': items_list, 'containers': containers,
                         'target': row['target'], 'note': row.get('note')})
    for row in seed['real']:
        containers, items = dragon_containers, dragon_items
        items_list = named(items, row['fact'])
        rows_out.append({'id': row['id'], 'scene': row['world'], 'split': 'test-only', 'source': row['source'],
                         'facts': [row['fact']], 'items': items_list, 'containers': containers,
                         'target': row['target'], 'note': row.get('note')})
    for row in rows_out:
        if not row['target']:
            continue
        for item in row['items']:
            for container in row['containers']:
                label = int(any(t['entityId'] == item['id'] and t['containerId'] == container['id']
                                for t in row['target']))
                pairs_out.append({'id': f"{row['id']}:{item['id']}:{container['id']}", 'rowId': row['id'],
                                  'split': row['split'], 'scene': row['scene'], 'fact': row['facts'][0],
                                  'item': {'id': item['id'], 'name': item['name']},
                                  'container': {'id': container['id'], 'name': container['name'], 'kind': container['kind']},
                                  'label': label})
    for name, data in (('rows.jsonl', rows_out), ('pairs.jsonl', pairs_out)):
        with open(HERE / name, 'w', encoding='utf-8') as handle:
            for row in data:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(json.dumps({'rows': len(rows_out), 'pairs': len(pairs_out),
                      'trainRows': sum(1 for r in rows_out if r['split'] == 'train'),
                      'devRows': sum(1 for r in rows_out if r['split'] == 'dev'),
                      'testRows': sum(1 for r in rows_out if r['split'] == 'test-only'),
                      'positivePairs': sum(1 for p in pairs_out if p['label'] == 1)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
