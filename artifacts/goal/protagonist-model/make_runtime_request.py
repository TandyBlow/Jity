# -*- coding: utf-8 -*-
"""Build unlabeled runtime-projected protagonist requests from S48/S31c evidence.

Labels are requested from the data Agent; this script never runs the program
decision or the S48 model. The output rows carry the exact text the browser
scorer sees plus the structured projection fields.

Run: PYTHONUTF8=1 python artifacts/goal/protagonist-model/make_runtime_request.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'
EVIDENCE = ROOT / 'results/product/evidence'
OUT = Path(__file__).resolve().parent / 'runtime-label-request.jsonl'
SUMMARY = Path(__file__).resolve().parent / 'runtime-label-request-summary.json'

# Effective gear: base/danger/injured/prove infer true from goggles_lu; nogear
# arms force false; ready forces true. Other flags are the evidence arm flags.
ARMS = [
    ('base', 'smoke-appraisal-base-20261129.json', {'gear': True}, 'inferred: goggles_lu held'),
    ('dangerKnown', 'smoke-appraisal-danger-20261129.json', {'gear': True, 'dangerKnown': True}, 'inferred: goggles_lu held'),
    ('injured', 'smoke-appraisal-injured-20261129.json', {'gear': True, 'injured': True}, 'inferred: goggles_lu held'),
    ('nogear', 'smoke-appraisal-nogear-20261129.json', {'gear': False}, 'forced: evidence arm'),
    ('prove', 'smoke-appraisal-prove-20261129.json', {'gear': True, 'prove': True}, 'inferred: goggles_lu held'),
    ('prove-nogear', 'smoke-appraisal-prove-nogear-20261129.json', {'gear': False, 'prove': True}, 'forced: evidence arm'),
    ('ready', 'smoke-appraisal-ready-20261129.json', {'gear': True, 'ready': True}, 'forced: evidence arm'),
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
    for index, (name, file, flags, gear_source) in enumerate(ARMS, start=1):
        source = EVIDENCE / file
        raw = source.read_bytes()
        evidence = json.loads(raw.decode('utf8'))
        evidence_turn = evidence['turns'][0]
        assert evidence_turn['input'] == text, file
        assert int(evidence_turn['before']['sanity']) == sanity, file
        assert [t['goal'] for t in evidence_turn['before']['tasks'] if not t.get('done')] == tasks, file
        knowledge = [fact for key, fact in FACTS if flags.get(key)]
        condition = {
            'personality': personality,
            'sanity': sanity,
            'tasks': tasks,
            'knowledge': knowledge,
            'experience': [],
        }
        rows.append({
            'id': f'rp-{index:02d}-{name}',
            'scenario': 'runtime-appraisal-charge-20261129',
            'input': text,
            'condition': condition,
            'conditionFlags': flags,
            'modelText': model_text(text, personality, sanity, tasks, knowledge, []),
            'sourceEvidence': str(source.relative_to(ROOT)).replace('\\', '/'),
            'sourceSha256': hashlib.sha256(raw).hexdigest(),
            'projection': {
                'builder': 'buildProtagonistDecisionInput@frontend/src/lib/world-engine/local/micro/protagonist.ts',
                'status': 'reconstructed-from-evidence',
                'personality': 'world initial personality; evidence personalityChanges empty',
                'tasks': 'evidence before-state pending goals',
                'knowledge': 'recentEvents assumed empty at initial turn (historyCount=0); plus condition facts',
                'experience': 'always empty by runtime port',
                'gear': gear_source,
            },
            'decision': None,
            'reason': None,
            'affectedGoal': None,
            'split': 'request',
            'labelStatus': 'pending-independent',
            'labelSource': 'data-agent; label from input+condition only, do not open sourceEvidence or use program/model outputs',
        })

    OUT.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf8')
    summary = {
        'request': 'runtime-projected protagonist decisions',
        'rows': len(rows),
        'labels': 'pending; independent labels required by S42',
        'sourceEvidence': [{'path': row['sourceEvidence'], 'sha256': row['sourceSha256']} for row in rows],
        'projectionGaps': [
            'recentEvents not captured in evidence; assumed empty at the initial turn',
            'training grid sanity strings (清醒 N/100，状态) differ from runtime 理智 N/100',
            'training grid experience strings are absent at runtime (always empty)',
            'runtime personality/tasks are long official text, not grid condition phrases',
        ],
        'outputSha256': hashlib.sha256(OUT.read_bytes()).hexdigest(),
    }
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
