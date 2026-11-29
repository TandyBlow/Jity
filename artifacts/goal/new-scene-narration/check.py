# -*- coding: utf-8 -*-
"""Run the free-text checker on new-scene rows. Hard = length, invented
names/numbers, unbound results; soft = grounding only."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts' / 'goal' / 'narration-teacher'))
import check_freetext as cf


def src_names(src):
    names = set()
    if '这一回合的结算结果：' in src:
        seg = src.split('这一回合的结算结果：', 1)[1].split('。时间到了', 1)[0]
        names |= set(re.findall(r'(?:^|；)([^：:；]{1,8})[：:]', seg))
    names |= set(re.findall(r'([一-龥]{2,3})也在', src))
    m = re.search(r'玩家这回合让(.{1,4}?)做的事', src)
    if m:
        names.add(m.group(1))
    return {n.strip() for n in names if 1 < len(n.strip()) <= 4}


def point_of(row):
    src = row['src']
    head, rest = src.split('这一回合的结算结果：', 1)
    results, _, _ = rest.partition('。时间到了')
    lines = [x.strip() for x in results.split('；') if x.strip()]
    return {'playerLine': head.strip(), 'resultLines': lines, 'factsText': src}


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    out, hard_n, soft_n = [], 0, 0
    for r in rows:
        cf.NAMES = sorted(set(cf.NAMES) | src_names(r['src']))
        p = cf.check(point_of(r), r['tgt'])
        if not 85 <= len(r['tgt']) <= 100:
            p.append(f'length:{len(r["tgt"])}')
        hard = [x for x in p if not x.startswith('low_grounding_sentence')]
        soft = [x for x in p if x.startswith('low_grounding_sentence')]
        r['problems'] = hard
        r['soft'] = soft
        hard_n += bool(hard)
        soft_n += bool(soft)
        out.append(r)
    (HERE / 'rows.checked.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out), encoding='utf8')
    summary = {'rows': len(rows), 'hardFailed': hard_n, 'softFailed': soft_n,
               'hardIds': [r['id'] for r in out if r['problems']][:30],
               'softIds': [r['id'] for r in out if r['soft']][:30],
               'problemTypes': sorted({x.split(':')[0] for r in out for x in r['problems']})}
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if hard_n else 0


if __name__ == '__main__':
    raise SystemExit(main())
