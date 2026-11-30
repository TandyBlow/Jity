# -*- coding: utf-8 -*-
"""NPC action-generation seed (S47 behaviorGenerator input -> ordered proposals).

Inputs are assembled from the static dragon world (real ids, rooms, tasks,
personality, sanity, held items); recentEvents are authored variants. Proposals
are assistant-authored, 2-3 per row, in model order with a one-line rationale.
Run with `check` to re-validate an existing rows.jsonl.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'
ACTORS = ('nono', 'fingel', 'qin', 'lin', 'tang')
EVENTS = {
    ('nono', 'base'): [],
    ('nono', 'lu-ask'): ['路明非在服务巷里问诺诺，红蓝两方现在各占哪些地方。'],
    ('nono', 'noise'): ['西回廊方向有人喊了一声，接着传来急促的脚步。', '巷口的黄黑绳轻轻晃了一下。'],
    ('fingel', 'base'): [],
    ('fingel', 'lu-tunnel'): ['路明非走进器材棚，问谁认得去地下检修通道的路。'],
    ('fingel', 'rattle'): ['器材棚门外有人跑过，笼门的挂锁被碰得叮当响。'],
    ('qin', 'base'): [],
    ('qin', 'sprain'): ['西回廊有人托话过来，说林亦舟的脚踝是真扭伤，需要担架。'],
    ('qin', 'ladder'): ['一个红方队员来问折叠梯能不能借去架到护栏外。'],
    ('lin', 'base'): [],
    ('lin', 'steps'): ['廊柱另一头传来脚步声，有人正朝西回廊走来。'],
    ('lin', 'gunfire'): ['庭院方向的枪声突然密了起来。'],
    ('tang', 'base'): [],
    ('tang', 'whistle'): ['红方集结点传来两声短哨，像是在催掩护。'],
    ('tang', 'wounded'): ['庭院南端有人拖着一名伤员往白线方向挪。'],
}

# 变体场景里在场但与初始房间不同的人（事件已把他带进来）
EXTRA_VISIBLE = {('fingel', 'lu-tunnel'): ['lu']}

# 每条提案服务的 pending 任务（None = 不服务具体任务）
TASK_LINKS = {
    ('nono', 'base'): ['task_nono_battery', 'task_nono_lu', None],
    ('nono', 'lu-ask'): ['task_nono_lu', 'task_nono_lu', None],
    ('nono', 'noise'): ['task_nono_squad', 'task_nono_wounded', 'task_nono_battery'],
    ('fingel', 'base'): ['task_fingel_camera', 'task_fingel_camera', 'task_fingel_deal'],
    ('fingel', 'lu-tunnel'): ['task_fingel_map', 'task_fingel_map', 'task_fingel_deal'],
    ('fingel', 'rattle'): ['task_fingel_soup', None, None],
    ('qin', 'base'): ['task_qin_gear', 'task_qin_gear', 'task_qin_battery'],
    ('qin', 'sprain'): ['task_qin_stretcher', 'task_qin_stretcher', 'task_qin_stretcher'],
    ('qin', 'ladder'): ['task_qin_ladder', 'task_qin_ladder'],
    ('lin', 'base'): ['task_lin_sent', 'task_lin_leave', 'task_lin_safe'],
    ('lin', 'steps'): ['task_lin_call', 'task_lin_sent'],
    ('lin', 'gunfire'): [None, None],
    ('tang', 'base'): ['task_tang_ammo', 'task_tang_report', 'task_tang_push'],
    ('tang', 'whistle'): ['task_tang_push', 'task_tang_report'],
    ('tang', 'wounded'): ['task_tang_pause', 'task_tang_fallback'],
}

# (text, verb, category, ids, planStage, rationale)
PROPOSALS = {
    ('nono', 'base'): [
        ('诺诺翻过故障短讯机，抠开后盖看电池触点', '检查', 'use', {'objectId': 'radio_nono'}, 'confirm', '先确认联络工具还能不能修'),
        ('诺诺侧过身问路明非愿不愿意替红方做一次旗台掩护', '询问', 'communicate', {'targetId': 'lu'}, 'coordinate', '当面确认他的参赛意愿，而不是把他当诱饵'),
        ('诺诺走到巷口听庭院方向的枪声', '观察', 'observe', {'locationId': 'lane'}, 'confirm', '动手前先判断枪线在哪'),
    ],
    ('nono', 'lu-ask'): [
        ('诺诺抬手点了点钟楼和东西回廊的方向', '说明', 'communicate', {'targetId': 'lu'}, 'confirm', '先回答问题，再谈条件'),
        ('诺诺低声提醒路明非别走到两方枪线中间', '提醒', 'communicate', {'targetId': 'lu'}, 'coordinate', '把安全路线说清楚'),
        ('诺诺把短讯机塞回腰间，转头看向西回廊', '观察', 'observe', {'objectId': 'radio_nono'}, 'hold', '等他的答复，同时留意伤员方向'),
    ],
    ('nono', 'noise'): [
        ('诺诺压低声音让路明非留在墙边', '示意', 'communicate', {'targetId': 'lu'}, 'coordinate', '先保住身边的人'),
        ('诺诺贴着墙往西回廊方向挪几步，探头看有没有伤员', '查看', 'observe', {'locationId': 'west_arcade'}, 'approach', '声响可能意味着有人受伤'),
        ('诺诺拿起短讯机调到红方频道，等一个回话', '呼叫', 'communicate', {'objectId': 'radio_nono'}, 'coordinate', '恢复联络要趁现在试'),
    ],
    ('fingel', 'base'): [
        ('芬格尔端起相机，对着领用台试了一次快门', '试拍', 'observe', {'objectId': 'camera'}, 'confirm', '先确认相机还能不能用'),
        ('芬格尔拧开相机电池仓，把备用电池推进卡槽', '换电池', 'use', {'objectId': 'camera_battery'}, 'support', '电量是拍照的前提'),
        ('芬格尔凑到秦越旁边，问器材笼今天借出过什么', '打听', 'communicate', {'targetId': 'qin'}, 'coordinate', '情报可以拿去换拍摄机会'),
    ],
    ('fingel', 'lu-tunnel'): [
        ('芬格尔把相机挂回脖子上，指向器材棚后墙的检修门', '指路', 'communicate', {'targetId': 'lu', 'locationId': 'hatch'}, 'coordinate', '先给出可验证的路线'),
        ('芬格尔提醒路明非，检修门被人从里侧闩上了', '提醒', 'communicate', {'targetId': 'lu'}, 'confirm', '别让人白跑一趟'),
        ('芬格尔提出用这条路线换一次随行拍摄', '交换', 'communicate', {'targetId': 'lu'}, 'delegate', '情报要换到自己想要的东西'),
    ],
    ('fingel', 'rattle'): [
        ('芬格尔把饭票夹塞进内侧口袋，按住不动', '藏', 'hide', {'objectId': 'meal_tickets'}, 'hold', '先保住自己的补给'),
        ('芬格尔探头看笼门的挂锁还扣着没有', '查看', 'observe', {'objectId': 'cage_lock'}, 'confirm', '分清是风还是有人动锁'),
        ('芬格尔问秦越要不要先把笼门锁上', '询问', 'communicate', {'targetId': 'qin'}, 'coordinate', '锁归器材员管，不越权'),
    ],
    ('qin', 'base'): [
        ('秦越把领用簿摊在领用台上，逐条核对刚发出去的器材', '核对', 'other', {'objectId': 'checkout_book'}, 'confirm', '发放要能追溯'),
        ('秦越拎起笼门的挂锁看了看，把钥匙收回口袋', '检查', 'observe', {'objectId': 'cage_lock'}, 'confirm', '锁和钥匙都不能离手'),
        ('秦越问芬格尔电池是不是从器材笼里领的', '询问', 'communicate', {'targetId': 'fingel'}, 'confirm', '电池型号容易拿错'),
    ],
    ('qin', 'sprain'): [
        ('秦越掏出钥匙打开器材笼，把担架搬到领用台前面', '取担架', 'assist', {'objectId': 'stretcher'}, 'support', '真扭伤才开笼，这是他的条件'),
        ('秦越问托话的人谁来抬担架，要登记名字', '登记', 'communicate', {}, 'coordinate', '搬运者要留记录'),
        ('秦越把开笼时间和领用人记在领用簿上', '记录', 'other', {'objectId': 'checkout_book'}, 'confirm', '事后能核回'),
    ],
    ('qin', 'ladder'): [
        ('秦越问来人要把折叠梯架到哪儿、干什么用', '询问', 'communicate', {}, 'confirm', '先问清用途再决定放不放'),
        ('秦越说明护栏外不能架梯，指了指白线内的器材位置', '说明', 'communicate', {'objectId': 'ladder'}, 'confirm', '规则要当场讲清，不留模糊'),
    ],
    ('lin', 'base'): [
        ('林亦舟把短讯机举到耳边又放下，确认还有没有信号', '测试', 'use', {'objectId': 'lin_radio'}, 'confirm', '联络是脱困的关键'),
        ('林亦舟扶着廊柱挪半步，试着把重心放到左脚', '试探', 'other', {}, 'hold', '先弄清脚踝还能不能承重'),
        ('林亦舟把演习枪往墙根推了推，让开过道', '挪开', 'use', {'objectId': 'lin_gun'}, 'support', '枪不能挡在搬运路线上'),
    ],
    ('lin', 'steps'): [
        ('林亦舟朝脚步声的方向喊，说明自己是真扭了脚', '呼救', 'communicate', {}, 'coordinate', '先把不是演习伤说清楚'),
        ('林亦舟举起短讯机，请来人帮忙发一条求助', '求助', 'communicate', {'objectId': 'lin_radio'}, 'delegate', '自己发不出去就请人代发'),
    ],
    ('lin', 'gunfire'): [
        ('林亦舟缩到廊柱背面，把头压低', '隐蔽', 'hide', {}, 'hold', '枪声密时先保命'),
        ('林亦舟把短讯机压在身侧，等枪声稀一点再呼救', '等待', 'wait', {'objectId': 'lin_radio'}, 'hold', '现在喊话会被枪声盖住'),
    ],
    ('tang', 'base'): [
        ('唐骁退到石花槽后面，卸下空弹匣换上满弹匣', '换弹匣', 'use', {'objectId': 'tang_magazine'}, 'support', '探身前先把枪备好'),
        ('唐骁贴着长椅边缘探头，数钟楼正门进出的人', '观察', 'observe', {'objectId': 'bench_cover'}, 'confirm', '掩护要靠确认过的位置'),
        ('唐骁朝红方集结点方向打一个短促的手势', '示意', 'communicate', {}, 'coordinate', '让同队知道自己在位'),
    ],
    ('tang', 'whistle'): [
        ('唐骁从长椅侧面探身，朝钟楼正门打出一串短点射', '掩护射击', 'guard', {}, 'support', '同队在催，掩护要接上'),
        ('唐骁缩回长椅后面，报出刚确认的窗口位置', '报告', 'communicate', {}, 'coordinate', '只报看见的，不报猜的'),
    ],
    ('tang', 'wounded'): [
        ('唐骁把枪口压向地面，朝南端喊了一声停火', '停火', 'communicate', {}, 'support', '伤员过路先停火'),
        ('唐骁贴着花槽挪到能看见白线的位置', '移动', 'move', {'objectId': 'flower_box'}, 'approach', '确认伤员走出了自己的射界'),
    ],
}

PUNCT = re.compile(r'[\s，。；：、！？…—,.;:!?“”‘’"\'（）()《》]')


def skeleton(text):
    return PUNCT.sub('', text)


def longest_common(a, b):
    best = 0
    prev = [0] * (len(b) + 1)
    for ch in a:
        cur = [0] * (len(b) + 1)
        for j, bc in enumerate(b):
            if ch == bc:
                cur[j + 1] = prev[j] + 1
                best = max(best, cur[j + 1])
        prev = cur
    return best


def resolve_room(world, node):
    seen = set()
    while node not in world['locations']:
        if node in seen:
            return node
        seen.add(node)
        entity = world['characters'].get(node) or world['items'].get(node)
        if not entity:
            return node
        node = entity['position']['containerId']
    return node


def build_rows():
    world = json.load(open(WORLD, encoding='utf-8'))
    rooms = {cid: resolve_room(world, cid) for cid in world['characters']}
    rows = []
    for actor in ACTORS:
        room = rooms[actor]
        visible = sorted(
            ({'id': cid, 'name': world['initial']['characters'][cid]['name']}
             for cid in world['characters']
             if cid != actor and rooms[cid] == room),
            key=lambda row: row['id'])
        items = sorted(
            ({'id': iid, 'name': world['initial']['items'][iid]['name']}
             for iid in world['items']
             if resolve_room(world, iid) == room),
            key=lambda row: row['id'])
        held = sorted(
            ({'id': iid, 'name': world['initial']['items'][iid]['name']}
             for iid in world['items']
             if world['items'][iid]['position']['containerId'] == actor),
            key=lambda row: row['id'])
        for variant, events in [(key[1], value) for key, value in EVENTS.items() if key[0] == actor]:
            visible_variant = visible + [
                {'id': extra, 'name': world['initial']['characters'][extra]['name']}
                for extra in EXTRA_VISIBLE.get((actor, variant), [])]
            proposals = []
            links = TASK_LINKS[(actor, variant)]
            for index, (text, verb, category, ids, stage, rationale) in enumerate(PROPOSALS[(actor, variant)]):
                link = links[index] if index < len(links) else None
                proposals.append({'text': text, 'verb': verb, 'category': category,
                                  **ids, **({'taskId': link} if link else {}),
                                  'planStage': stage, 'rationale': rationale})
            rows.append({
                'id': f'npcg-{actor}-{variant}',
                'world': 'dragon',
                'split': 'seed',
                'input': {
                    'actorId': actor,
                    'actorName': world['initial']['characters'][actor]['name'],
                    'personality': [world['initial']['characters'][actor]['initialPersonality']],
                    'sanity': world['characters'][actor]['sanity'],
                    'tasks': [{'id': task['id'], 'goal': task['goal'], 'status': task['status']}
                              for task in world['characters'][actor]['tasks'].values()],
                    'visible': sorted(visible_variant, key=lambda row: row['id']),
                    'items': items,
                    'held': held,
                    'recentEvents': events,
                    'history': [],
                },
                'proposals': proposals,
            })
    return world, rows


DIRECTED = re.compile(r'(说|问|喊|叫|告诉|提醒|回答|解释|递给|交给|递|交|推|拉|拽|扶|抱|救|找|攻击|威胁|拦|挡|追|冲|打|踢)')


def world_goals(world):
    return [task['goal'] for character in world['characters'].values()
            for task in character['tasks'].values()]


def world_names(world):
    return {cid: world['initial']['characters'][cid]['name'] for cid in world['characters']}


def proposal_issues(world, row, proposal, goals, names):
    """Runtime-approximate validity of one proposal for one row's scene."""
    issues = []
    text = proposal['text']
    if not text.strip() or len(text) > 80:
        issues.append('bad length')
    if '我' in text:
        issues.append(f'first person: {text}')
    if proposal.get('targetId') and proposal['targetId'] not in world['characters']:
        issues.append(f"bad targetId {proposal['targetId']}")
    if proposal.get('objectId') and proposal['objectId'] not in world['items']:
        issues.append(f"bad objectId {proposal['objectId']}")
    if proposal.get('locationId') and proposal['locationId'] not in world['locations']:
        issues.append(f"bad locationId {proposal['locationId']}")
    visible_ids = {entry['id'] for entry in row['input']['visible']}
    for cid, name in names.items():
        if cid == row['input']['actorId'] or cid in visible_ids or name not in text:
            continue
        index = text.find(name)
        window = text[max(0, index - 5):index + len(name) + 5]
        if DIRECTED.search(window):
            issues.append(f'absent interaction {name}: {text}')
    for goal in goals:
        shared = longest_common(skeleton(text), skeleton(goal))
        if shared >= 8:
            issues.append(f'goal copy {shared}: {text}')
            break
    return issues


def validate(world, rows):
    problems = []
    goals = world_goals(world)
    names = world_names(world)
    for row in rows:
        for proposal in row['proposals']:
            problems.extend((row['id'], issue) for issue in proposal_issues(world, row, proposal, goals, names))
        if not (2 <= len(row['proposals']) <= 4):
            problems.append((row['id'], 'proposal count'))
    return problems


def main():
    world, rows = build_rows()
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    problems = validate(world, rows)
    if not (len(sys.argv) > 1 and sys.argv[1] == 'check'):
        (HERE / 'rows.jsonl').write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf-8')
    print(json.dumps({'rows': len(rows), 'proposals': sum(len(row['proposals']) for row in rows),
                      'problems': problems}, ensure_ascii=False, indent=1))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
