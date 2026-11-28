# -*- coding: utf-8 -*-
"""N32: rule-based pattern selection. For each row, try every frame pattern,
fill it with the N30 deterministic filler, and pick the pattern whose fill is
most complete and covers the most facts. Measures pattern accuracy and the
end-to-end charF1 without an oracle pattern."""
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import frames_filler_v1 as F
from render_frames_v2 import PATTERNS, render
from train_frame_model import char_f1

HERE = Path(__file__).resolve().parent


def load_rows():
    raw = [json.loads(l) for l in open(HERE / 'frames-v2-all.jsonl', encoding='utf8') if l.strip()]
    return [{'id': r['id'], 'text': '；'.join(r['facts']), 'facts': r['facts'],
             'pattern': r['pattern'], 'roles': PATTERNS[r['pattern']][1],
             'slots': r['slots'], 'ref': r.get('ref'), 'render': r.get('render')} for r in raw]


def build_table(train):
    table = defaultdict(Counter)
    for r in train:
        for role in r['roles']:
            fact = next((f for f in r['facts'] if r['slots'][role] in f), None)
            if fact:
                table[(r['pattern'], role)][F.classify_span(fact, r['slots'][role])] += 1
    return {key: counts.most_common(1)[0][0] for key, counts in table.items()}


def fill(row, pattern, table):
    roles = PATTERNS[pattern][1]
    pools = []
    for fi, fact in enumerate(row['facts']):
        pools.extend(F.candidates(fact, fi))
    used, slots, source = set(), {}, {}
    if 'O' in roles:
        for fact in row['facts']:
            target = '没有' if '没有' in pattern and 'O' in pattern else '把'
            for mt in re.finditer(target + r'([^，；。]{1,6})', fact):
                tail = mt.group(1)
                hit = next((e for e in F.items if tail.startswith(e)), None)
                if hit and f'{target}{hit}' in fact:
                    slots['O'] = hit
                    break
            if 'O' in slots:
                break
    for role in roles:
        if role == 'O' and slots.get('O'):
            used.add(slots['O'])
            continue
        want = table.get((pattern, role))
        fam = F.slot_family(role, pattern)
        pick = None
        if fam == 'pred' and role in {'V', 'V1'} and slots.get('O') and slots['O'] not in ('', '□'):
            o = slots['O']
            for span, cls, pred, fi in pools:
                if cls == 'pred' and (pred or '').startswith('把' + o) and len(span) > len('把' + o):
                    pick = (span[len('把' + o):], cls, pred, fi)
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
            if role in {'V', 'V1', 'V2', 'V3'}:
                for marker in ('没有', '不', '却', '才', '便', '又', '也', '就', '将', '想', '先', '后来', '于是', '所以', '因为', '但', '让', '确认', '沿', '经'):
                    if marker in pattern and slots[role].startswith(marker) and len(slots[role]) > len(marker):
                        slots[role] = slots[role][len(marker):]
                        break
        else:
            slots[role] = '□'
    return slots


def coverage(row, slots):
    text = ''.join(slots.values())
    hits = 0
    for fact in row['facts']:
        grams = [fact[i:i + 4] for i in range(max(1, len(fact) - 3))]
        if grams and any(g in text for g in grams):
            hits += 1
    return hits / max(1, len(row['facts']))


MARKERS = ['低声说', '没有', '不', '却', '但', '因为', '所以', '于是', '才', '便', '后来', '先',
           '又', '也', '在', '从', '到', '把', '让', '想', '确认', '沿', '经', '接', '通']


def marker_score(pattern, facts):
    text = '；'.join(facts)
    score = 0.0
    for m in MARKERS:
        in_pat, in_text = m in pattern, m in text
        if in_pat and in_text:
            score += 1
        elif in_pat and not in_text:
            score -= 0.5
        elif not in_pat and in_text:
            score -= 0.15
    quote = any(q in text for q in '‘“「')
    if quote and 'Q' in PATTERNS[pattern][1]:
        score += 1.5
    elif quote:
        score -= 0.75
    return score / 6


def select(row, table):
    best = None
    for pattern in PATTERNS:
        roles = PATTERNS[pattern][1]
        slots = fill(row, pattern, table)
        filled = sum(1 for v in slots.values() if v not in ('', '□'))
        score = (filled / len(roles) + 0.5 * coverage(row, slots) - 0.03 * len(roles)
                 + 0.5 * marker_score(pattern, row['facts']))
        if best is None or score > best[0]:
            best = (score, pattern, slots)
    return best[1], best[2]


def main():
    rows = load_rows()
    groups = defaultdict(list)
    for r in rows:
        groups[r['text']].append(r)
    keys = sorted(groups)
    rng = random.Random(0)
    rng.shuffle(keys)
    n_test = max(1, int(len(keys) * 0.2))
    test_keys = set(keys[:n_test])
    train = [r for k in keys if k not in test_keys for r in groups[k]]
    test = [r for k in keys if k in test_keys for r in groups[k]]
    table = build_table(train)
    stats = Counter()
    f1s, ratios, detail = [], [], []
    for r in test:
        pattern, slots = select(r, table)
        text = render({'pattern': pattern, 'slots': slots})
        f1 = char_f1(text, r['ref']) if r['ref'] else None
        if f1 is not None:
            f1s.append(f1)
            ratios.append(len(text) / max(1, len(r['ref'])))
        stats['rows'] += 1
        stats['patternOk'] += pattern == r['pattern']
        stats['renderOk'] += text == r.get('render')
        detail.append({'id': r['id'], 'ref': r['ref'], 'pred': text,
                       'patternTrue': r['pattern'], 'patternPred': pattern})
    summary = {'arm': 'rule-pattern-selection', 'train': len(train), 'test': len(test),
               'patternAcc': round(stats['patternOk'] / max(1, stats['rows']), 3),
               'renderAcc': round(stats['renderOk'] / max(1, stats['rows']), 3),
               'charF1': round(sum(f1s) / max(1, len(f1s)), 3),
               'lenRatio': round(sum(ratios) / max(1, len(ratios)), 2)}
    print(json.dumps(summary, ensure_ascii=False))
    (HERE / 'frames-selector-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    (HERE / 'frames-selector-detail.json').write_text(json.dumps(detail, ensure_ascii=False, indent=1), encoding='utf8')
    for d in detail[:8]:
        print(d['id'], d['patternTrue'], '->', d['patternPred'], '|', d['pred'][:50])


if __name__ == '__main__':
    main()
