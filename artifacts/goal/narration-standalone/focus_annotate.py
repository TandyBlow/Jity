# -*- coding: utf-8 -*-
"""N56/N57: annotated continuous samples for focus-conditioned generation.

Each turn separates three layers: what the player already knows (context, not
re-output), what is new this turn (settled results, reactions, finds), and
licensed literary expression (sensory/tone, no state change).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import focus_select  # noqa: E402

SRC = HERE.parent / 'narration-rules' / 'n27-turns20-fixed.json'
W2_POINTS = HERE.parent / 'cross-world' / 'points.jsonl'

SESSIONS = [
    ('A', ['s01-act-move', 's02-act-observe', 's03-act-talk', 's04-act-wait', 's05-act-inventory',
           's06-legal-failure', 's07-partial', 's08-joint-move']),
    ('B', ['g8-t1-look-lane', 'g8-t2-move-shed', 'g8-t3-talk-lin']),
]
# 世界 2 选点：p01–p03 连续，p07 为后段单点
WORLD2 = ['w2-p01-arrive', 'w2-p02-ask', 'w2-p03-take', 'w2-p07-tide']

PROSE = {
    's01-act-move': '黄黑绳已经放下，过了它就是演习区。器材棚的门开着。\n\n诺诺在巷子里，左臂缠着红色识别带，短枪枪口朝下。',
    's02-act-observe': '看清的是诺诺左臂上的红色识别带。',
    's03-act-talk': '没有人回答。远处枪声响了一阵，又停了。',
    's04-act-wait': '远处断断续续地传来枪声，倒也听不出过去了多久。',
    's05-act-inventory': '护目镜挂在胸前，镜片没有裂纹。肩上没有识别带。',
    's06-legal-failure': '路明非把红色电台递向阿豹。诺诺没有马上接，先看了看他。',
    's07-partial': '箱子在地面上蹭出一声闷响，只挪了一点。',
    's08-joint-move': '他沿器材棚外侧到了西回廊，在廊柱边停下。身后没有人跟上来。\n\n廊柱下坐着林亦舟。蓝色识别带沾着灰，左脚踝在鞋帮上方肿着，演习枪放在他右手够不到的地上。',
    'g8-t1-look-lane': '林亦舟还坐在廊柱下。他背后的第三根柱子脚下压着一条折断的蓝布带，断口散着。\n\n往钟楼去的石板是湿的。',
    'g8-t2-move-shed': '他朝器材棚走了几步，又停住。林亦舟正看着他。\n\n他也看回去。',
    'g8-t3-talk-lin': '林亦舟没有马上回答。\n\n他先看了看四周。',
    'w2-p01-arrive': '风里带着盐味。码头边有一座栈桥，桥头挂着一盏旧风灯。\n\n灯塔立在礁石滩上方，白漆剥落了几处。',
    'w2-p02-ask': '博林说：“海图在仓库西侧木柜的第二层。”',
    'w2-p03-take': '海图卷在一只布袋里，图角已经磨毛，礁石航线上留着旧墨痕，落款是十年前。\n\n柜里还有一盏风灯，玻璃罩裂了一道细缝，灯座里没有油。博林站在门口，没有阻拦。',
    'w2-p07-tide': '潮水漫过礁石滩的低处，石缝里只剩几处还露着。他退回栈桥，桥桩上留着一道湿痕。测绘包还挂在胸前，海图在包里。\n\n灯塔的灯亮着，光柱打在雾里。卡斯在桥头喊：“潮头到了，别走礁石！”',
}

ANNOTATION = {
    's01-act-move': {
        'type': 'move', 'focus': ['进入演习区', '诺诺首次出现'],
        'known': ['玩家沿墙根往器材棚走、留意门口'],
        'new': ['黄黑绳已放下，进入即演习区', '器材棚门开着', '诺诺：红色识别带、短枪朝下'],
        'literary': [],
        'omitted': ['赛区图、低墙、弹痕', '护目镜、背心、路线图'],
        'introduced': ['诺诺的外观与武器'],
    },
    's02-act-observe': {
        'type': 'observe', 'focus': ['看清识别带颜色'],
        'known': ['玩家停在原地看进出的人'],
        'new': ['看清诺诺左臂的红色识别带'],
        'literary': [],
        'omitted': ['诺诺的其他外观（已介绍）', '环境与装备'],
        'introduced': [],
    },
    's03-act-talk': {
        'type': 'ask', 'focus': ['问红蓝局势'],
        'known': ['玩家问红蓝两方活动区域'],
        'new': ['没有回答（无结算）'],
        'literary': ['远处枪声响了一阵又停'],
        'omitted': [],
        'introduced': [],
    },
    's04-act-wait': {
        'type': 'wait', 'focus': ['等待并估算时间'],
        'known': ['玩家在墙边等、听枪声间隔'],
        'new': ['估算失败'],
        'literary': ['枪声断断续续，听不出过去了多久'],
        'omitted': ['环境与装备'],
        'introduced': [],
    },
    's05-act-inventory': {
        'type': 'check', 'focus': ['核对随身装备'],
        'known': ['玩家检查护目镜、识别带、胸袋弹匣'],
        'new': ['护目镜在胸前、镜片无裂纹', '肩上没有识别带'],
        'literary': [],
        'omitted': ['弹匣（无结算证据）', '背心属性', '路线图'],
        'introduced': [],
    },
    's06-legal-failure': {
        'type': 'use', 'focus': ['向阿豹递交电台失败'],
        'known': ['玩家把电台递给阿豹转交裁判'],
        'new': ['诺诺没有马上接、先看了看他（只完成一部分）'],
        'literary': [],
        'omitted': ['阿豹的反应（无结算）', '转交目的'],
        'introduced': [],
    },
    's07-partial': {
        'type': 'use', 'focus': ['推器材箱'],
        'known': ['玩家把箱子推到门口'],
        'new': ['箱子很沉，只挪动一点（部分完成）'],
        'literary': ['箱子在地上蹭出闷响'],
        'omitted': [],
        'introduced': [],
    },
    's08-joint-move': {
        'type': 'move', 'focus': ['同行未成', '到达西回廊', '林亦舟首次出现'],
        'known': ['玩家提议一起走、两人沿外侧走'],
        'new': ['路明非从服务巷走到西回廊', '同行的人没有跟上来（无位移结算）', '林亦舟：识别带沾灰、脚踝肿、枪在够不到的地上'],
        'literary': [],
        'omitted': ['廊柱与石栏描述', '去向标记'],
        'introduced': ['林亦舟的外观与伤情'],
    },
    'g8-t1-look-lane': {
        'type': 'observe', 'focus': ['折断的蓝布带', '湿石板'],
        'known': ['玩家看规则牌、打量巷口与器材棚', '林亦舟与他的伤已在 A8 介绍'],
        'new': ['断带压在第三根廊柱脚下、断口散开', '去钟楼的石板湿滑'],
        'literary': [],
        'omitted': ['规则牌内容（无结算）', '林亦舟的伤情（已介绍，不重复）', '自身装备'],
        'introduced': ['断带', '湿石板'],
    },
    'g8-t2-move-shed': {
        'type': 'move', 'focus': ['去器材棚未成', '互相观察'],
        'known': ['玩家意图进器材棚'],
        'new': ['移动没有实现（位置未变）', '林亦舟观察路明非、路明非观察林亦舟'],
        'literary': ['朝器材棚走了几步又停住（未成移动的呈现）'],
        'omitted': ['器材棚内部、领用台后（未到达）'],
        'introduced': [],
    },
    'g8-t3-talk-lin': {
        'type': 'ask', 'focus': ['问伤与断带', '对方没有回答'],
        'known': ['玩家蹲下问脚踝与断带'],
        'new': ['林亦舟没有马上回答，先看周围'],
        'literary': [],
        'omitted': ['回答内容（没有）', '解释（未结算）'],
        'introduced': [],
    },
    'w2-p01-arrive': {
        'type': 'move', 'focus': ['看清栈桥与灯塔的位置'],
        'known': ['玩家走上北码头'],
        'new': ['栈桥与桥头风灯', '灯塔在礁石滩上方、白漆剥落'],
        'literary': ['风里带着盐味'],
        'omitted': ['湿石板、盐渍（盐味另写）、卷帘门、退潮线', '主角装束', '卡斯'],
        'introduced': ['栈桥与灯塔'],
    },
    'w2-p02-ask': {
        'type': 'ask', 'focus': ['海图位置'],
        'known': ['玩家向博林打听海图'],
        'new': ['博林说明：仓库西侧木柜第二层'],
        'literary': [],
        'omitted': ['博林衣着、木柜渔具、主角的包、卡斯经过'],
        'introduced': [],
    },
    'w2-p03-take': {
        'type': 'use', 'focus': ['取海图', '看风灯'],
        'known': ['玩家打开木柜取图、看风灯'],
        'new': ['海图：布袋、图角磨毛、旧墨痕、十年前落款', '风灯：玻璃裂缝、灯座无油', '博林没有阻拦'],
        'literary': [],
        'omitted': ['布袋细节', '灯芯'],
        'introduced': ['海图的来历线索', '风灯的可用性'],
    },
    'w2-p07-tide': {
        'type': 'move', 'focus': ['涨潮前退回栈桥', '卡斯的警告'],
        'known': ['玩家从礁石滩退回栈桥'],
        'new': ['潮水漫过低处、石缝只剩几处', '桥桩上有湿痕', '测绘包与海图仍在', '灯塔亮着、光柱在雾里', '卡斯喊：潮头到了，别走礁石'],
        'literary': [],
        'omitted': ['温婆婆与渔网（不在本点）'],
        'introduced': ['潮水的速度', '灯塔夜灯'],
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
    out = {'source': [SRC.name, W2_POINTS.name], 'sessions': []}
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
                'known': meta['known'], 'new': meta['new'],
                'literary': meta['literary'],
                'omitted': meta['omitted'], 'introduced': meta['introduced'],
            })
        out['sessions'].append({'session': name, 'turns': turns})
    world2 = {p['id']: p for p in (json.loads(line) for line in open(W2_POINTS, encoding='utf8') if line.strip())}
    turns = []
    for index, pid in enumerate(WORLD2, 1):
        point, meta = world2[pid], ANNOTATION[pid]
        turns.append({
            'turn': index, 'id': pid, 'action': point['playerLine'].split('：', 1)[-1],
            'type': meta['type'], 'focus': meta['focus'],
            'facts': [s.strip() for s in point['factsText'].split('。') if s.strip()],
            'results': point['resultLines'],
            'retrieved': [], 'skipped': 0,
            'prose': PROSE[pid],
            'known': meta['known'], 'new': meta['new'],
            'literary': meta['literary'],
            'omitted': meta['omitted'], 'introduced': meta['introduced'],
        })
    out['sessions'].append({'session': 'C', 'note': '世界 2 选点：p01–p03 连续，p07 后段单点；N55 检索器未适配', 'turns': turns})
    (HERE / 'focus-annotation.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    for session in out['sessions']:
        for turn in session['turns']:
            print(session['session'], turn['turn'], turn['id'], turn['type'],
                  f"facts={len(turn['facts'])} retrieved={len(turn['retrieved'])} "
                  f"skipped={turn['skipped']} prose={len(turn['prose'])}")


if __name__ == '__main__':
    main()
