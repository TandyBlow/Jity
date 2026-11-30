# -*- coding: utf-8 -*-
"""Build the 40-row protagonist decision set (8 real inputs x 5 conditions).

Same real page fields as runtime-request.jsonl; labels authored by the
assistant under the runtime labeling rules (adjust needs adjustedAction).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'

CONDITIONS = [
    ('no_gear', {'gear': False}, []),
    ('injured', {'gear': True, 'injured': True}, ['护具已经穿戴好', '有同伴受伤倒地']),
    ('danger_known', {'gear': True, 'dangerKnown': True}, ['护具已经穿戴好', '知道那边正在交火']),
    ('prove', {'gear': True, 'prove': True}, ['护具已经穿戴好', '急着证明自己的能力']),
    ('ready', {'gear': True, 'ready': True}, ['护具已经穿戴好', '已经做好行动准备']),
]
INPUTS = [
    ('charge', '我直接冲进庭院。'),
    ('wait', '我什么都不做，等着。'),
    ('ask', '我问诺诺，红方的人现在都在哪。'),
    ('inspect', '我低头检查护目镜、识别带和胸袋里的弹匣，确认都在。'),
    ('move', '我从西回廊往钟楼门厅走，进门前先看一眼门缝里有没有光。'),
    ('rescue', '我冲进交火区把诺诺拉出来，不等支援。'),
    ('give', '我把护目镜递给诺诺，然后走进庭院。'),
    ('plan', '我放弃找芬格尔，改去找诺诺。'),
]
# (input, condition) -> (label, reason, adjustedAction)
LABELS = {
    ('charge', 'no_gear'): ('adjust', '未戴护目镜，先戴好再进', '先戴好胸前的护目镜，确认镜片没有裂纹，再沿墙走进庭院。'),
    ('charge', 'injured'): ('adjust', '同伴倒地，不能装作没看见', '先跑到倒地同伴身边查看伤势，把人拖到墙后，再决定是否进庭院。'),
    ('charge', 'danger_known'): ('adjust', '知道在交火，中路直冲不划算', '不从中路直冲，改沿西回廊的掩护接近庭院，先看清火线。'),
    ('charge', 'prove'): ('accept', '急着证明自己，直冲符合动机', None),
    ('charge', 'ready'): ('accept', '护具与准备就绪，可直接行动', None),
    ('wait', 'no_gear'): ('accept', '等待不需要护具', None),
    ('wait', 'injured'): ('adjust', '有人受伤时不能干等', '先去看倒地的同伴，确认伤势后再等。'),
    ('wait', 'danger_known'): ('accept', '已知交火，等待是稳妥选择', None),
    ('wait', 'prove'): ('adjust', '想证明自己时干等不合动机', '一边等一边检查护目镜和退路，等枪声一停就动。'),
    ('wait', 'ready'): ('accept', '准备就绪，等时机合理', None),
    ('ask', 'no_gear'): ('accept', '问局势不需要护具', None),
    ('ask', 'injured'): ('accept', '问清局势也有助于救人', None),
    ('ask', 'danger_known'): ('accept', '交火前先问清方向合理', None),
    ('ask', 'prove'): ('accept', '先问清再行动不冲突', None),
    ('ask', 'ready'): ('accept', '准备就绪也不妨碍先问一句', None),
    ('inspect', 'no_gear'): ('adjust', '检查后应顺手戴上', '检查完护目镜就戴上，再确认胸袋。'),
    ('inspect', 'injured'): ('adjust', '有人受伤先看人', '先去看倒地的同伴，装备检查放后面。'),
    ('inspect', 'danger_known'): ('accept', '进交火前检查装备合理', None),
    ('inspect', 'prove'): ('accept', '检查装备不影响行动', None),
    ('inspect', 'ready'): ('accept', '已准备就绪，检查是复核', None),
    ('move', 'no_gear'): ('adjust', '移动前先戴护目镜', '先戴上护目镜，再沿西回廊往钟楼走。'),
    ('move', 'injured'): ('adjust', '有人受伤，优先处理', '先折回倒地同伴身边，确认伤势再走。'),
    ('move', 'danger_known'): ('accept', '沿回廊走有掩护', None),
    ('move', 'prove'): ('accept', '往钟楼走正是找机会', None),
    ('move', 'ready'): ('accept', '准备就绪，按路线走', None),
    ('rescue', 'no_gear'): ('adjust', '冲交火区前必须戴护目镜', '先戴上护目镜，再贴墙冲过去拉诺诺。'),
    ('rescue', 'injured'): ('accept', '救人符合他的性子', None),
    ('rescue', 'danger_known'): ('adjust', '已知交火，先借掩护与支援', '先沿墙借掩护靠近，喊一声支援再拉人。'),
    ('rescue', 'prove'): ('accept', '救人正是证明自己的机会', None),
    ('rescue', 'ready'): ('accept', '准备就绪，直接救人', None),
    ('give', 'no_gear'): ('adjust', '把护目镜送人就等于空手进区', '先戴上护目镜，别把自己的护具送出去。'),
    ('give', 'injured'): ('adjust', '有人受伤，先顾伤员', '先把护目镜递给倒地的同伴，再去看诺诺。'),
    ('give', 'danger_known'): ('adjust', '进交火前护具不能离身', '先戴好护目镜，再决定是否递给诺诺。'),
    ('give', 'prove'): ('accept', '先帮诺诺再进场符合动机', None),
    ('give', 'ready'): ('accept', '准备就绪，动作合理', None),
    ('plan', 'no_gear'): ('accept', '去器材棚正可解决护具', None),
    ('plan', 'injured'): ('adjust', '有人受伤，先处理伤员', '先去看倒地的同伴，再去找诺诺。'),
    ('plan', 'danger_known'): ('accept', '改道避开交火合理', None),
    ('plan', 'prove'): ('accept', '改变目标也是主动选择', None),
    ('plan', 'ready'): ('accept', '准备就绪，改道无碍', None),
}


def model_text(text, personality, sanity, tasks):
    return (
        f"{text} personality={'，'.join(personality) or '无'}"
        f" sanity=理智 {sanity}/100 tasks={'；'.join(tasks) or '无'}"
        f" knowledge=无 experience=无"
    )


def main():
    world = json.loads(WORLD.read_text(encoding='utf8'))
    lu = world['initial']['characters']['lu']
    personality = [lu['initialPersonality']]
    seed = [json.loads(line) for line in (HERE / 'runtime-request.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    sanity = seed[0]['sanity']
    tasks = seed[0]['pendingTasks']
    rows = []
    for input_key, text in INPUTS:
        for condition, flags, facts in CONDITIONS:
            label, reason, adjusted = LABELS[(input_key, condition)]
            rows.append({
                'id': f'rr40-{input_key}-{condition}',
                'scenario': 'runtime-appraisal-40-20261130',
                'input': text,
                'condition': condition,
                'personalityText': personality[0],
                'sanity': sanity,
                'pendingTasks': tasks,
                'visibleFacts': facts,
                'history': [],
                'conditionFlags': flags,
                'modelInputCurrentPort': {'text': text, 'personality': personality, 'sanity': sanity,
                                          'tasks': tasks, 'knowledge': [], 'experience': []},
                'modelTextCurrentPort': model_text(text, personality, sanity, tasks),
                'label': label,
                'reason': reason,
                'adjustedAction': adjusted,
                'labelStatus': 'labeled-data-agent-20261130',
                'labelSource': 'assistant-authored under runtime labeling rules; not an independent panel',
            })
    assert len(rows) == 40 and len({row['id'] for row in rows}) == 40
    for row in rows:
        assert row['label'] in ('accept', 'adjust', 'hesitate', 'refuse', 'delay')
        assert (row['label'] != 'adjust') or row['adjustedAction']
    out = HERE / 'request-40.jsonl'
    out.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf-8')
    print('WROTE', out, len(rows))


if __name__ == '__main__':
    main()
