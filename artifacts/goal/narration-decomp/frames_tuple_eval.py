# -*- coding: utf-8 -*-
"""N46: tuple-shaped narration. Decompose settlement facts into (entity,
attributes) tuples, then compare verbatim concatenation against automatic frame
construction on attribute coverage, clause count and length."""
import json
import random
import re
import sys
from collections import defaultdict

sys.path.insert(0, '.')
sys.path.insert(0, '../narration-standalone')
import frames_selector as S
from render_frames_v2 import render, PATTERNS

HERE = S.HERE
EXIST = re.compile(r'^(?:屋里有|房间里有)([^，。]+)，(.+)$')


def tuples_of(turn):
    prod = turn.get('product') or {}
    out = []
    for p in prod.get('pointPrompts') or []:
        text = p.get('prompt') or ''
        if '事实：\n' not in text:
            continue
        part = text.split('事实：\n')[-1].split('\n正文：')[0]
        for s in re.split(r'[。；]', part):
            s = s.strip()
            m = EXIST.match(s)
            if m:
                attrs = [a for a in m.group(2).split('，') if a]
                out.append((m.group(1), attrs))
    return out


def main():
    d = json.load(open(HERE.parent / 'narration-rules' / 'n27-scenarios8-fixed.json', encoding='utf8'))
    rows = S.load_rows()
    groups = defaultdict(list)
    for r in rows:
        groups[r['text']].append(r)
    keys = sorted(groups)
    rng = random.Random(0)
    rng.shuffle(keys)
    n_test = max(1, int(len(keys) * 0.2))
    train = [r for k in keys if k not in set(keys[:n_test]) for r in groups[k]]
    table = S.build_table(train)

    total_attrs = covered_auto = covered_single = 0
    chars_verb = chars_auto = chars_single = 0
    clauses_auto = clauses_single = 0
    chars_pair = clauses_pair = covered_pair = 0
    for turn in d['turns']:
        for entity, attrs in tuples_of(turn):
            total_attrs += len(attrs)
            verb = entity + '，' + '，'.join(attrs)
            chars_verb += len(verb)
            # 自动：把实体+属性当成一行的 facts，交给规则选择+填充
            pattern, slots = S.select({'facts': [verb]}, table)
            try:
                auto = render({'pattern': pattern, 'slots': slots})
            except Exception:
                auto = ''
            chars_auto += len(auto)
            clauses_auto += auto.count('，') + 1 if auto else 0
            covered_auto += sum(1 for a in attrs if a in auto)
            # 每属性一帧（覆盖优先）
            single = ''
            for a in attrs:
                single += entity + a + '。'
            chars_single += len(single)
            clauses_single += len(attrs)
            covered_single += sum(1 for a in attrs if a in single)
            # 覆盖优先的两两并句：S+V1，V2
            pair = ''
            for i in range(0, len(attrs), 2):
                group = attrs[i:i + 2]
                pair += entity + '，'.join(group) + '。'
                clauses_pair += 1
            chars_pair += len(pair)
            covered_pair += sum(1 for a in attrs if a in pair)
    out = {'tuples': total_attrs, 'attrs': total_attrs,
           'pairCoverage': round(covered_pair / max(1, total_attrs), 3), 'pairChars': chars_pair, 'pairClauses': clauses_pair,
           'autoCoverage': round(covered_auto / max(1, total_attrs), 3),
           'singleCoverage': round(covered_single / max(1, total_attrs), 3),
           'verbatimChars': chars_verb, 'autoChars': chars_auto, 'singleChars': chars_single,
           'autoClauses': clauses_auto, 'singleClauses': clauses_single}
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'frames-tuple-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
