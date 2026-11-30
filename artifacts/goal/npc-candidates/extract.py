"""Extract `[world-local space-candidates]` lines from an acceptance run.

Compact line format (console cap is 600 chars):
  [world-local space-candidates] <actor> n=<k> verb/task/stage/location/object/target/delegated/score|...
The chosen action is the first legal candidate; the value data is the top-5 set.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LINE = re.compile(r'\[world-local space-candidates\] (\w+) n=(\d+) (.+)$')
CHOSEN = re.compile(r'\[world-local space\] (\w+) task=(\S+) verb=(\S+)')


def parse_rows(body):
    rows = []
    for part in body.split('|'):
        fields = part.split('/')
        if len(fields) != 8:
            continue
        verb, task, stage, location, obj, target, delegated, score = fields
        try:
            score = float(score)
        except ValueError:
            continue
        rows.append({
            'verb': verb, 'task': task, 'stage': stage, 'location': location,
            'object': obj, 'target': target, 'delegated': delegated == 'D', 'score': score,
        })
    return rows


def main(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    decisions, chosen = [], []
    for turn in data.get('turns') or []:
        for line in turn.get('console') or []:
            match = LINE.search(line)
            if match:
                decisions.append({
                    'turn': turn.get('turn'), 'actor': match.group(1),
                    'n': int(match.group(2)), 'rows': parse_rows(match.group(3)),
                })
                continue
            match = CHOSEN.search(line)
            if match:
                chosen.append({'turn': turn.get('turn'), 'actor': match.group(1), 'task': match.group(2), 'verb': match.group(3)})
    verbs = Counter()
    tasks = Counter()
    spread = []
    per_actor = defaultdict(list)
    for decision in decisions:
        rows = decision['rows']
        if not rows:
            continue
        spread.append(round(rows[0]['score'] - rows[1]['score'], 2) if len(rows) > 1 else None)
        top = rows[0]
        per_actor[decision['actor']].append((top['verb'], top['task'], top['object'], top['target'], top['location']))
        for row in rows:
            verbs[row['verb']] += 1
            tasks[row['task']] += 1
    repeats = {}
    for actor, tops in per_actor.items():
        signatures = ['/'.join([verb, task, obj, target, location]) for verb, task, obj, target, location in tops]
        repeats[actor] = {
            'turns': len(tops),
            'topVerbs': Counter([verb for verb, *_ in tops]).most_common(),
            'topTasks': Counter([task for _, task, *_ in tops]).most_common(),
            'repeatedTop': [sig for sig, count in Counter(signatures).items() if count > 1],
        }
    gaps = [value for value in spread if value is not None]
    report = {
        'decisions': len(decisions),
        'chosen': len(chosen),
        'avgCandidates': round(sum(d['n'] for d in decisions) / max(1, len(decisions)), 2),
        'uniqueVerbs': len(verbs),
        'verbs': verbs.most_common(15),
        'topTasks': tasks.most_common(12),
        'scoreGapTop2': {
            'mean': round(sum(gaps) / max(1, len(gaps)), 2),
            'zeroGap': sum(1 for value in gaps if value == 0),
            'rows': len(gaps),
        },
        'perActor': repeats,
        'chosenRows': chosen[:20],
    }
    out = Path(path).with_name(Path(path).stem + '-candidates.json')
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({key: report[key] for key in ['decisions', 'chosen', 'avgCandidates', 'uniqueVerbs', 'scoreGapTop2', 'verbs']}, ensure_ascii=False, indent=2))
    print(f'wrote {out}')


if __name__ == '__main__':
    main(sys.argv[1])
