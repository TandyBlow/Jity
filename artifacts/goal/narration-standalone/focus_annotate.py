# -*- coding: utf-8 -*-
"""N56: annotated continuous samples for focus-conditioned generation.

Joins hand-written prose for two continuous sessions with the settled facts
and the N55 rule selection, so a generator can be trained/evaluated on
(action + focus facts + introduced set) -> prose.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import focus_select  # noqa: E402

SRC = HERE.parent / 'narration-rules' / 'n27-turns20-fixed.json'

SESSIONS = [
    ('A', ['s01-act-move', 's02-act-observe', 's03-act-talk', 's04-act-wait', 's05-act-inventory',
           's06-legal-failure', 's07-partial', 's08-joint-move']),
    ('B', ['g8-t1-look-lane', 'g8-t2-move-shed', 'g8-t3-talk-lin']),
]

PROSE = {
    's01-act-move': '路明非沿着服务巷的右墙往里走。黄黑绳已经放下，过了它就是演习区。器材棚的门开着，他留意着门口。诺诺在巷子里，左臂缠着红色识别带，短枪枪口朝下。',
    's02-act-observe': '他站住，看器材棚门口进出的人。诺诺左臂的红色识别带，是他唯一看清的颜色。',
    's03-act-talk': '他问门口的人，红蓝两方现在各在哪些区域活动。',
    's04-act-wait': '他退到墙边等，听远处枪声的间隔，想估出时间。没能估准。',
    's05-act-inventory': '他低头摸了一遍护目镜、识别带和胸袋里的弹匣。都在。',
    's06-legal-failure': '路明非从领用台上拿起红色电台，递过去。诺诺没有马上接，先看了看他。',
    's07-partial': '路明非把脚边的器材箱往门口推。箱子很沉，只挪动了一点。',
    's08-joint-move': '路明非对门口的人说，一起走。他沿器材棚外侧往西回廊去，在廊柱边停下。廊柱下坐着林亦舟，蓝色识别带沾着灰，左脚踝在鞋帮上方肿着，演习枪放在他右手够不到的地上。',
    'g8-t1-look-lane': '路明非停在墙边，把演习规则牌上的字看了一遍，再抬头看巷口和器材棚的方向。廊柱下坐着林亦舟。蓝色识别带沾着灰，左脚踝在鞋帮上方肿起来，演习枪放在他右手够不到的地上。他背后的第三根柱子脚下压着一条折断的蓝布带，断口散着。往钟楼去的石板是湿的。',
    'g8-t2-move-shed': '林亦舟靠着柱子，正看着他。他也看回去。',
    'g8-t3-talk-lin': '路明非蹲到林亦舟旁边，问他脚踝怎么样，那条蓝布带是在哪儿弄断的。林亦舟没马上回答，先看了看周围。',
}

ANNOTATION = {
    's01-act-move': {
        'type': 'move', 'focus': ['进入演习区', '诺诺首次出现'],
        'used': ['行动：沿右墙往里走', '黄黑绳已放下，进入即演习区', '器材棚门开着', '诺诺：红色识别带、短枪朝下'],
        'omitted': ['赛区图、低墙、弹痕（与进入无关）', '护目镜、背心、路线图（未检查）'],
        'introduced': ['诺诺的外观与武器'],
    },
    's02-act-observe': {
        'type': 'observe', 'focus': ['清点识别带颜色'],
        'used': ['行动：站住看门口的人', '结算：看清诺诺的红色识别带'],
        'omitted': ['诺诺外貌细节（已介绍）', '环境与装备（无变化）'],
        'introduced': [],
    },
    's03-act-talk': {
        'type': 'ask', 'focus': ['问红蓝局势'],
        'used': ['行动：问各区域活动'],
        'omitted': ['回答内容（无结算）'],
        'introduced': [],
    },
    's04-act-wait': {
        'type': 'wait', 'focus': ['等待并估算时间'],
        'used': ['行动：墙边等待、听枪声间隔', '结算：估算失败'],
        'omitted': ['环境与装备（无变化）'],
        'introduced': [],
    },
    's05-act-inventory': {
        'type': 'check', 'focus': ['检查随身装备'],
        'used': ['行动：检查护目镜、识别带、弹匣', '物品事实：都在'],
        'omitted': ['物品属性长句（只写“都在”）'],
        'introduced': [],
    },
    's06-legal-failure': {
        'type': 'use', 'focus': ['递出电台', '对方没有接'],
        'used': ['行动：拿起红色电台递出', '结算：诺诺没有马上接、先看了看他'],
        'omitted': ['阿豹（未在结算中成立）', '转交裁判的目的（意图，未结算）'],
        'introduced': [],
    },
    's07-partial': {
        'type': 'use', 'focus': ['推器材箱'],
        'used': ['行动：把器材箱往门口推', '结算：很沉，只挪动一点'],
        'omitted': ['环境与装备（无变化）'],
        'introduced': [],
    },
    's08-joint-move': {
        'type': 'move', 'focus': ['同行提议', '到达西回廊', '林亦舟首次出现'],
        'used': ['行动：对门口的人说一起走', '结算：从西侧服务巷走到西回廊', '林亦舟整句'],
        'omitted': ['同行者是否跟上（无位移结算）', '去向传输标记（永不写）', '廊柱与石栏描述'],
        'introduced': ['林亦舟的外观与伤情'],
    },
    'g8-t1-look-lane': {
        'type': 'observe', 'focus': ['规则牌', '林亦舟的伤与断带'],
        'used': ['行动：看规则牌、看巷口与器材棚方向', '林亦舟：识别带沾灰、脚踝肿、枪在右手够不到的地上、背靠第三根廊柱', '断带压柱脚、断口散开', '钟楼方向石板湿'],
        'omitted': ['规则牌内容（无结算）', '廊柱与石栏描述（已在西回廊）', '自身装备'],
        'introduced': ['林亦舟的伤情与武器位置', '第三根廊柱下的断带', '去钟楼的湿石板'],
    },
    'g8-t2-move-shed': {
        'type': 'move', 'focus': ['去器材棚未成', '互相观察'],
        'used': ['结算：林亦舟观察路明非、路明非观察林亦舟'],
        'omitted': ['器材棚内部与领用台后（无位移结算）', '原话里的“进门”（未结算）'],
        'introduced': [],
    },
    'g8-t3-talk-lin': {
        'type': 'ask', 'focus': ['问伤与断带来历'],
        'used': ['行动：蹲下问脚踝与断带', '结算：林亦舟没有立刻回答，先看周围'],
        'omitted': ['回答内容（没有）', '伤情与断带的解释（未结算）'],
        'introduced': [],
    },
}


def facts_of(turn):
    for part in (turn.get('product') or {}).get('pointPrompts') or []:
        prompt = part.get('prompt') or ''
        if '事实：' in prompt:
            return prompt.split('事实：\n')[-1].split('\n正文：')[0]
    return ''


def main():
    doc = json.load(open(SRC, encoding='utf8'))
    by_id = {turn['id']: turn for turn in doc['turns']}
    out = {'source': SRC.name, 'sessions': []}
    for name, ids in SESSIONS:
        introduced, turns = set(), []
        for index, tid in enumerate(ids, 1):
            turn = by_id[tid]
            facts = facts_of(turn)
            ttype = focus_select.turn_type(turn.get('input') or '', facts)
            retrieved, skipped = focus_select.select(facts, ttype, introduced)
            meta = ANNOTATION[tid]
            turns.append({
                'turn': index, 'id': tid, 'action': turn['input'],
                'type': meta['type'], 'focus': meta['focus'],
                'facts': [s.strip() for s in facts.split('。') if s.strip()],
                'retrieved': retrieved, 'skipped': skipped,
                'prose': PROSE[tid],
                'used': meta['used'], 'omitted': meta['omitted'],
                'introduced': meta['introduced'],
            })
        out['sessions'].append({'session': name, 'turns': turns})
    (HERE / 'focus-annotation.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    for session in out['sessions']:
        for turn in session['turns']:
            print(session['session'], turn['turn'], turn['id'], turn['type'],
                  f"facts={len(turn['facts'])} retrieved={len(turn['retrieved'])} "
                  f"skipped={turn['skipped']} prose={len(turn['prose'])}")


if __name__ == '__main__':
    main()
