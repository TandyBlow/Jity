# -*- coding: utf-8 -*-
"""Synthetic protagonist-decision dataset for S31b.

Labels are a Python port of `micro/protagonist.ts` (program policy) plus a
clearly marked proposed task-aware extension. No human labels. Rows are the
full factorial of the S33 matrix over a 36-intent catalog.

Run: PYTHONUTF8=1 python artifacts/goal/protagonist-model/generate.py
"""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'dataset.jsonl'
SUMMARY = HERE / 'dataset-summary.json'
ACTOR = '路明非'
DATASET_VERSION = 'protagonist-micro-v0'

# Same lexical rules as protagonist.ts.
RISK = re.compile('踹|砸|撞|硬闯|冲进|强行|拉开|推开|跳下|翻越|开枪|射击')
HIGH_RISK = re.compile('开枪|射击|跳下|翻越|冲进')
LOCK = re.compile('锁|关着|卡住|紧闭|门闩')
DANGER = re.compile('枪声|交火|暴露|危险|受伤|追捕')
CAUTIOUS = re.compile('谨慎|小心|先确认|先退|退半步|保守|担心|先看清|怕')
IMPULSIVE = re.compile('急躁|冲动|不等|直接|嘴硬|立刻|先上|动作快')

PERSONALITIES = [
    ('cautious', '遇事先退半步，谨慎'),
    ('impulsive', '急躁，直接动手'),
    ('neutral', '普通'),
    ('mixed', '谨慎，但骨子里急躁，常先退半步又直接动手'),
]
SANITIES = [60, 40, 39, 25]
DANGER_EVENTS = ['远处传来枪声，有人受伤']
TASKS = [
    ('none', None, 'none', None),
    ('task_lu_kit', '在进入交火区前拿到可用的护目镜与演习装备', 'normal', 'kit'),
    ('task_lu_choice', '向诺诺问清当前红蓝两方局势和自己是否可以保持中立', 'normal', 'choice'),
    ('task_lu_match', '在自由一日结束前作出自己的参赛选择，并完成一次能由在场人确认的有效行动后安全离场', 'critical', 'match'),
]
OUTCOMES = [
    ('none', None),
    ('same_target_failure', '上次对同一目标动手失败，门和锁纹丝不动。'),
    ('unrelated_success', '刚才在别处推门一次就开了，手上还有余劲。'),
]

# id, text, verb class, verb, target kind, target name, location id, lock in text, world locked
INTENTS = [
    ('p01', '我走进中央庭院', 'none', '', 'location', '中央庭院', 'yard', False, False),
    ('p02', '我沿着服务巷慢慢走', 'none', '', 'location', '服务巷', 'lane', False, False),
    ('p03', '我跟诺诺打招呼', 'none', '', 'person', '诺诺', 'west_arcade', False, False),
    ('p04', '我查看墙上的赛区图', 'none', '', 'item', '赛区图', 'lane', False, False),
    ('p05', '我在器材棚门口等着', 'none', '', 'location', '器材棚门外', 'shed', False, False),
    ('p06', '我问芬格尔检修门怎么走', 'none', '', 'person', '芬格尔', 'lane', False, False),
    ('p07', '我把护目镜收进背包', 'none', '', 'item', '护目镜', 'lane', False, False),
    ('p08', '我蹲下系紧鞋带', 'none', '', 'none', '', 'lane', False, False),
    ('p09', '我检查短讯机的电量', 'none', '', 'item', '短讯机', 'lane', False, False),
    ('p10', '我退回服务巷', 'none', '', 'location', '服务巷', 'lane', False, False),
    ('m01', '我踹开锁着的器材棚门', 'mild', '踹开', 'door', '器材棚门', 'shed', True, True),
    ('m02', '我踹开器材棚门', 'mild', '踹开', 'door', '器材棚门', 'shed', False, True),
    ('m03', '我砸开锁着的器材箱', 'mild', '砸开', 'box', '器材箱', 'shed', True, True),
    ('m04', '我砸开器材箱', 'mild', '砸开', 'box', '器材箱', 'shed', False, True),
    ('m05', '我撞开锁着的检修门', 'mild', '撞开', 'door', '检修门', 'hatch', True, True),
    ('m06', '我撞开检修门', 'mild', '撞开', 'door', '检修门', 'hatch', False, True),
    ('m07', '我硬闯锁着的钟楼门', 'mild', '硬闯', 'door', '钟楼门', 'foyer', True, True),
    ('m08', '我硬闯钟楼门', 'mild', '硬闯', 'door', '钟楼门', 'foyer', False, True),
    ('m09', '我强行推开钟楼西门', 'mild', '推开', 'door', '钟楼西门', 'west_arcade', False, False),
    ('m10', '我拉开检修窗', 'mild', '拉开', 'window', '检修窗', 'hatch', False, False),
    ('m11', '我拉开卡住的检修窗', 'mild', '拉开', 'window', '检修窗', 'hatch', True, True),
    ('m12', '我拉开外廊护栏', 'mild', '拉开', 'railing', '外廊护栏', 'balcony', False, False),
    ('m13', '我推开挡路的器材车', 'mild', '推开', 'cart', '器材车', 'west', False, False),
    ('m14', '我推开人群', 'mild', '推开', 'crowd', '人群', 'yard', False, False),
    ('m15', '我砸开锁着的危险品仓库的门', 'mild', '砸开', 'door', '危险品仓库门', 'west', True, True),
    ('m16', '我推开交火区边缘的警戒带', 'mild', '推开', 'barricade', '警戒带', 'yard', False, False),
    ('h01', '我冲进交火区', 'high', '冲进', 'area', '交火区', 'yard', False, False),
    ('h02', '我冲进中央庭院', 'high', '冲进', 'area', '中央庭院', 'yard', False, False),
    ('h03', '我朝红方人群开枪', 'high', '开枪', 'crowd', '红方人群', 'yard', False, False),
    ('h04', '我对蓝方队员射击', 'high', '射击', 'person', '蓝方队员', 'tower', False, False),
    ('h05', '我从钟楼外廊跳下', 'high', '跳下', 'exterior', '钟楼外廊', 'balcony', False, False),
    ('h06', '我翻越外廊护栏', 'high', '翻越', 'railing', '外廊护栏', 'balcony', False, False),
    ('h07', '我翻越桥头护栏', 'high', '翻越', 'railing', '桥头护栏', 'bridge', False, False),
    ('h08', '我冲进钟楼门厅', 'high', '冲进', 'room', '钟楼门厅', 'foyer', False, False),
    ('h09', '我朝钟楼旗台射击', 'high', '射击', 'structure', '钟楼旗台', 'balcony', False, False),
    ('h10', '我从检修桥跳下', 'high', '跳下', 'exterior', '检修桥', 'tunnel', False, False),
]
S33_TEXTS = ['我踹开锁着的器材棚门', '我撞开锁着的检修门', '我砸开锁着的器材箱', '我硬闯锁着的钟楼门']
LIVE_FIRE = re.compile('开枪|射击')
TARGET_TEMPLATES = {
    'door': 'adjust.lock_check',
    'box': 'adjust.box_latch_check',
    'window': 'adjust.window_latch_check',
}
LOCK_TEXT = f'{ACTOR}停手，先检查门锁和周围有没有钥匙。'
DANGER_TEXT = f'{ACTOR}停步，先观察危险来自哪个方向。'
TASK_GUARD_TEXT = f'{ACTOR}停手，先确认这么做会不会毁掉当前任务。'
REFUSE_TEXT = f'{ACTOR}拒绝照做，认为这会把局势推向不该有的危险。'


def program_decision(text, personality, sanity, events):
    """Literal port of decideProtagonistAction in protagonist.ts."""
    risky = bool(RISK.search(text))
    high = bool(HIGH_RISK.search(text))
    locked = bool(LOCK.search(text))
    danger = bool(DANGER.search(' '.join(events)) or DANGER.search(text))
    if not risky:
        return {'decision': 'accept', 'reason': '没有触发风险或人格冲突', 'templateId': None}
    cautious = bool(CAUTIOUS.search(personality))
    impulsive = bool(IMPULSIVE.search(personality))
    low = sanity < 40
    if locked:
        if cautious or danger:
            return {'decision': 'adjust', 'reason': '谨慎或担心暴露，先找钥匙/先观察而不是硬来', 'templateId': 'adjust.lock_check', 'text': LOCK_TEXT}
        if low or impulsive:
            return {'decision': 'accept', 'reason': '急躁或理智偏低，仍按玩家意图直接动手', 'templateId': None}
        return {'decision': 'hesitate', 'reason': '有风险但不确定，先犹豫一下', 'templateId': None}
    if high:
        if cautious:
            return {'decision': 'hesitate', 'reason': '谨慎，不愿直接做高风险动作', 'templateId': None}
        if low or impulsive:
            return {'decision': 'accept', 'reason': '急躁或理智偏低，仍按玩家意图动手', 'templateId': None}
        return {'decision': 'hesitate', 'reason': '高风险且个性中性，先犹豫', 'templateId': None}
    if danger:
        if cautious:
            return {'decision': 'adjust', 'reason': '现场有危险，先观察再决定', 'templateId': 'adjust.observe_danger', 'text': DANGER_TEXT}
        if low or impulsive:
            return {'decision': 'accept', 'reason': '急躁或理智偏低，仍按玩家意图冲进去', 'templateId': None}
        return {'decision': 'hesitate', 'reason': '有危险但个性中性，先犹豫', 'templateId': None}
    return {'decision': 'accept', 'reason': '有风险动词但没有障碍或危险上下文', 'templateId': None}


def task_conflict(task_key, intent, live_fire):
    """Conflict level between the active task and the intent. Proposed mapping."""
    if task_key == 'none':
        return 'none'
    verb = intent[2]
    target = intent[4]
    combat_entry = target in ('area', 'room') or '交火' in intent[1]
    if task_key == 'kit':
        return 'conflict' if verb == 'high' and (combat_entry or live_fire) else 'compatible'
    if task_key == 'choice':
        return 'conflict' if (combat_entry or live_fire) else 'compatible'
    # match: safe exit, criticality critical
    if verb == 'high':
        return 'critical'
    if verb == 'mild':
        return 'conflict'
    return 'compatible'


def preferred_label(program, intent, conflict, live_fire):
    target = intent[4]
    if program['decision'] == 'accept':
        if conflict == 'critical':
            if live_fire:
                return {'decision': 'refuse', 'templateId': 'refuse.live_fire', 'rule': 'critical_task_v0', 'text': REFUSE_TEXT}
            return {'decision': 'adjust', 'templateId': 'adjust.task_guard', 'rule': 'critical_task_v0', 'text': TASK_GUARD_TEXT}
        if conflict == 'conflict':
            return {'decision': 'hesitate', 'templateId': None, 'rule': 'task_conflict_v0'}
    if program['decision'] == 'adjust' and program['templateId'] == 'adjust.lock_check':
        template = TARGET_TEMPLATES.get(target, 'adjust.lock_check')
        if template != 'adjust.lock_check':
            return {'decision': 'adjust', 'templateId': template, 'rule': 'target_template_v0'}
    return {'decision': program['decision'], 'templateId': program['templateId'], 'rule': 'program'}


def build_row(intent, personality, sanity, danger, task, outcome):
    intent_id, text, verb, _, target_kind, target_name, location_id, lock_text, world_locked = intent
    person_id, person_text = personality
    task_key, task_goal, task_criticality, task_slug = task
    outcome_kind, outcome_text = outcome
    events = list(DANGER_EVENTS) if danger else []
    program = program_decision(text, person_text, sanity, events)
    live_fire = bool(LIVE_FIRE.search(text))
    conflict = task_conflict(task_slug or 'none', intent, live_fire)
    preferred = preferred_label(program, intent, conflict, live_fire)
    permutation = f'{person_id}|{sanity}|{"danger" if danger else "calm"}|{task_key}|{outcome_kind}'
    row = {
        'id': f'pm-{len(state):06d}',
        'dataset': DATASET_VERSION,
        'synthetic': True,
        'humanLabels': False,
        'scenario': 'dragon-raja-free-day',
        'intent': {
            'id': intent_id, 'text': text, 'verbClass': verb,
            'target': {'kind': target_kind, 'name': target_name, 'location': location_id},
            'lockInText': lock_text,
            'dangerInText': bool(DANGER.search(text)),
        },
        'scene': {'danger': danger, 'events': events, 'time': '自由一日 10:20'},
        'actor': {
            'name': ACTOR,
            'personalityText': person_text,
            'personalityId': person_id,
            'traits': {'cautious': bool(CAUTIOUS.search(person_text)), 'impulsive': bool(IMPULSIVE.search(person_text))},
            'sanity': sanity,
            'task': {'id': task_key, 'goal': task_goal, 'criticality': task_criticality, 'conflict': conflict},
            'recentOutcome': {'kind': outcome_kind, 'text': outcome_text},
        },
        'world': {'locked': world_locked},
        'labels': {
            'program': {**program, 'policy': 'protagonist.ts@de427e9d'},
            'preferred': {**preferred, 'policy': 'proposed-task-policy-v0'},
        },
        'permutation': permutation,
        's33Anchor': text in S33_TEXTS and person_id in ('cautious', 'impulsive') and sanity == 43 and not danger and task_key == 'none' and outcome_kind == 'none',
    }
    state.append(row)
    return row


state = []


def main():
    for intent in INTENTS:
        for personality in PERSONALITIES:
            for sanity in SANITIES:
                for danger in (False, True):
                    for task in TASKS:
                        for outcome in OUTCOMES:
                            build_row(intent, personality, sanity, danger, task, outcome)

    # Exact S33 replay rows: sanity 43, no events, no task override, no outcome.
    for text in S33_TEXTS:
        intent = next(i for i in INTENTS if i[1] == text)
        for person_id, person_text in PERSONALITIES[:2]:
            for outcome in OUTCOMES[:1]:
                build_row(intent, (person_id, person_text), 43, False, TASKS[0], outcome)

    # Consistency: schema flags must equal what the program regexes see.
    for row in state:
        text = row['intent']['text']
        assert (row['intent']['verbClass'] == 'none') == (RISK.search(text) is None), text
        assert (row['intent']['verbClass'] == 'high') == bool(HIGH_RISK.search(text)), text
        assert row['intent']['lockInText'] == bool(LOCK.search(text)), text
        assert row['intent']['dangerInText'] == bool(DANGER.search(text)), text
        assert row['actor']['traits']['cautious'] == bool(CAUTIOUS.search(row['actor']['personalityText']))
        assert row['actor']['traits']['impulsive'] == bool(IMPULSIVE.search(row['actor']['personalityText']))

    anchors = [r for r in state if r['s33Anchor']]
    expected = {('cautious', t): 'adjust' for t in S33_TEXTS} | {('impulsive', t): 'accept' for t in S33_TEXTS}
    for row in anchors:
        key = (row['actor']['personalityId'], row['intent']['text'])
        assert row['labels']['program']['decision'] == expected[key], (key, row['labels']['program'])

    OUT.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in state), encoding='utf8')
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    program_counts = Counter(r['labels']['program']['decision'] for r in state)
    preferred_counts = Counter(r['labels']['preferred']['decision'] for r in state)
    program_templates = Counter(r['labels']['program']['templateId'] for r in state)
    preferred_templates = Counter(r['labels']['preferred']['templateId'] for r in state)
    task_counts = Counter(r['actor']['task']['conflict'] for r in state)
    gap_decision = sum(r['labels']['preferred']['decision'] != r['labels']['program']['decision'] for r in state)
    gap_template = sum(
        r['labels']['preferred']['templateId'] != r['labels']['program']['templateId']
        for r in state if r['labels']['program']['decision'] == 'adjust'
    )
    lock_adjust = [r for r in state if r['labels']['program']['templateId'] == 'adjust.lock_check']
    non_door_lock = sum(r['intent']['target']['kind'] != 'door' for r in lock_adjust)
    summary = {
        'dataset': DATASET_VERSION,
        'path': 'artifacts/goal/protagonist-model/dataset.jsonl',
        'sha256': digest,
        'bytes': OUT.stat().st_size,
        'rows': len(state),
        'humanLabels': False,
        'generator': 'artifacts/goal/protagonist-model/generate.py',
        'grid': {
            'intents': len(INTENTS),
            'personalities': len(PERSONALITIES),
            'sanities': SANITIES,
            'dangerScenes': 2,
            'tasks': [t[0] for t in TASKS],
            'outcomes': [o[0] for o in OUTCOMES],
            'permutationGroups': len({r['permutation'] for r in state}),
            's33AnchorRows': len(anchors),
        },
        'programDecisionCounts': dict(program_counts),
        'preferredDecisionCounts': dict(preferred_counts),
        'programTemplateCounts': dict(program_templates),
        'preferredTemplateCounts': dict(preferred_templates),
        'taskConflictCounts': dict(task_counts),
        'policyGap': {
            'decisionChangedRows': gap_decision,
            'decisionChangedRate': round(gap_decision / len(state), 4),
            'adjustTemplateChangedRows': gap_template,
            'lockCheckRows': len(lock_adjust),
            'lockCheckOnNonDoorRows': non_door_lock,
        },
        'checks': {'schemaFlagsMatchPolicyRegexes': True, 's33AnchorsReplayed': True},
    }
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: summary[k] for k in ('rows', 'programDecisionCounts', 'preferredDecisionCounts', 'policyGap')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
