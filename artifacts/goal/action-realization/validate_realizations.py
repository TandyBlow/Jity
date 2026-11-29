# -*- coding: utf-8 -*-
"""T04: validate the structured-action seed set and the template renderer.
Checks: actor/object/target coverage, third person, length, and the T03 guard
(no 8 consecutive characters copied from any world task goal)."""
import difflib
import json
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'
STRIP = re.compile(r'[\s　，。；：、！？…—–\-·,.;:!?()（）【】\[\]《》<>"\'“”‘’「」『』]')


def skeleton(text):
    return STRIP.sub('', text)


def lcs(a, b):
    left, right = skeleton(a), skeleton(b)
    if not left or not right:
        return 0
    previous = [0] * (len(right) + 1)
    best = 0
    for i in range(1, len(left) + 1):
        current = [0] * (len(right) + 1)
        for j in range(1, len(right) + 1):
            if left[i - 1] == right[j - 1]:
                current[j] = previous[j - 1] + 1
                best = max(best, current[j])
        previous = current
    return best


def bigrams(text):
    text = ''.join(ch for ch in text if '一' <= ch <= '鿿')
    return {text[i:i + 2] for i in range(len(text) - 1)}


def coverage(part, text):
    grams = bigrams(part)
    return len(grams & bigrams(text)) / max(1, len(grams))


def core(name):
    value = re.sub(r'^.+?的', '', name or '')
    return value if len(value) >= 2 else (name or '')


def goals_of(world):
    goals = []
    for character in world['initial']['characters'].values():
        for task in (character.get('tasks') or {}).values():
            if task.get('goal'):
                goals.append(task['goal'])
    return goals


def check(text, structure, goals):
    problems = []
    if structure['actor'] not in text:
        problems.append('actor_missing')
    if structure.get('object') and coverage(core(structure['object']), text) < 0.3:
        problems.append(f'object_missing:{core(structure["object"])}')
    if structure.get('target') and structure['target'] not in text:
        problems.append(f'target_missing:{structure["target"]}')
    if any(lcs(text, goal) >= 8 for goal in goals):
        problems.append('goal_copy_8')
    if len(text) > 60:
        problems.append(f'too_long:{len(text)}')
    if re.search(r'(?:^|[，。；：])\s*我', text):
        problems.append('first_person')
    return problems


def render(templates, structure):
    values = {'actor': structure['actor'], 'object': core(structure.get('object') or ''),
              'target': structure.get('target') or '', 'location': structure.get('location') or ''}
    out = []
    for template in templates.get(f"{structure['category']}/{structure['verb']}", []):
        keys = set(re.findall(r'\{(\w+)\}', template))
        if any(not values.get(key) for key in keys):
            continue
        if structure.get('object') and 'object' not in keys:
            continue
        if structure.get('target') and 'target' not in keys:
            continue
        out.append(template.format(**values))
    return out


def main():
    world = json.loads(WORLD.read_text(encoding='utf8'))
    goals = goals_of(world)
    rows = [json.loads(l) for l in open(HERE / 'structures.jsonl', encoding='utf8') if l.strip()]
    templates = json.loads((HERE / 'templates.json').read_text(encoding='utf8'))
    failures, hand_texts, template_texts = [], [], []
    best_matches = []
    for row in rows:
        for text in row['realizations']:
            hand_texts.append(text)
            problems = check(text, row, goals)
            if problems:
                failures.append({'id': row['id'], 'kind': 'hand', 'text': text, 'problems': problems})
        rendered = render(templates, row)
        if len(rendered) < 2:
            failures.append({'id': row['id'], 'kind': 'template', 'problems': ['fewer_than_2_templates']})
        for text in rendered:
            template_texts.append(text)
            problems = check(text, row, goals)
            if problems:
                failures.append({'id': row['id'], 'kind': 'template', 'text': text, 'problems': problems})
            best_matches.append(max(difflib.SequenceMatcher(None, text, hand).ratio() for hand in row['realizations']))
    recorded_flagged = sum(1 for row in rows if any(lcs(row['recorded'], goal) >= 8 for goal in goals))
    summary = {
        'structures': len(rows),
        'handRealizations': len(hand_texts),
        'templateTexts': len(template_texts),
        'uniqueHand': len(set(hand_texts)),
        'uniqueTemplate': len(set(template_texts)),
        'guardFlaggedRecorded': recorded_flagged,
        'handFailures': sum(1 for f in failures if f['kind'] == 'hand'),
        'templateFailures': sum(1 for f in failures if f['kind'] == 'template'),
        'lengthMeanHand': round(statistics.mean(len(t) for t in hand_texts), 1),
        'lengthMaxHand': max(len(t) for t in hand_texts),
        'templateBestMatchMean': round(statistics.mean(best_matches), 3) if best_matches else None,
        'byCategory': {key: sum(1 for row in rows if f"{row['category']}/{row['verb']}" == key)
                       for key in sorted({f"{row['category']}/{row['verb']}" for row in rows})},
        'failures': failures,
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'failures'}, ensure_ascii=False))
    for failure in failures:
        print('FAIL', json.dumps(failure, ensure_ascii=False))


if __name__ == '__main__':
    main()
