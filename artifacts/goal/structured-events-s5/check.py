#!/usr/bin/env python
"""S5 acceptance check for the events-arm page run.

Usage:
  python artifacts/goal/structured-events-s5/check.py <new-evidence.json>

Compares against the 2026-12-02 recorded runs in the same evidence directory.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / 'events-acceptance'
EXPECTED_DIGEST = '2797bf8fe8f658579c96598aca284a33ca82a6e6b1855673edf7153f88d52c56'


def final(doc):
    turn = doc['turns'][-1]
    tr = turn['snapshotAfterTurn']['transport']
    return tr, tr['pointStates'][tr['headPointId']]['stateDigest']


def main(path):
    doc = json.loads(Path(path).read_text(encoding='utf-8'))
    tr, digest = final(doc)
    events = tr.get('events') or {}
    total = sum(len(rows) for rows in events.values())
    issues = tr.get('eventIssues') or {}
    t7 = next((t for t in doc['turns'] if t['id'] == 't7-move-foyer'), {})
    t6 = next((t for t in doc['turns'] if t['id'] == 't6-mid-refresh'), {})
    multi = []
    for point_id, rows in events.items():
        by_actor = {}
        for event in rows:
            by_actor.setdefault(event.get('actorId'), []).append(event)
        for actor, actor_events in by_actor.items():
            outcomes = {event.get('goalOutcome') for event in actor_events}
            if len(actor_events) > 1 and len(outcomes) > 1:
                multi.append((point_id, actor, [event.get('goalOutcome') for event in actor_events]))
    checks = [
        ('status COMPLETED / no failures', doc.get('status') == 'COMPLETED' and not doc.get('failures')),
        ('final stateDigest matches baseline', digest == EXPECTED_DIGEST),
        ('no eventIssues', not issues),
        (f'events >= 119 (got {total})', total >= 119),
        ('t7 problems empty', t7.get('problems') == []),
        ('t7 accepted < 60 s', (t7.get('acceptedFirstReadableMs') or 10 ** 9) < 60000),
        ('t7 turn < 300 s', ((t7.get('timings') or {}).get('doneMs') or 10 ** 9) < 300000),
        ('t6 refresh restored', bool((t6.get('refreshMidSettle') or {}).get('restored'))),
    ]
    print(f"evidence: {path}")
    print(f"status={doc.get('status')} turns={len(doc.get('turns') or [])} failures={doc.get('failures')}")
    print(f"head={tr['headPointId']} digest={digest[:12]} events={total} points={len(events)} eventIssues={len(issues)}")
    print(f"t7 problems={t7.get('problems')} accepted={t7.get('acceptedFirstReadableMs')} done={(t7.get('timings') or {}).get('doneMs')}")
    print('compound actors (multi-event, differing goalOutcome):')
    for row in multi:
        print('  ', row)
    print('checks:')
    ok = True
    for label, passed in checks:
        ok = ok and passed
        print(f"  [{'x' if passed else ' '}] {label}")
    print('RESULT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
