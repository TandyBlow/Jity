# -*- coding: utf-8 -*-
"""N40: fit the frozen E51 frame inventory to real gold clauses (annotation by
search with substring slots), then hold out 8 points and re-run the N30/N32
pipeline to see whether real-shape frames close the N37 transfer gap."""
import itertools
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, '.')
sys.path.insert(0, '../narration-standalone')
import frames_filler_v1 as F
import frames_selector as S
import renderer_dataset as rd
from render_frames_v2 import PATTERNS, render
from train_frame_model import char_f1

HERE = Path(__file__).resolve().parent
STANDALONE = HERE.parent / 'narration-standalone'
BEAM = 8
TOP_PATTERNS = 8


def clause_rows():
    refs = [r for r in json.load(open(STANDALONE / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    pairs = {r['id']: r for name in ('pairs.jsonl', 'inputs.jsonl')
             for r in (json.loads(l) for l in open(STANDALONE / name, encoding='utf8') if l.strip())}
    out = []
    for ref in refs:
        frags = rd.fragments(pairs[ref['id']])
        for clause in ref['clauses']:
            facts = [frags[i][1] for i in clause['sources']]
            out.append({'point': ref['id'], 'facts': facts,
                        'gold': clause['text'].rstrip('。')})
    return out


def candidates_for(facts):
    pools = []
    for fi, fact in enumerate(facts):
        for span, cls, pred, idx in F.candidates(fact, fi):
            pools.append(span)
    seen, out = set(), []
    for span in pools:
        if span not in seen:
            seen.add(span)
            out.append(span)
    return out


def fit(row):
    gold = row['gold']
    text = '；'.join(row['facts'])
    scored = []
    for pattern in PATTERNS:
        score = 0.0
        for m in S.MARKERS:
            if m in pattern and m in text:
                score += 1
        if '‘' in text and 'Q' in PATTERNS[pattern][1]:
            score += 2
        scored.append((score, pattern))
    scored.sort(reverse=True)
    patterns = [p for _, p in scored[:TOP_PATTERNS]]
    best = None
    for pattern in patterns:
        template, roles = PATTERNS[pattern]
        role_cands = {}
        for role in roles:
            fam = F.slot_family(role, pattern)
            pool = [c for c in candidates_for(row['facts'])
                    if (fam == 'person' and c and F.classify_span(row['facts'][0], c) in ('person_exact', 'pronoun_exact'))]
            if not pool:
                pool = [c for c in candidates_for(row['facts'])
                        if (fam == 'any' or F.classify_span(row['facts'][0], c).startswith(fam))]
            if not pool:
                pool = candidates_for(row['facts'])
            role_cands[role] = pool[:40]
        beam = [({}, 0.0)]
        for role in roles:
            expanded = []
            for slots, score in beam:
                for span in role_cands.get(role, []):
                    if span in slots.values():
                        continue
                    trial = dict(slots)
                    trial[role] = span
                    partial = render({'pattern': pattern, 'slots': {r: trial.get(r, '□') for r in roles}})
                    expanded.append((trial, char_f1(partial.rstrip('。'), gold)))
            expanded.sort(key=lambda item: -item[1])
            beam = expanded[:BEAM]
        if not beam:
            continue
        slots, score = beam[0]
        if best is None or score > best[0]:
            best = (score, pattern, slots)
    return best


def main():
    rows = clause_rows()
    fitted = []
    for row in rows:
        res = fit(row)
        if not res:
            continue
        score, pattern, slots = res
        if score >= 0.55:
            fitted.append({'point': row['point'], 'facts': row['facts'], 'gold': row['gold'],
                           'pattern': pattern, 'slots': slots, 'fit': round(score, 3)})
    print(json.dumps({'clauses': len(rows), 'fitted': len(fitted),
                      'fitRate': round(len(fitted) / len(rows), 3),
                      'fitCharF1Mean': round(sum(f['fit'] for f in fitted) / max(1, len(fitted)), 3)},
                     ensure_ascii=False))
    (HERE / 'frames-real-fitted.jsonl').write_text(
        '\n'.join(json.dumps(f, ensure_ascii=False) for f in fitted), encoding='utf8')

    # 按 point 切分：8 个 point 作为真实帧留出，其余与 E51 一起训练选择器/填充
    points = sorted({f['point'] for f in fitted})
    rng = random.Random(0)
    rng.shuffle(points)
    hold = set(points[:8])
    train_rows = [f for f in fitted if f['point'] not in hold]
    test_rows = [f for f in fitted if f['point'] in hold]
    if not test_rows:
        print('no holdout fitted')
        return
    table = S.build_table([{'facts': f['facts'], 'pattern': f['pattern'],
                            'slots': f['slots'], 'roles': PATTERNS[f['pattern']][1]} for f in train_rows] +
                          S.load_rows())
    f1s, ratios, valid = [], [], 0
    for row in test_rows:
        pattern, slots = S.select({'facts': row['facts']}, table)
        try:
            text = render({'pattern': pattern, 'slots': slots})
        except Exception:
            continue
        f1s.append(char_f1(text.rstrip('。'), row['gold']))
        ratios.append(len(text) / max(1, len(row['gold'])))
        if '□' not in text:
            valid += 1
    verb = [char_f1('，'.join(row['facts']), row['gold']) for row in test_rows]
    print(json.dumps({'holdPoints': len(hold), 'trainRows': len(train_rows), 'testRows': len(test_rows),
                      'pipelineCharF1': round(sum(f1s) / max(1, len(f1s)), 3),
                      'pipelineLenRatio': round(sum(ratios) / max(1, len(ratios)), 2),
                      'verbatimCharF1': round(sum(verb) / len(verb), 3)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
