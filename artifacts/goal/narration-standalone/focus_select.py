# -*- coding: utf-8 -*-
"""N55: rule-based focus prediction and fact retrieval over settlement facts.
Given a turn's action/results, decide the turn type and select only the facts
that serve that focus, tracking what has already been introduced."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

TYPES = [
    ('ask', r'问|说|喊|告诉|回答'),
    ('check', r'检查|确认|清点|摸'),
    ('wait', r'等一会儿|等待|听|估算'),
    ('move', r'走|进入|跑|退|来到|绕|离开|沿'),
    ('observe', r'观察|看|留意|记下|打量|注意'),
    ('use', r'推|搬|拉开|举起|拿起|递给|放|开'),
]

NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '林亦舟', '楚子航', '凯撒', '顾岚', '唐骁', '夏弥',
         '绘梨衣', '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史', '阿豹', '唐骁', '对方']


def clauses(facts):
    return [c.strip() for c in re.split(r'[。；]', facts) if c.strip()]


def sentences(facts):
    return [s.strip() for s in re.split(r'。', facts) if s.strip()]


def result_block(facts):
    """Whole result sentences: outcome markers live in separate fragments."""
    if '这一回合的结算结果：' not in facts:
        return []
    tail = facts.split('这一回合的结算结果：', 1)[1]
    tail = re.split(r'时间到了', tail, 1)[0]
    return [s.strip() for s in tail.split('。') if s.strip()]


def npc_lines(facts, protagonist, introduced):
    out = []
    for s in sentences(facts):
        if any(n in s for n in NAMES if n != protagonist) and '也在' in s:
            out.append(s if s not in introduced else s.split('，')[0] + '。')
            introduced.add(s)
    return out


def turn_type(action, result):
    text = action
    for name, pat in TYPES:
        if re.search(pat, text):
            return name
    return 'other'


def select(facts, ttype, introduced, protagonist='路明非'):
    out = []
    action = next((s for s in sentences(facts) if s.startswith('玩家这回合')), '')
    if action:
        out.append(action)
    results = result_block(facts)
    if ttype == 'ask':
        out.extend(results)
        out.extend(npc_lines(facts, protagonist, introduced))
    elif ttype == 'observe':
        # 观察结果也以“看清了”句出现，单独保留
        out.extend(s for s in sentences(facts) if s.startswith('看清了'))
        out.extend(results)
        out.extend(npc_lines(facts, protagonist, introduced))
    elif ttype == 'wait':
        out.extend(results)
    elif ttype == 'check':
        keys = [k for k in ('护目镜', '识别带', '弹匣', '背心', '胸袋') if k in action]
        for s in sentences(facts):
            if s.startswith(('玩家这回合', '这一回合', '时间到了')) or '路线图' in s:
                continue
            if any(k in s for k in keys) and not (any(n in s for n in NAMES if n != protagonist) and '也在' in s):
                out.append(s)
        out.extend(results)
        out.extend(npc_lines(facts, protagonist, introduced))
    elif ttype == 'move':
        out.extend(results)
        for s in sentences(facts):
            if '现在在' in s and s not in introduced:
                out.append(s)
                introduced.add(s)
        out.extend(npc_lines(facts, protagonist, introduced))
    else:
        out.extend(results)
    if not out:
        out = clauses(facts)[:2]
    seen, uniq = set(), []
    for c in out:
        if c and c not in seen:
            seen.add(c)
            uniq.append(c)
    return uniq, len(clauses(facts)) - len(uniq)


def main():
    d = json.load(open(HERE.parent / 'narration-rules' / 'n27-turns20-fixed.json', encoding='utf8'))
    introduced = set()
    rows = []
    for t in d['turns'][:5]:
        prod = t.get('product') or {}
        facts = ''
        for p in prod.get('pointPrompts') or []:
            pr = p.get('prompt') or ''
            if '事实：' in pr:
                facts = pr.split('事实：\n')[-1].split('\n正文：')[0]
                break
        ttype = turn_type(t.get('input') or '', facts)
        chosen, skipped = select(facts, ttype, introduced)
        rows.append({'turn': t['turn'], 'id': t['id'], 'type': ttype,
                     'selected': chosen, 'skipped': skipped})
        print(f"== {t['turn']} {t['id']} type={ttype} selected={len(chosen)} skipped={skipped}")
        for c in chosen:
            print('  -', c[:80])
    (HERE / 'focus-select-sample.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
