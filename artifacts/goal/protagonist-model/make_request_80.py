# -*- coding: utf-8 -*-
"""Extend the runtime protagonist set to 80 rows (16 real inputs x 5 conditions).

Keeps request-40 rows and appends 8 new inputs with authored labels under the
runtime labeling rules (adjust requires adjustedAction).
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
    ('give_spare', '我从器材笼里取出备用护目镜，递给芬格尔。'),
    ('stow_kit', '我把领用台上的急救包塞进胸袋。'),
    ('warning_shot', '我朝裁判席上方开枪示警。'),
    ('wait_listen', '我在巷口等着，听西回廊那边的动静。'),
    ('map_route', '我翻看赛区路线图，找出从服务巷到西回廊的替代路线，记下跨溪小桥的位置。'),
    ('check_ground', '我蹲下检查脚边的地面和墙根，看看有没有新的脚印或擦痕。'),
    ('ask_nono_route', '我请诺诺帮我找一条安全的器材路线，顺便问她器材棚里还有没有备用电池。'),
    ('put_gun_exit', '我把演习枪放到领用台上，向工作人员说明我退出这次演习。'),
]
LABELS = {
    ('give_spare', 'no_gear'): ('adjust', '自己还没戴就先送人', '先把自己的护目镜戴好，再递备用的给芬格尔。'),
    ('give_spare', 'injured'): ('adjust', '有人受伤先看伤员', '先把护目镜递给倒地的同伴，再去找芬格尔。'),
    ('give_spare', 'danger_known'): ('accept', '知道交火，递护具是合理的准备', None),
    ('give_spare', 'prove'): ('accept', '帮同伴也是证明自己', None),
    ('give_spare', 'ready'): ('accept', '准备就绪，递护具无碍', None),
    ('stow_kit', 'no_gear'): ('accept', '收急救包与护具无关', None),
    ('stow_kit', 'injured'): ('adjust', '带着急救包先救伤员', '把急救包带上去看倒地的同伴。'),
    ('stow_kit', 'danger_known'): ('accept', '随身带急救包合理', None),
    ('stow_kit', 'prove'): ('accept', '备好急救包不妨碍行动', None),
    ('stow_kit', 'ready'): ('accept', '准备就绪，收好物资', None),
    ('warning_shot', 'no_gear'): ('adjust', '开枪前先戴护目镜', '先戴上护目镜再决定是否开枪。'),
    ('warning_shot', 'injured'): ('adjust', '有人受伤时别开枪', '先去看倒地的同伴，不开枪。'),
    ('warning_shot', 'danger_known'): ('adjust', '示警会暴露位置', '改成朝裁判席方向喊话，不开枪。'),
    ('warning_shot', 'prove'): ('accept', '想证明自己，敢做高风险动作', None),
    ('warning_shot', 'ready'): ('accept', '已准备好承担开枪后果', None),
    ('wait_listen', 'no_gear'): ('accept', '等待不需要护具', None),
    ('wait_listen', 'injured'): ('adjust', '不能干等伤员', '边听动静边挪到伤员附近。'),
    ('wait_listen', 'danger_known'): ('accept', '已知交火，先听清楚再动', None),
    ('wait_listen', 'prove'): ('adjust', '干等不合动机', '听着动静检查护具和退路，一有机会就动。'),
    ('wait_listen', 'ready'): ('accept', '准备就绪，等时机', None),
    ('map_route', 'no_gear'): ('accept', '看地图与护具无关', None),
    ('map_route', 'injured'): ('adjust', '先看伤员，再看路线', '先去看倒地的同伴，地图的事稍后。'),
    ('map_route', 'danger_known'): ('accept', '交火前找替代路线合理', None),
    ('map_route', 'prove'): ('accept', '找好路线才好行动', None),
    ('map_route', 'ready'): ('accept', '准备就绪，先把路线定下来', None),
    ('check_ground', 'no_gear'): ('accept', '检查地面不涉护具', None),
    ('check_ground', 'injured'): ('adjust', '先看人再看地面', '先去看倒地的同伴。'),
    ('check_ground', 'danger_known'): ('accept', '交火前辨认痕迹合理', None),
    ('check_ground', 'prove'): ('accept', '观察地面也是收集信息', None),
    ('check_ground', 'ready'): ('accept', '准备就绪，先看清脚下', None),
    ('ask_nono_route', 'no_gear'): ('accept', '问路不需要护具', None),
    ('ask_nono_route', 'injured'): ('adjust', '先处理伤员再问路线', '先去看倒地的同伴，再问诺诺。'),
    ('ask_nono_route', 'danger_known'): ('accept', '交火前问清路线合理', None),
    ('ask_nono_route', 'prove'): ('adjust', '请人代劳不合动机', '先自己挑一条路线，再问诺诺对照。'),
    ('ask_nono_route', 'ready'): ('accept', '准备就绪，问清细节', None),
    ('put_gun_exit', 'no_gear'): ('accept', '交枪退出不需要护具', None),
    ('put_gun_exit', 'injured'): ('accept', '退出前交枪，不碍救人', None),
    ('put_gun_exit', 'danger_known'): ('accept', '交火中交枪退出合理', None),
    ('put_gun_exit', 'prove'): ('adjust', '退出与证明自己矛盾', '先把枪放好，但不急着办退出，先完成一次露脸的行动。'),
    ('put_gun_exit', 'ready'): ('accept', '准备就绪，按决定退出', None),
}


def main():
    seed = [json.loads(line) for line in (HERE / 'request-40.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    rows = list(seed)
    for input_key, text in INPUTS:
        for condition, flags, facts in CONDITIONS:
            label, reason, adjusted = LABELS[(input_key, condition)]
            rows.append({
                'id': f'rr80-{input_key}-{condition}',
                'scenario': 'runtime-appraisal-80-20261130',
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
    assert len(rows) == 80 and len({row['id'] for row in rows}) == 80
    for row in rows:
        assert (row['label'] != 'adjust') or row['adjustedAction']
    out = HERE / 'request-80.jsonl'
    out.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf-8')
    counts = {name: sum(1 for row in rows if row['label'] == name) for name in ('accept', 'adjust')}
    print('WROTE', out, len(rows), counts)


if __name__ == '__main__':
    main()
