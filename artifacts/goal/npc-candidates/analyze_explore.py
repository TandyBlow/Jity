"""Summarize the epsilon exploration run: explored picks and their outcomes.

Console contract:
  [world-local space] <actor> ... explored=1|0 ...
  [world-local space-outcome] <actor> <outcome>
Within one turn the per-actor action precedes its result line.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

SPACE = re.compile(r'\[world-local space\] (\w+) .*explored=(\d)')
OUTCOME = re.compile(r'\[world-local space-outcome\] (\w+) (\w+)')
EXPLORE = re.compile(r'\[world-local space-explore\] (\w+) epsilon=')


def main(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    explored = 0
    decisions = 0
    explore_events = 0
    outcomes = {'explored': Counter(), 'top': Counter()}
    verbs = {'explored': Counter(), 'top': Counter()}
    for turn in data.get('turns') or []:
        pending = {}
        for line in turn.get('console') or []:
            if EXPLORE.search(line):
                explore_events += 1
                continue
            match = SPACE.search(line)
            if match:
                decisions += 1
                pending[match.group(1)] = match.group(2) == '1'
                verb = re.search(r'verb=(\S+)', line)
                if verb:
                    verbs['explored' if match.group(2) == '1' else 'top'][verb.group(1)] += 1
                if match.group(2) == '1':
                    explored += 1
                continue
            match = OUTCOME.search(line)
            if match and match.group(1) in pending:
                kind = 'explored' if pending.pop(match.group(1)) else 'top'
                outcomes[kind][match.group(2)] += 1
    total_outcomes = sum(outcomes['explored'].values()) + sum(outcomes['top'].values())
    report = {
        'decisions': decisions,
        'exploreEvents': explore_events,
        'exploredPicks': explored,
        'pairedOutcomes': total_outcomes,
        'outcomes': {kind: dict(counter) for kind, counter in outcomes.items()},
        'verbs': {kind: dict(counter) for kind, counter in verbs.items()},
    }
    out = Path(path).with_name(Path(path).stem + '-explore.json')
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f'wrote {out}')


if __name__ == '__main__':
    main(sys.argv[1])
