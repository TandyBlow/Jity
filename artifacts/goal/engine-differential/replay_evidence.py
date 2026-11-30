# -*- coding: utf-8 -*-
"""Replay recorded session transports with the Python oracle and compare digests.

For every evidence session under .local/real-runs/raw, rebuild the initial
state, apply committed points in order, and check each point's digest against
the recorded one. This is the differential-oracle check on real captures.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'backend'))

from app.schemas.world.contracts import TimelinePoint, WorldInitialState, WorldState  # noqa: E402
from app.services.world.apply import apply_point  # noqa: E402
from app.services.world.state import build_initial_state, state_digest  # noqa: E402

SRC = ROOT / '.local/real-runs/raw'
SESSIONS = ['session-abnormal-20261130.json', 'session-ops-20261130.json', 'session-plan-20261130.json',
            'session-push-20261130.json', 'session-talk-20261130.json', 'smoke-20261130-1.json']
EXTRA = [ROOT / 'results/product/evidence/scenarios-20261201.json']


def main():
    report = {'sessions': {}, 'points': 0, 'mismatches': [], 'headMismatches': []}
    sources = [(name, SRC / name) for name in SESSIONS] + [(path.name, path) for path in EXTRA if path.exists()]
    for name, path in sources:
        evidence = json.loads(path.read_text(encoding='utf-8'))
        session = {'turns': 0, 'points': 0, 'mismatches': 0}
        for turn in evidence.get('turns') or []:
            transport = (turn.get('snapshotAfterTurn') or {}).get('transport')
            if not isinstance(transport, dict):
                continue
            session['turns'] += 1
            state = build_initial_state(WorldInitialState.model_validate(transport['initial']))
            points = sorted(transport.get('points', {}).values(), key=lambda p: p['sequence'])
            for raw in points:
                point = TimelinePoint.model_validate(raw)
                try:
                    state = apply_point(state, point)
                except Exception as error:  # noqa: BLE001
                    report['mismatches'].append({'session': name, 'turn': turn.get('id'),
                                                 'point': raw.get('id'), 'error': f'{type(error).__name__}: {error}'})
                    session['mismatches'] += 1
                    continue
                recorded = (transport.get('pointStates') or {}).get(point.id, {}).get('stateDigest')
                digest = state_digest(state)
                report['points'] += 1
                session['points'] += 1
                if recorded and digest != recorded:
                    report['mismatches'].append({'session': name, 'turn': turn.get('id'),
                                                 'point': point.id, 'recorded': recorded, 'replayed': digest})
                    session['mismatches'] += 1
            head = transport.get('state')
            head_id = transport.get('headPointId')
            if isinstance(head, dict) and head_id:
                try:
                    head_digest = state_digest(WorldState.model_validate(head))
                except Exception as error:  # noqa: BLE001
                    report['headMismatches'].append({'session': name, 'turn': turn.get('id'),
                                                     'error': f'{type(error).__name__}: {error}'})
                    continue
                recorded = (transport.get('pointStates') or {}).get(head_id, {}).get('stateDigest')
                if recorded and head_digest != recorded:
                    report['headMismatches'].append({'session': name, 'turn': turn.get('id'),
                                                     'head': head_id, 'recorded': recorded,
                                                     'replayed': head_digest})
        report['sessions'][name] = session
    (HERE / 'engine-differential-report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'mismatches'}, ensure_ascii=False, indent=1))
    print('mismatch count', len(report['mismatches']), 'head', len(report['headMismatches']))
    for item in report['mismatches'][:3]:
        print(' ', item)
    print('WROTE', HERE / 'engine-differential-report.json')


if __name__ == '__main__':
    main()
