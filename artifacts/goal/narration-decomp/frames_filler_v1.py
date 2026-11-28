# -*- coding: utf-8 -*-
"""N30: deterministic fragment-address filling v1 for the E51 frame inventory.

Given the true pattern, fill each slot by (a) learning the operator class each
(pattern, role) expects from the TRAIN annotations, then (b) picking the first
unused candidate span of that class in fact order. No neural model, no char
pointers. Compares charF1 with E52's oracle-pattern arms on the same grouped
split."""
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from render_frames_v2 import PATTERNS, render
from train_frame_model import char_f1

HERE = Path(__file__).resolve().parent
world = json.load(open(HERE.parents[2] / 'data' / 'worlds' / 'dragon-raja-free-day.world.json', encoding='utf8'))
init = world.get('initial', world)
persons = sorted({c.get('name') for c in init['characters'].values() if c.get('name')} | {'阿豹', '两人', '对方', '别人', '自己'}, key=len, reverse=True)
raw_items = {c.get('name') for c in init['items'].values() if c.get('name')}
base = set()
for name in raw_items:
    head = name.split('的')[-1]
    base.add(head)
    base.add(re.sub(r'^(?:演习|红色|蓝色|故障|蓝方|红方)', '', head))
base |= {'箱子', '弹匣', '钥匙', '挂锁', '头盔', '电台', '相机', '短枪', '识别带', '短讯机', '器材箱', '领用牌', '信号旗', '地图', '枪', '布袋', '腰环', '门闩', '插销', '路线图', '记号笔', '笔帽', '旧相机', '阵营识别带', '阵营布带', '胸袋', '肩上', '左臂', '右臂', '胸前', '膝盖', '右膝', '左膝', '领口', '门口', '演习', '枪声', '杂音', '器材笼', '检修通道', '门'}
items = sorted(base | raw_items, key=len, reverse=True)
places = sorted({c.get('name') for c in init['locations'].values() if c.get('name')}, key=len, reverse=True)
PRONOUNS = ['她', '他', '它', '对方', '别人', '自己', '两人']
MARKERS = ['已经', '没有', '后来', '于是', '又', '也', '却', '才', '便', '不', '没', '正', '先', '仍', '还', '就', '将']
QUOTE = re.compile(r'[‘“「]([^’”」]*)[’”」]')
LOCATIVE = re.compile(r'^([^，。；]{1,4}(?:里|上|中|下|外|边|旁|前|后|口|侧))$')


def units(fact):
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


def candidates(fact, fi=0):
    out = []

    def add(span, cls, pred=None):
        if span and len(span) >= 1:
            out.append((span, cls, pred, fi))

    us = units(fact)
    for k, (a, _) in enumerate(us):
        for m in range(k, len(us)):
            end = us[m][1]
            text = fact[a:end]
            add(text, 'phrase', text)
            for subj in persons + PRONOUNS:
                if text.startswith(subj):
                    add(text[len(subj):], 'pred', text[len(subj):])
                    if text.startswith(subj + '的'):
                        add(text[len(subj) + 1:], 'pred', text[len(subj) + 1:])
            for marker in MARKERS:
                if text.startswith(marker) and len(text) > len(marker):
                    add(text[len(marker):], 'pred', text[len(marker):])
            for marker in ('把', '将', '在', '从', '到', '往', '朝', '向', '对', '给'):
                if not text.startswith(marker):
                    continue
                rest = text[len(marker):]
                for vocab in (persons + PRONOUNS, items, places):
                    for e in vocab:
                        if rest.startswith(e) and len(rest) > len(e):
                            add(rest[len(e):], 'pred', text)
            for subj in persons + PRONOUNS:
                if text.startswith(subj + '的'):
                    add(text[len(subj) + 1:], 'pred', text)
            for e in items + places:
                if text.startswith(e) and len(text) > len(e):
                    add(text[len(e):], 'pred', text)
    for vocab, name in ((persons, 'person'), (items, 'item'), (places, 'place')):
        for e in vocab:
            for mt in re.finditer(re.escape(e), fact):
                add(e, f'{name}_exact', fact)
    for pr in PRONOUNS:
        for mt in re.finditer(re.escape(pr), fact):
            add(pr, 'pronoun_exact', fact)
    for q in QUOTE.finditer(fact):
        add(q.group(1), 'quote', fact)
    for a, b in us:
        text = fact[a:b]
        for n in range(2, min(5, len(text)) + 1):
            span = text[:n]
            if LOCATIVE.match(span):
                add(span, 'locative', text)
    seen, uniq = set(), []
    for span, cls, pred, fi in out:
        if (span, cls, pred, fi) not in seen:
            seen.add((span, cls, pred, fi))
            uniq.append((span, cls, pred, fi))
    uniq.sort(key=lambda item: (item[3], fact.find(item[0])))
    return uniq


def classify_span(fact, span):
    for s, cls, _, _ in candidates(fact):
        if s == span:
            return cls
    return 'other'


def slot_family(role, pattern):
    if role in {'S', 'X', 'Y', 'C'}:
        return 'person'
    if role in {'L', 'A', 'B'}:
        return 'place'
    if role in {'O'}:
        return 'item'
    if role == 'Q':
        return 'quote'
    if role in {'F', 'Cl'}:
        return 'phrase'
    if role in {'V', 'V1', 'V2', 'V3', 'M'}:
        return 'pred'
    return 'any'


def main():
    raw = [json.loads(l) for l in open(HERE / 'frames-v2-all.jsonl', encoding='utf8') if l.strip()]
    rows = []
    for r in raw:
        rows.append({'id': r['id'], 'text': '；'.join(r['facts']), 'facts': r['facts'],
                     'pattern': r['pattern'], 'roles': PATTERNS[r['pattern']][1],
                     'slots': r['slots'], 'ref': r.get('ref')})
    groups = defaultdict(list)
    for r in rows:
        groups[r['text']].append(r)
    keys = sorted(groups)
    rng = random.Random(0)
    rng.shuffle(keys)
    n_test = max(1, int(len(keys) * 0.2))
    test_keys = set(keys[:n_test])
    train_rows = [r for k in keys if k not in test_keys for r in groups[k]]
    test_rows = [r for k in keys if k in test_keys for r in groups[k]]

    expectation = defaultdict(Counter)
    for r in train_rows:
        for role in r['roles']:
            fact = next((f for f in r['facts'] if r['slots'][role] in f), None)
            if fact:
                expectation[(r['pattern'], role)][classify_span(fact, r['slots'][role])] += 1
    table = {key: counts.most_common(1)[0][0] for key, counts in expectation.items()}

    def fill(row):
        pools = []
        for fi, fact in enumerate(row['facts']):
            pools.extend(candidates(fact, fi))
        used, slots, source = set(), {}, {}
        if 'O' in row['roles']:
            for fact in row['facts']:
                target = '没有' if '没有' in row['pattern'] and 'O' in row['pattern'] else '把'
                for mt in re.finditer(target + r'([^，；。]{1,6})', fact):
                    tail = mt.group(1)
                    hit = next((e for e in items if tail.startswith(e)), None)
                    if hit and f'{target}{hit}' in fact:
                        slots['O'] = hit
                        break
                if 'O' in slots:
                    break
        for role in row['roles']:
            if role == 'O' and slots.get('O'):
                used.add(slots['O'])
                continue
            want = table.get((row['pattern'], role))
            fam = slot_family(role, row['pattern'])
            pick = None
            if fam == 'pred' and role in {'V', 'V1'} and slots.get('O') and slots['O'] not in ('', '□'):
                o = slots['O']
                for span, cls, pred, fi in pools:
                    if cls == 'pred' and (pred or '').startswith('把' + o) and len(span) > len('把' + o):
                        pick = (span[len('把' + o):], cls, pred, fi)
                        break
                if not pick:
                    for span, cls, pred, fi in pools:
                        if cls == 'pred' and o in (pred or ''):
                            pick = (span, cls, pred, fi)
                            break
            elif role in {'V2', 'V3', 'F', 'Cl'}:
                prev = next((source[k] for k in ('V1', 'V') if k in source), None)
                for span, cls, pred, fi in pools:
                    if span in used or fi == prev:
                        continue
                    if want and cls == want:
                        pick = (span, cls, pred, fi)
                        break
            if not pick:
                for span, cls, pred, fi in pools:
                    if span in used:
                        continue
                    if want and cls == want:
                        pick = (span, cls, pred, fi)
                        break
            if not pick and fam == 'person':
                for span, cls, pred, fi in pools:
                    if span in used:
                        continue
                    if cls in ('item_exact', 'place_exact', 'locative'):
                        pick = (span, cls, pred, fi)
                        break
            if not pick:
                for span, cls, pred, fi in pools:
                    if span in used:
                        continue
                    if cls.startswith(fam) or (fam == 'person' and cls == 'person_exact'):
                        pick = (span, cls, pred, fi)
                        break
            if pick:
                used.add(pick[0])
                slots[role] = pick[0]
                source[role] = pick[3]
                if role in {'V', 'V1', 'V2', 'V3'} and slots.get('L') and slots['L'] not in ('', '□') and slots[role].startswith('在' + slots['L']):
                    slots[role] = slots[role][len('在' + slots['L']):]
            else:
                slots[role] = '□'
        return slots

    stats = Counter()
    f1s, ratios, detail = [], [], []
    for r in test_rows:
        slots = fill(r)
        text = render({'pattern': r['pattern'], 'slots': slots})
        f1 = char_f1(text, r['ref']) if r['ref'] else None
        if f1 is not None:
            f1s.append(f1)
            ratios.append(len(text) / max(1, len(r['ref'])))
        exact = sum(1 for role in r['roles'] if slots.get(role) == r['slots'][role])
        stats['unfilled'] += sum(1 for role in r['roles'] if slots.get(role) == '□')
        stats['roles'] += len(r['roles'])
        stats['exact'] += exact
        stats['rows'] += 1
        if exact == len(r['roles']):
            stats['rowExact'] += 1
        detail.append({'id': r['id'], 'ref': r['ref'], 'pred': text,
                       'slots': slots, 'gold': r['slots'], 'f1': round(f1 or 0, 3)})
    summary = {
        'train': len(train_rows), 'test': len(test_rows), 'groups': len(keys),
        'roles': stats['roles'], 'slotExact': round(stats['exact'] / max(1, stats['roles']), 3),
        'rowExact': stats['rowExact'], 'charF1': round(sum(f1s) / max(1, len(f1s)), 3),
        'lenRatio': round(sum(ratios) / max(1, len(ratios)), 2),
        'patterns': len({r['pattern'] for r in rows}),
        'fillRate': round((stats['roles'] - stats.get('unfilled', 0)) / max(1, stats['roles']), 3),
    }
    print(json.dumps(summary, ensure_ascii=False))
    (HERE / 'frames-filler-v1-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    (HERE / 'frames-filler-v1-detail.json').write_text(json.dumps(detail, ensure_ascii=False, indent=1), encoding='utf8')
    (HERE / 'frames-filler-v1-table.json').write_text(json.dumps({f'{p}|{r}': c for (p, r), c in table.items()}, ensure_ascii=False, indent=1), encoding='utf8')
    for d in detail[:8]:
        print(d['id'], round(d['f1'], 2), '|', d['pred'][:50], '| REF', (d['ref'] or '')[:40])


if __name__ == '__main__':
    main()
