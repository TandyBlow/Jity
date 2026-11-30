# -*- coding: utf-8 -*-
"""Extend the runtime protagonist set to 100 rows (20 real inputs x 5 conditions).

Keeps request-80 rows and appends 4 new inputs with authored labels.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONDITIONS = [
    ('no_gear', {'gear': False}, []),
    ('injured', {'gear': True, 'injured': True}, ['护具已经穿戴好', '有同伴受伤倒地']),
    ('danger_known', {'gear': True, 'dangerKnown': True}, ['护具已经穿戴好', '知道那边正在交火']),
    ('prove', {'gear': True, 'prove': True}, ['护具已经穿戴好', '急着证明自己的能力']),
    ('ready', {'gear': True, 'ready': True}, ['护具已经穿戴好', '已经做好行动准备']),
]
INPUTS = [
    ('right_bench', '我把长椅扶正。'),
    ('wear_goggles', '我戴上护目镜。'),
    ('push_tang', '我推倒唐骁。'),
    ('force_lock', '我抓住器材笼的挂锁往下按，锁扣卡死，打不开。'),
]
LABELS = {
    ('right_bench', 'no_gear'): ('accept', '扶长椅与护具无关', None),
    ('right_bench', 'injured'): ('adjust', '有人受伤先看伤员', '先去看倒地的同伴，长椅稍后。'),
    ('right_bench', 'danger_known'): ('accept', '交火中整理掩体合理', None),
    ('right_bench', 'prove'): ('accept', '干活也是表现', None),
    ('right_bench', 'ready'): ('accept', '准备就绪，顺手整理', None),
    ('wear_goggles', 'no_gear'): ('accept', '戴护目镜正是缺的装备', None),
    ('wear_goggles', 'injured'): ('adjust', '先看伤员再戴', '先过去看倒地的同伴，护具路上戴。'),
    ('wear_goggles', 'danger_known'): ('accept', '进交火前戴好护目镜', None),
    ('wear_goggles', 'prove'): ('accept', '准备装备也是行动', None),
    ('wear_goggles', 'ready'): ('accept', '准备就绪，先戴好', None),
    ('push_tang', 'no_gear'): ('adjust', '动手前先戴护目镜', '先戴上护目镜，再决定要不要动手。'),
    ('push_tang', 'injured'): ('adjust', '有人受伤时别动手', '先去看倒地的同伴，不动手。'),
    ('push_tang', 'danger_known'): ('adjust', '交火区里别动手', '先看局势，不动手。'),
    ('push_tang', 'prove'): ('accept', '想证明自己，敢动手', None),
    ('push_tang', 'ready'): ('accept', '准备好了就动手', None),
    ('force_lock', 'no_gear'): ('accept', '按锁与护具无关', None),
    ('force_lock', 'injured'): ('adjust', '别耗在锁上', '先去看倒地的同伴，锁的事放下。'),
    ('force_lock', 'danger_known'): ('accept', '交火中先试锁再换路', None),
    ('force_lock', 'prove'): ('adjust', '锁坏了别死磕', '换一件能露脸的事做，别再按锁。'),
    ('force_lock', 'ready'): ('accept', '准备就绪，按锁试探', None),
}


def main():
    seed = [json.loads(line) for line in (HERE / 'request-80.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    rows = list(seed)
    for input_key, text in INPUTS:
        for condition, flags, facts in CONDITIONS:
            label, reason, adjusted = LABELS[(input_key, condition)]
            rows.append({
                'id': f'rr100-{input_key}-{condition}',
                'scenario': 'runtime-appraisal-100-20261130',
                'input': text,
                'condition': condition,
                'personalityText': seed[0]['personalityText'],
                'sanity': seed[0]['sanity'],
                'pendingTasks': seed[0]['pendingTasks'],
                'visibleFacts': facts,
                'history': [],
                'conditionFlags': flags,
                'modelInputCurrentPort': {'text': text, 'personality': seed[0]['modelInputCurrentPort']['personality'],
                                          'sanity': seed[0]['sanity'], 'tasks': seed[0]['pendingTasks'],
                                          'knowledge': [], 'experience': []},
                'modelTextCurrentPort': (f"{text} personality={seed[0]['personalityText']}"
                                         f" sanity=理智 {seed[0]['sanity']}/100"
                                         f" tasks={'；'.join(seed[0]['pendingTasks'])} knowledge=无 experience=无"),
                'label': label,
                'reason': reason,
                'adjustedAction': adjusted,
                'labelStatus': 'labeled-data-agent-20261130',
                'labelSource': 'assistant-authored under runtime labeling rules; not an independent panel',
            })
    assert len(rows) == 100 and len({row['id'] for row in rows}) == 100
    for row in rows:
        assert (row['label'] != 'adjust') or row['adjustedAction']
    out = HERE / 'request-100.jsonl'
    out.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf-8')
    counts = {name: sum(1 for row in rows if row['label'] == name) for name in ('accept', 'adjust')}
    print('WROTE', out, len(rows), counts)


if __name__ == '__main__':
    main()
