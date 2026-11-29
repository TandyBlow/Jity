# -*- coding: utf-8 -*-
"""T03: independent audit of recorded NPC actions against the action prompt's
own rule: do not copy 8 consecutive characters from a pending task goal.
Source: artifacts/goal/micro-workflow/behavior-data.jsonl (accepted 0.6B
actions, four runs). Writes summary.json and failures.md."""
import json
import re
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'micro-workflow/behavior-data.jsonl'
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


def subsequence_coverage(a, b):
    """TS guard's sharedSubsequence(a, b).coverage: common subsequence / len(a)."""
    left, right = skeleton(a), skeleton(b)
    if not left:
        return 0.0
    previous = [0] * (len(right) + 1)
    for i in range(1, len(left) + 1):
        current = [0] * (len(right) + 1)
        for j in range(1, len(right) + 1):
            current[j] = previous[j - 1] + 1 if left[i - 1] == right[j - 1] \
                else max(previous[j], current[j - 1])
        previous = current
    return previous[len(right)] / len(left)


def current_guard(text, goals):
    """Approximation of checks.ts taskGoalCopy: equality, short-goal 60% span,
    or 85% subsequence coverage."""
    for goal in goals:
        value, target = skeleton(text), skeleton(goal)
        if value == target:
            return goal
        if len(target) <= 12 and lcs(text, goal) >= max(4, -(-int(len(target) * 0.6) // 1)):
            return goal
        if subsequence_coverage(text, goal) >= 0.85:
            return goal
    return None


def parse_sheet(input_text):
    actor = re.search(r'角色：([^；]+)', input_text)
    location = re.search(r'位置：([^；]+)', input_text)
    tasks = re.findall(r'(task_[^=；]+)=([^；]+)', input_text)
    return (actor.group(1) if actor else '', location.group(1) if location else '', tasks)


def main():
    rows = [json.loads(l) for l in open(DATA, encoding='utf8') if l.strip()]
    items = []
    for row in rows:
        actor, location, tasks = parse_sheet(row['input'])
        scored = sorted(((lcs(row['text'], goal), tid, goal) for tid, goal in tasks), reverse=True)
        best = scored[0] if scored else (0, '', '')
        items.append({'label': row['label'], 'text': row['text'], 'actor': actor, 'location': location,
                      'tasks': len(tasks), 'overlap': best[0], 'overlapTask': best[1],
                      'overlapGoal': best[2], 'startsLet': row['text'].startswith('让'),
                      'actorFirst': row['text'].startswith(actor) or row['text'].startswith(('他', '她')),
                      'guardRejected': current_guard(row['text'], [goal for _, goal in tasks]) is not None,
                      'length': len(row['text'])})
    unique = {}
    for item in items:
        unique.setdefault(item['text'], item)
    per_label = {}
    for label in sorted({i['label'] for i in items}):
        sub = [i for i in items if i['label'] == label]
        usub = {i['text']: i for i in sub}.values()
        per_label[label] = {
            'rows': len(sub), 'unique': len({i['text'] for i in sub}),
            'flaggedRows': sum(1 for i in sub if i['overlap'] >= 8),
            'flaggedUnique': sum(1 for i in usub if i['overlap'] >= 8),
            'startsLet': sum(1 for i in sub if i['startsLet']),
            'actorFirst': sum(1 for i in sub if i['actorFirst']),
        }
    flagged = sorted((i for i in unique.values() if i['overlap'] >= 8), key=lambda i: -i['overlap'])
    summary = {
        'rows': len(items), 'uniqueTexts': len(unique),
        'duplicateRows': len(items) - len(unique),
        'flaggedRows': sum(1 for i in items if i['overlap'] >= 8),
        'flaggedUnique': len(flagged),
        'overlap12Rows': sum(1 for i in items if i['overlap'] >= 12),
        'flaggedGuardReject': sum(1 for i in items if i['overlap'] >= 8 and i['guardRejected']),
        'flaggedGuardPass': sum(1 for i in items if i['overlap'] >= 8 and not i['guardRejected']),
        'startsLetRows': sum(1 for i in items if i['startsLet']),
        'actorFirstRows': sum(1 for i in items if i['actorFirst']),
        'medianLength': statistics.median(i['length'] for i in items),
        'byLabel': per_label,
        'flagged': [{'text': i['text'], 'overlap': i['overlap'], 'goal': i['overlapGoal'],
                     'label': i['label'], 'actor': i['actor'], 'location': i['location'],
                     'guardRejected': i['guardRejected']} for i in flagged],
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    lines = ['# NPC action goal-copy failures (T03)', '',
             f'Rows {summary["rows"]}, unique {summary["uniqueTexts"]}, flagged rows {summary["flaggedRows"]}, '
             f'flagged unique {summary["flaggedUnique"]}.', '',
             '| overlap | category | actor | action text | copied goal | current guard |',
             '| --- | --- | --- | --- | --- | --- |']
    for i in flagged:
        lines.append(f'| {i["overlap"]} | {i["label"]} | {i["actor"]} | {i["text"]} | {i["overlapGoal"]} | '
                     f'{"reject" if i["guardRejected"] else "PASS"} |')
    (HERE / 'failures.md').write_text('\n'.join(lines) + '\n', encoding='utf8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'flagged'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
