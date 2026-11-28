# -*- coding: utf-8 -*-
"""N29: express every hand-annotated frame slot as a semantic-fragment address
(fact, unit range, operator) instead of character offsets.

Units: quote-aware comma/semicolon phrases. Operators:
  person / place / item   exact entity
  phrase                  whole unit or consecutive units
  pred                    units after stripping the leading person/pronoun
  head / tail             unit start/end cut at an entity
  quote                   content inside ‘’「」“”
  locative                noun + 里/上/中/下/外
Anything else is a residual to inspect."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
world = json.load(open(HERE.parents[2] / 'data/worlds/dragon-raja-free-day.world.json', encoding='utf8'))
init = world.get('initial', world)
persons = sorted({c.get('name') for c in init['characters'].values() if c.get('name')}, key=len, reverse=True)
items = sorted({c.get('name') for c in init['items'].values() if c.get('name')}, key=len, reverse=True)
places = sorted({c.get('name') for c in init['locations'].values() if c.get('name')}, key=len, reverse=True)
PRONOUNS = ['她', '他', '它', '对方', '别人', '自己']
SPLIT = re.compile(r'[，；]')
QUOTE = re.compile(r'[‘“「]([^’”」]*)[’”」]')
LOCATIVE = re.compile(r'^([^，。；]{1,4}(?:里|上|中|下|外|边|旁))$')


def units(fact):
    """Quote-aware split: commas inside quotes do not split units."""
    out, start, depth = [], 0, 0
    for m in re.finditer(r'[‘“「’”」]|[，；]', fact):
        ch = m.group(0)
        if ch in '‘“「':
            depth += 1
        elif ch in '’”」':
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append((start, m.start()))
            start = m.end()
    out.append((start, len(fact)))
    return [(a, b) for a, b in out if b > a]


def classify(fact, span):
    us = units(fact)
    i, j = fact.find(span), fact.find(span) + len(span)
    for a, b in us:
        if a == i and b == j:
            return 'phrase'
    hit = [(a, b) for a, b in us if a >= i and b <= j]
    if hit and hit[0][0] == i and hit[-1][1] == j:
        return 'phrase'
    for a, b in us:
        if not (a <= i and j <= b):
            continue
        text = fact[a:b]
        # 引语内容
        q = QUOTE.search(text)
        if q and span == q.group(1):
            return 'quote'
        # 实体
        for vocab, name in ((persons, 'person'), (items, 'item'), (places, 'place')):
            for e in vocab:
                if span == e:
                    return f'{name}_exact'
        for pr in PRONOUNS:
            if span == pr:
                return 'pronoun_exact'
        if LOCATIVE.match(span):
            return 'locative'
        # 去主语后的谓语（可跨多个 unit）
        for subj in persons + PRONOUNS:
            if text.startswith(subj) and span == text[len(subj):]:
                return 'pred'
        # 跨 unit 的谓语：首个 unit 去主语 + 后续整 unit
        first = next(((a2, b2) for a2, b2 in us if a2 == a), None)
        if first:
            t0 = fact[a:first[1]]
            for subj in persons + PRONOUNS:
                if t0.startswith(subj) and i == a + len(subj) and any(b2 == j for _, b2 in us):
                    return 'pred'
        # 实体切分
        for vocab, name in ((persons, 'person'), (items, 'item'), (places, 'place')):
            for e in vocab:
                k = text.find(e)
                if k < 0:
                    continue
                if span == text[:k + len(e)]:
                    return f'head_through_{name}'
                if span == text[k:]:
                    return f'tail_from_{name}'
        return 'residual_in_unit'
    return 'residual'


def main():
    rows = [json.loads(l) for l in open(HERE / 'frames-v2-all.jsonl', encoding='utf8') if l.strip()]
    stats, per_slot = Counter(), defaultdict(Counter)
    residual = defaultdict(list)
    for r in rows:
        for slot, span in r['slots'].items():
            fact = next((f for f in r['facts'] if span in f), None)
            if fact is None:
                stats['missing'] += 1
                continue
            kind = classify(fact, span)
            stats[kind] += 1
            per_slot[slot][kind] += 1
            if kind.startswith('residual') and len(residual[slot]) < 3:
                residual[slot].append((r['id'], span, fact))
    total = sum(stats.values())
    ok = total - stats['residual'] - stats['residual_in_unit'] - stats['missing']
    print(json.dumps({'slots': total, 'reachable': ok, 'rate': round(ok / total, 3),
                      'kinds': dict(stats)}, ensure_ascii=False))
    for slot in sorted(per_slot):
        print(slot, dict(per_slot[slot]))
    print('--- residual samples')
    for slot, rows_ in residual.items():
        for rid, span, fact in rows_:
            print(slot, rid, repr(span), '<-', fact[:44])


if __name__ == '__main__':
    main()
