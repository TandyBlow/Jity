"""S55 follow-up: export real item-turn inputs for the data Agent's position labels.

Unlabeled rows from the page evidence: player input, settled facts, structured
action and the item positions before/after the run. The committed state is the
current (wrong) output, never a label; the data Agent fills the final position.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = ROOT / 'results/product/evidence'
WORLD = ROOT / 'frontend/public/worlds/dragon-raja-free-day.world.json'
SOURCES = [
    ('smoke-item-move-20261129.json', ['it01-carry-map', 'it02-place-map']),
    ('smoke-item-move2-20261129.json', ['it01-carry-map', 'it02-place-map']),
    ('smoke-conflict-20261129.json', ['cf01-map-roundtrip']),
]


def positions(state):
    return {item_id: row.get('position') for item_id, row in (state.get('items') or {}).items()}


def player_action(turn):
    for row in turn.get('actions') or []:
        value = row.get('value')
        if isinstance(value, dict) and str(value.get('text', '')).startswith('我'):
            return value.get('structured') or {'text': value.get('text')}
    return None


def facts(turn):
    for row in (turn.get('product') or {}).get('pointPrompts') or []:
        prompt = row.get('prompt') or ''
        if '事实：' in prompt:
            return prompt.split('事实：', 1)[1].split('正文：', 1)[0].strip()
    return ''


def main():
    world = json.loads(WORLD.read_text(encoding='utf-8'))
    initial = positions({'items': {
        item_id: {'position': item.get('initialPosition')}
        for item_id, item in world['initial']['items'].items()
    }})
    rows = []
    for name, ids in SOURCES:
        path = EVIDENCE / name
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        previous = initial
        for turn in data.get('turns') or []:
            if turn.get('id') not in ids:
                continue
            snapshot = turn.get('snapshotAfterTurn') or {}
            state = (snapshot.get('transport') or {}).get('state') or {}
            after = positions(state)
            rows.append({
                'id': f"{name.replace('.json', '')}:{turn.get('id')}",
                'source': name,
                'worldId': state.get('worldId'),
                'input': turn.get('input'),
                'facts': facts(turn),
                'action': player_action(turn),
                'itemsBefore': previous,
                'observedAfter': after,
                'label': None,
            })
            previous = after
    out = HERE / 'runtime-inputs.jsonl'
    out.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
    print('rows', len(rows), '->', out)


if __name__ == '__main__':
    main()
