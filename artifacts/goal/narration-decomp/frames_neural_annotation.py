# -*- coding: utf-8 -*-
"""N43: E52-style char-pointer model retrained with teacher-fitted real clauses.
Train on E51 frames + 87 real rows, test on the 8 held-out points (61 clauses)."""
import json
import random
import sys
from collections import Counter, defaultdict

import torch

sys.path.insert(0, '.')
sys.path.insert(0, '../narration-standalone')
from render_frames_v2 import PATTERNS, render
from train_frame_model import Net, build_vocab, encode, train, predict, PATTERN_NAMES, char_f1

HERE = __import__('pathlib').Path(__file__).resolve().parent


def load_e51():
    rows = []
    for line in open(HERE / 'frames-v2-all.jsonl', encoding='utf8'):
        r = json.loads(line)
        if not line.strip():
            continue
        rows.append(r)
    return rows


def to_model_row(r):
    text = '；'.join(r['facts'])
    roles = PATTERNS[r['pattern']][1]
    spans = []
    for role in roles:
        i = text.find(r['slots'][role])
        if i < 0:
            return None
        spans.append((i, i + len(r['slots'][role])))
    return {'id': r.get('id') or (r.get('point', '') + '#' + r['pattern'] + '#' + r['gold'][:8]), 'text': text, 'pattern': r['pattern'], 'roles': roles,
            'spans': spans, 'slots': r['slots'], 'ref': r.get('gold') or r.get('ref')}


def main():
    e51 = [to_model_row(r) for r in load_e51()]
    e51 = [r for r in e51 if r]
    real = [json.loads(l) for l in open(HERE / 'frames-real-fitted.jsonl', encoding='utf8') if l.strip()]
    points = sorted({r['point'] for r in real})
    rng = random.Random(0)
    rng.shuffle(points)
    hold = set(points[:8])
    test = [to_model_row(r) for r in real if r['point'] in hold]
    test = [r for r in test if r]
    train_rows = e51 + [r for r in (to_model_row(r) for r in real if r['point'] not in hold) if r]
    print('train', len(train_rows), 'test', len(test))

    vocab, vs = build_vocab(train_rows)
    net = train(train_rows, vocab, vs, epochs=300, seed=0, d=48, layers=2, ff=128)
    import torch as _torch
    _torch.save({'state_dict': net.state_dict(), 'vocab': vocab, 'vocab_size': vs,
                 'config': {'d': 48, 'layers': 2, 'ff': 128}}, HERE / 'frames-neural-small.pt')
    print('saved frames-neural-small.pt')
    for oracle in (True, False):
        preds = predict(net, test, vocab, oracle_pattern=oracle)
        f1s, ratios, acc = [], [], 0
        for r, p in zip(test, preds):
            f1s.append(char_f1(p['render'].rstrip('。'), r['ref']))
            ratios.append(len(p['render']) / max(1, len(r['ref'])))
            acc += p['pattern'] == r['pattern']
        out = {'oraclePattern': oracle, 'test': len(test),
               'patternAcc': round(acc / len(test), 3),
               'charF1': round(sum(f1s) / len(f1s), 3),
               'lenRatio': round(sum(ratios) / len(ratios), 2),
               'params': sum(p.numel() for p in net.parameters())}
        print(json.dumps(out, ensure_ascii=False))
        (HERE / ('frames-neural-' + ('oracle' if oracle else 'free') + '-summary.json')).write_text(
            json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
