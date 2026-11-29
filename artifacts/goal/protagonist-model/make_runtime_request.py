# -*- coding: utf-8 -*-
"""Build the runtime-projected label request for the protagonist decision model.

Five conditions, same real page input, real page fields. No program labels,
no model scores, no training. Output: runtime-request.jsonl.

Run: PYTHONUTF8=1 python artifacts/goal/protagonist-model/make_runtime_request.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'
EVIDENCE = ROOT / 'results/product/evidence'
OUT = Path(__file__).resolve().parent / 'runtime-request.jsonl'

# The five flags in ProtagonistConditions. gear is represented by the no-gear
# arm; the other four arms set their flag true. All share one input.
ARMS = [
    ('no_gear', 'smoke-appraisal-nogear-20261129.json', {'gear': False}, 'no gear; forced in evidence arm'),
    ('injured', 'smoke-appraisal-injured-20261129.json', {'gear': True, 'injured': True}, 'gear inferred from goggles_lu held; injured forced'),
    ('danger_known', 'smoke-appraisal-danger-20261129.json', {'gear': True, 'dangerKnown': True}, 'gear inferred from goggles_lu held; danger forced'),
    ('prove', 'smoke-appraisal-prove-20261129.json', {'gear': True, 'prove': True}, 'gear inferred from goggles_lu held; prove forced'),
    ('ready', 'smoke-appraisal-ready-20261129.json', {'gear': True, 'ready': True}, 'gear and ready forced in evidence arm'),
]
FACTS = [
    ('gear', '护具已经穿戴好'),
    ('ready', '已经做好行动准备'),
    ('injured', '有同伴受伤倒地'),
    ('dangerKnown', '知道那边正在交火'),
    ('prove', '急着证明自己的能力'),
]


def model_text(text, personality, sanity, tasks, knowledge, experience):
    return (
        f"{text} personality={'，'.join(personality) or '无'}"
        f" sanity=理智 {sanity}/100 tasks={'；'.join(tasks) or '无'}"
        f" knowledge={'；'.join(knowledge) or '无'}"
        f" experience={'；'.join(experience) or '无'}"
    )


def main():
    world = json.loads(WORLD.read_text(encoding='utf8'))
    lu = world['initial']['characters']['lu']
    personality = [lu['initialPersonality']]
    base = json.loads((EVIDENCE / 'smoke-appraisal-base-20261129.json').read_text(encoding='utf8'))
    turn = base['turns'][0]
    text = turn['input']
    sanity = int(turn['before']['sanity'])
    tasks = [task['goal'] for task in turn['before']['tasks'] if not task.get('done')]
    if turn['before'].get('personalityChanges'):
        raise SystemExit('unexpected active personality changes; projection needs manual review')

    rows = []
    for index, (condition, file, flags, gear_source) in enumerate(ARMS, start=1):
        source = EVIDENCE / file
        raw = source.read_bytes()
        evidence = json.loads(raw.decode('utf8'))
        evidence_turn = evidence['turns'][0]
        assert evidence_turn['input'] == text, file
        assert int(evidence_turn['before']['sanity']) == sanity, file
        assert [t['goal'] for t in evidence_turn['before']['tasks'] if not t.get('done')] == tasks, file
        facts = [fact for key, fact in FACTS if flags.get(key)]
        rows.append({
            'id': f'rr-{index:02d}-{condition}',
            'scenario': 'runtime-appraisal-charge-20261129',
            'input': text,
            'condition': condition,
            'personalityText': personality[0],
            'sanity': sanity,
            'pendingTasks': tasks,
            'visibleFacts': facts,
            'history': [],
            'conditionFlags': flags,
            'modelInputCurrentPort': {
                'text': text,
                'personality': personality,
                'sanity': sanity,
                'tasks': tasks,
                'knowledge': facts,
                'experience': [],
            },
            'modelTextCurrentPort': model_text(text, personality, sanity, tasks, facts, []),
            'sourceEvidence': str(source.relative_to(ROOT)).replace('\\', '/'),
            'sourceSha256': hashlib.sha256(raw).hexdigest(),
            'projection': {
                'builder': 'buildProtagonistDecisionInput@frontend/src/lib/world-engine/local/micro/protagonist.ts',
                'status': 'reconstructed-from-evidence',
                'personality': 'world initial personality; evidence personalityChanges empty',
                'sanity': 'evidence before-state',
                'tasks': 'evidence before-state pending goals',
                'visibleFacts': 'condition facts; recentEvents not captured in evidence',
                'history': 'empty at initial turn (historyCount=0); exact recentEvents missing',
                'experience': 'always empty in the current runtime port',
                'gear': gear_source,
            },
            'label': None,
            'reason': None,
            'adjustedAction': None,
            'labelStatus': 'pending-independent',
            'labelSource': 'data-agent; blind; do not open sourceEvidence or use program/model outputs',
        })

    OUT.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf8')
    print(json.dumps({
        'path': str(OUT.relative_to(ROOT)).replace('\\', '/'),
        'rows': len(rows),
        'conditions': [row['condition'] for row in rows],
        'sha256': hashlib.sha256(OUT.read_bytes()).hexdigest(),
        'labels': 'pending-independent',
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
