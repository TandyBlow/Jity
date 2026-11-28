# -*- coding: utf-8 -*-
"""N44: route clause-shaped input to verbatim and tuple-shaped input to frames.
Measures the hybrid against both single routes on the 152 gold clauses."""
import json
import random
import sys
from collections import defaultdict

sys.path.insert(0, '.')
sys.path.insert(0, '../narration-standalone')
import frames_selector as S
import renderer_dataset as rd
from render_frames_v2 import render
from train_frame_model import char_f1

HERE = S.HERE
STANDALONE = '../narration-standalone'


def main():
    rows = S.load_rows()
    groups = defaultdict(list)
    for r in rows:
        groups[r['text']].append(r)
    keys = sorted(groups)
    rng = random.Random(0)
    rng.shuffle(keys)
    n_test = max(1, int(len(keys) * 0.2))
    test_keys = set(keys[:n_test])
    train = [r for k in keys if k not in test_keys for r in groups[k]]
    table = S.build_table(train)

    refs = [r for r in json.load(open(f'{STANDALONE}/natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    pairs = {r['id']: r for name in ('pairs.jsonl', 'inputs.jsonl')
             for r in (json.loads(l) for l in open(f'{STANDALONE}/{name}', encoding='utf8') if l.strip())}
    rows_out = []
    for ref in refs:
        frags = rd.fragments(pairs[ref['id']])
        for clause in ref['clauses']:
            facts = [frags[i][1] for i in clause['sources']]
            gold = clause['text'].rstrip('。')
            pattern, slots = S.select({'facts': facts}, table)
            try:
                text = render({'pattern': pattern, 'slots': slots})
                f_frame = char_f1(text.rstrip('。'), gold)
            except Exception:
                f_frame = 0.0
            f_verb = char_f1('，'.join(facts), gold)
            rows_out.append({'n': len(facts), 'frame': f_frame, 'verb': f_verb, 'gold': gold})
    def avg(vals):
        return round(sum(vals) / max(1, len(vals)), 3)
    single = [r for r in rows_out if r['n'] == 1]
    multi = [r for r in rows_out if r['n'] > 1]
    hybrid = [r['verb'] if r['n'] == 1 else r['frame'] for r in rows_out]
    oracle = [max(r['verb'], r['frame']) for r in rows_out]
    out = {
        'clauses': len(rows_out), 'single': len(single), 'multi': len(multi),
        'verbatimAll': avg([r['verb'] for r in rows_out]),
        'frameAll': avg([r['frame'] for r in rows_out]),
        'verbatimSingle': avg([r['verb'] for r in single]),
        'frameSingle': avg([r['frame'] for r in single]),
        'verbatimMulti': avg([r['verb'] for r in multi]),
        'frameMulti': avg([r['frame'] for r in multi]),
        'hybridByCount': avg(hybrid),
        'oracleRoute': avg(oracle),
    }
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'frames-hybrid-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
