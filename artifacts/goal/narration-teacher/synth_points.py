# -*- coding: utf-8 -*-
"""T23: program-constructed harbor points for teacher narration.
Each point fixes a structured event (actor, action, outcome, place, items) and
renders resultLines + factsText from it, so the requested answer is verifiable.
Dedupe by the rendered fragment text; no two points repeat a tuple."""
import argparse
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
RNG = random.Random(20261129)
LOCS = ['栈桥北端', '栈桥南端', '泵房', '值班室', '仓库', '闸门']
CHARS = ['周砚', '林鸥', '老鲁', '阿澈']
RING, ROPE, LADDER, KIT, BATTERY, LAMP, WRENCH, BUCKET, BAGS = (
    '救生圈', '绳子', '梯子', '药箱', '备用电池', '信号灯', '扳手', '水桶', '沙袋')
OTHER = {'周砚': ['林鸥', '老鲁', '阿澈'], '林鸥': ['周砚', '老鲁'],
         '老鲁': ['周砚', '林鸥'], '阿澈': ['周砚', '林鸥']}

ACTIONS = [
    ('抛救生圈', ['没有成功', '达到目的'], ['栈桥北端', '栈桥南端'], '救生圈'),
    ('拉绳', ['只完成一部分', '达到目的'], ['栈桥北端', '栈桥南端'], '绳子'),
    ('架梯子', ['没有成功', '达到目的'], ['栈桥北端', '栈桥南端'], '梯子'),
    ('搜索仓库', ['达到目的', '只完成一部分', '没有成功'], ['仓库'], '沙袋'),
    ('换电池', ['没有成功', '达到目的'], ['泵房'], '备用电池'),
    ('启动备用泵', ['没有成功', '达到目的'], ['泵房'], '扳手'),
    ('包扎伤口', ['只完成一部分', '达到目的'], ['值班室', '栈桥南端'], '药箱'),
    ('递信号灯', ['达到目的', '没有成功'], ['栈桥北端', '栈桥南端'], '信号灯'),
    ('堆沙袋', ['只完成一部分', '达到目的'], ['闸门'], '沙袋'),
    ('查看闸门', ['达到目的', '没有成功'], ['闸门'], '扳手'),
    ('呼喊同伴', ['达到目的', '没有成功'], ['栈桥北端', '栈桥南端', '闸门'], '绳子'),
    ('检查救生艇', ['达到目的', '只完成一部分'], ['栈桥南端'], '水桶'),
]
OUTCOME_TEXT = {'没有成功': '却没有成功', '只完成一部分': '只完成了一部分', '达到目的': ''}
CAUSE = {
    '抛救生圈': '绳子却缠在栏杆上', '拉绳': '对方抓住梯子却爬不上来',
    '架梯子': '梯脚陷进淤泥里', '搜索仓库': '只翻到半箱受潮的沙袋',
    '换电池': '接线柱已经锈死', '启动备用泵': '泵体只响了一声就停了',
    '包扎伤口': '绷带不够长', '递信号灯': '信号灯没有电',
    '堆沙袋': '缺口只堵住一半', '查看闸门': '闸门卡在导轨里',
    '呼喊同伴': '风把声音压回河面', '检查救生艇': '艇底还积着水',
}


ENV = {
    '栈桥北端': '探照灯照着水面，浮标在浪里一沉一浮',
    '栈桥南端': '系缆桩上还挂着半截湿绳，绳头滴着水',
    '泵房': '柴油机的震动传进门框，墙角的管道在响',
    '值班室': '窗玻璃上全是水雾，桌上的对讲机亮着红灯',
    '仓库': '门轴被风吹得直响，货架上的箱子歪了一角',
    '闸门': '闸门导轨上缠着水草，水面没过警示线',
}
ACTOR_DETAIL = ['雨衣还在滴水', '袖口沾着机油', '头发被雨水压在额前', '鞋底全是泥']
ITEM_DETAIL = ['表面有一层水汽', '旁边散着几颗生锈的螺丝', '把手被摸得发亮', '下面压着一块旧抹布']
ITEM_OK = ['已经用上，放在手边', '挪到了不碍事的位置', '交接时清点过一遍', '收进了工具箱']
OTHER_DETAIL = ['裤脚卷到膝盖，手里提着一只水桶', '肩上搭着毛巾，正低头拧手电',
                '外套披在肩上，时不时看一眼河面', '戴着手套，手指被水泡得发白']


def render(actor, action, outcome, loc, other, item, rng):
    cause = CAUSE[action] if outcome != '达到目的' else ''
    body = f"{action}{('，' + cause) if cause else ''}"
    result = f"{actor}：{body}。（{outcome}）"
    facts = [
        f"{actor}现在在{loc}，{rng.choice(ACTOR_DETAIL)}",
        f"{item}就在{loc}边上，{rng.choice(ITEM_OK if outcome == '达到目的' else ITEM_DETAIL)}",
        f"{other}也在{loc}，{rng.choice(OTHER_DETAIL)}",
        ENV[loc],
    ]
    return result, facts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--count', type=int, default=60)
    ap.add_argument('--seed', type=int, default=20261129)
    ap.add_argument('--append', action='store_true')
    args = ap.parse_args()
    global RNG
    RNG = random.Random(args.seed)
    existing = []
    if args.append and (HERE / 'synth-points.jsonl').exists():
        existing = [json.loads(line) for line in open(HERE / 'synth-points.jsonl', encoding='utf8')
                    if line.strip()]
    points, seen_tuples, seen_text = [], set(), set()
    for p in existing:
        seen_tuples.add((p['actor'], p['action'], p['outcome'], p['location'], p['other'], p['item']))
        seen_text.add(p['resultLines'][0] + p['factsText'])
    start_id = len(existing)
    tries = 0
    while len(points) < args.count and tries < 5000:
        tries += 1
        actor = RNG.choice(CHARS)
        action, outcomes, action_locs, item = RNG.choice(ACTIONS)
        outcome = RNG.choice(outcomes)
        loc = RNG.choice(action_locs)
        other = RNG.choice(OTHER[actor])
        key = (actor, action, outcome, loc, other, item)
        if key in seen_tuples:
            continue
        seen_tuples.add(key)
        result, facts = render(actor, action, outcome, loc, other, item, RNG)
        body = f"{action}"
        if CAUSE[action] and outcome != '达到目的':
            body = f"{action}，{CAUSE[action]}"
        player = f"玩家这回合让{actor}做的事：{actor}{body}"
        facts_text = '时间到了22:10，过去1分钟。' + '。'.join(facts) + '。'
        text = result + facts_text
        if text in seen_text:
            continue
        seen_text.add(text)
        points.append({
            'id': 'synth-harbor-t%03d' % (start_id + len(points) + 1),
            'synthetic': True, 'actor': actor, 'action': action, 'outcome': outcome,
            'location': loc, 'other': other, 'item': item,
            'playerLine': player, 'resultLines': [result], 'factsText': facts_text,
        })
    (HERE / 'synth-points.jsonl').write_text(
        ''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in existing + points), encoding='utf8')
    print(json.dumps({'points': len(points), 'tries': tries,
                      'outcomes': {o: sum(1 for p in points if p['outcome'] == o)
                                   for o in ('达到目的', '没有成功', '只完成一部分')},
                      'actors': {c: sum(1 for p in points if p['actor'] == c) for c in CHARS},
                      'locations': {l: sum(1 for p in points if p['location'] == l) for l in LOCS}},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
