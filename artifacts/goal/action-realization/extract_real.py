# -*- coding: utf-8 -*-
"""T12: extract real NPC actions with their structured fields from the
semantic evidence files, filter goal copies / first person / overlength, and
write a clean realization corpus. CPU-only."""
import glob
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))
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


def goals_of(turn):
    goals = []
    for side in ('before', 'after'):
        for task in (turn.get(side) or {}).get('tasks') or []:
            if task.get('goal'):
                goals.append(task['goal'])
    return goals


def main():
    rows, files = [], 0
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        turns = data.get('turns') or []
        if not isinstance(turns, list):
            continue
        files += 1
        for turn in turns:
            goals = goals_of(turn)
            for action in turn.get('actions') or []:
                if not isinstance(action, dict) or action.get('task') != 'action':
                    continue
                value = action.get('value') or {}
                text = value.get('text') or ''
                structured = value.get('structured') or {}
                actor = structured.get('actorId') or action.get('key')
                if not text or actor == 'lu' or 'protagonist_command' in (action.get('issues') or []):
                    continue
                overlap = max((lcs(text, goal) for goal in goals), default=0)
                rows.append({
                    'source': Path(path).name, 'turnId': turn.get('id'), 'actorId': actor,
                    'text': text, 'category': structured.get('category'),
                    'targetIds': structured.get('targetIds') or [],
                    'itemIds': structured.get('itemIds') or [],
                    'destination': structured.get('destination'),
                    'goalOverlap': overlap, 'startsLet': text.startswith('让'),
                    'firstPerson': bool(re.search(r'(?:^|[，。；：])\s*我', text)),
                    'length': len(text), 'input': turn.get('input'),
                })
    unique = {}
    for row in rows:
        key = (row['text'], row['category'], row['actorId'])
        unique.setdefault(key, row)
    clean = [r for r in unique.values()
             if r['goalOverlap'] < 8 and not r['firstPerson'] and 4 <= r['length'] <= 60]
    structured = [r for r in clean if r['category']]
    by_actor = Counter(r['actorId'] for r in rows)
    by_actor_unique = Counter(r['actorId'] for r in unique.values())
    top_repeated = Counter(r['text'] for r in rows).most_common(10)
    per_file_unique = Counter(r['source'] for r in unique.values())
    summary = {
        'evidenceFiles': files, 'actionRows': len(rows), 'uniqueActions': len(unique),
        'duplicateRatio': round(1 - len(unique) / max(1, len(rows)), 4),
        'perActor': {a: {'rows': by_actor[a], 'unique': by_actor_unique[a]}
                     for a in sorted(by_actor, key=lambda x: -by_actor[x])[:10]},
        'perFileUniqueMedian': sorted(per_file_unique.values())[len(per_file_unique) // 2] if per_file_unique else 0,
        'topRepeated': top_repeated,
        'goalCopy8': sum(1 for r in unique.values() if r['goalOverlap'] >= 8),
        'startsLet': sum(1 for r in unique.values() if r['startsLet']),
        'firstPerson': sum(1 for r in unique.values() if r['firstPerson']),
        'clean': len(clean), 'structured': len(structured),
        'cleanCategories': dict(Counter(r['category'] for r in clean)),
        'allCategories': dict(Counter(r['category'] for r in unique.values())),
        'cleanExamples': [r['text'] for r in clean[:10]],
        'rejectedExamples': [r['text'] for r in unique.values() if r['goalOverlap'] >= 8][:5],
    }
    (HERE / 'real-actions.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                      for r in unique.values()), encoding='utf8')
    (HERE / 'real-actions-clean.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                            for r in clean), encoding='utf8')
    (HERE / 'real-actions-structured.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                                 for r in structured), encoding='utf8')
    (HERE / 'real-actions-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                    encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
