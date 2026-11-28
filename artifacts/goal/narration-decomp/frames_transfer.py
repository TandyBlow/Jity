# -*- coding: utf-8 -*-
"""N37: does the E51 frame pipeline transfer to the natural-reference gold
clauses (independent of the frames)? Selector+filler are trained on E51 only."""
import json
import random
import sys

sys.path.insert(0, '.')
sys.path.insert(0, '../narration-standalone')
import frames_selector as S
import renderer_dataset as rd
from render_frames_v2 import render
from train_frame_model import char_f1

STANDALONE = '../narration-standalone'


def main():
    rows = S.load_rows()
    groups = {}
    for r in rows:
        groups.setdefault(r['text'], []).append(r)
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
    frame_f1, frame_ratio, valid, total = [], [], 0, 0
    verb_f1, verb_ratio = [], []
    for ref in refs:
        frags = rd.fragments(pairs[ref['id']])
        for clause in ref['clauses']:
            facts = [frags[i][1] for i in clause['sources']]
            pattern, slots = S.select({'facts': facts}, table)
            try:
                text = render({'pattern': pattern, 'slots': slots})
            except Exception:
                continue
            gold = clause['text'].rstrip('。')
            total += 1
            frame_f1.append(char_f1(text.rstrip('。'), gold))
            frame_ratio.append(len(text) / max(1, len(gold)))
            if '□' not in text:
                valid += 1
            src = '，'.join(facts)
            verb_f1.append(char_f1(src, gold))
            verb_ratio.append(len(src) / max(1, len(gold)))
    out = {'clauses': total, 'validRate': round(valid / total, 3),
           'frameCharF1': round(sum(frame_f1) / len(frame_f1), 3),
           'frameLenRatio': round(sum(frame_ratio) / len(frame_ratio), 2),
           'verbatimCharF1': round(sum(verb_f1) / len(verb_f1), 3),
           'verbatimLenRatio': round(sum(verb_ratio) / len(verb_ratio), 2)}
    print(json.dumps(out, ensure_ascii=False))
    (S.HERE / 'frames-transfer-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
