# -*- coding: utf-8 -*-
"""Boundary repair: split/no-split classifier on zero-gap character junctions.

Uses the frozen BIO v3 encoder states (state_dict staged in the payload), a
small MLP over h[p-2..p+1], trained on train splits only. Repair = split each
BIO run at its highest-probability internal junction while prob > tau; tau is
chosen on dev only, then applied unchanged to test/talk/plan/unseen.
Pre-registered criteria: unseen spanTol1 > 0.65, test >= 0.933, single-action
over-split rate not above baseline.
"""
import json
import os
import random
from pathlib import Path

import torch
import torch.nn as nn
from transformers import BertTokenizerFast

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/action-parse-structure'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
STATE = Path(os.environ.get('BIO_STATE', ROOT / '.local/action-parse-structure/action-bio-v3-state.pt'))
EPOCHS = 60
SEED = 20261130
PUNCT = set('，。；：！？、,.;:!?“”‘’（）()《》 ')


def load_rows():
    import sys
    sys.path.insert(0, str(HERE))
    from train_bio import load_rows as bio_rows
    return bio_rows()


class JunctionHead(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(dim * 4, 256), nn.ReLU(), nn.Dropout(0.1), nn.Linear(256, 1))

    def forward(self, feats):
        return self.net(feats).squeeze(-1)


def char_token_index(tok, text, enc):
    mapping = {}
    for token_index, (cs, ce) in enumerate(enc['offset_mapping']):
        for char_index in range(cs, ce):
            mapping[char_index] = token_index
    return mapping


def zero_gap_positions(text):
    return [p for p in range(1, len(text)) if text[p - 1] not in PUNCT and text[p] not in PUNCT]


def features(states, token_of, p, dim):
    vec = []
    for offset in (-2, -1, 0, 1):
        index = token_of.get(p + offset)
        vec.append(states[index] if index is not None else torch.zeros(dim))
    return torch.cat(vec)


def bio_runs_with_probs(model, tok, text):
    enc = tok(text, return_offsets_mapping=True)
    ids = torch.tensor([enc['input_ids']])
    mask = torch.tensor([enc['attention_mask']])
    with torch.no_grad():
        probs = model(ids, mask)[0].softmax(-1)
    preds = probs.argmax(-1).tolist()
    runs, cur = [], None
    for i, (cs, ce) in enumerate(enc['offset_mapping']):
        if cs == ce:
            continue
        tag = preds[i]
        if tag == 1:
            if cur:
                runs.append(cur)
            cur = [cs, ce]
        elif tag == 2 and cur:
            cur[1] = ce
        else:
            if cur:
                runs.append(cur)
                cur = None
    if cur:
        runs.append(cur)
    return runs


def repair(runs, text, states, token_of, head, tau, dim, max_splits=3):
    out = []
    for start, end in runs:
        pieces = [(start, end)]
        splits = 0
        while splits < max_splits:
            best = None
            for index, (s, e) in enumerate(pieces):
                candidates = [p for p in range(s + 1, e) if text[p - 1] not in PUNCT and text[p] not in PUNCT]
                if not candidates:
                    continue
                feats = torch.stack([features(states, token_of, p, dim) for p in candidates])
                with torch.no_grad():
                    probs = head(feats).sigmoid().tolist()
                for p, prob in zip(candidates, probs):
                    if prob > tau and (best is None or prob > best[0]):
                        best = (prob, index, p)
            if best is None:
                break
            _, index, p = best
            s, e = pieces[index]
            pieces[index:index + 1] = [(s, p), (p, e)]
            splits += 1
        out.extend(pieces)
    return out


def span_tol1(runs, actions):
    hit = 0
    for act in actions:
        hit += int(any(abs(s - act['start']) <= 1 and abs(e - act['end']) <= 1 for s, e in runs))
    return hit, len(actions)


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    from train_bio import BioModel
    tok = BertTokenizerFast.from_pretrained(SNAP)
    bio = BioModel()
    bio.load_state_dict(torch.load(STATE, map_location='cpu', weights_only=True))
    bio.eval()
    dim = bio.bert.config.hidden_size
    rows = load_rows()
    train = [r for r in rows if r['split'] in ('train', 't111-train')]

    feats, labels = [], []
    with torch.no_grad():
        for row in train:
            enc = tok(row['text'], return_offsets_mapping=True)
            states = bio.bert(torch.tensor([enc['input_ids']]), torch.tensor([enc['attention_mask']])).last_hidden_state[0]
            token_of = char_token_index(tok, row['text'], enc)
            starts = {a['start'] for a in row['actions'] if a['start'] > 0}
            for p in zero_gap_positions(row['text']):
                feats.append(features(states, token_of, p, dim))
                labels.append(1.0 if p in starts else 0.0)
    x = torch.stack(feats)
    y = torch.tensor(labels)
    positives = float(y.sum())
    negatives = float(len(y) - positives)
    head = JunctionHead(dim)
    opt = torch.optim.AdamW(head.parameters(), lr=1e-3)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(negatives / max(1.0, positives)))
    for _epoch in range(EPOCHS):
        order = torch.randperm(len(x))
        for start in range(0, len(x), 256):
            batch = order[start:start + 256]
            loss = loss_fn(head(x[batch]), y[batch])
            opt.zero_grad()
            loss.backward()
            opt.step()
    head.eval()
    torch.save(head.state_dict(), HERE / 'junction-head.pt')

    # 状态按行缓存，避免每折重复编码
    cache = {}
    with torch.no_grad():
        for row in rows:
            enc = tok(row['text'], return_offsets_mapping=True)
            states = bio.bert(torch.tensor([enc['input_ids']]), torch.tensor([enc['attention_mask']])).last_hidden_state[0]
            cache[row['id']] = (states, char_token_index(tok, row['text'], enc), bio_runs_with_probs(bio, tok, row['text']))

    def evaluate(split, tau):
        subset = [r for r in rows if r['split'] == split]
        base_hit = base_total = rep_hit = rep_total = 0
        over_base = over_rep = single_rows = 0
        for row in subset:
            states, token_of, runs = cache[row['id']]
            repaired = repair(runs, row['text'], states, token_of, head, tau, dim)
            hit, total = span_tol1(runs, row['actions'])
            base_hit += hit
            base_total += total
            hit, total = span_tol1(repaired, row['actions'])
            rep_hit += hit
            rep_total += total
            if row['actionCount'] == 1:
                single_rows += 1
                over_base += int(len(runs) > 1)
                over_rep += int(len(repaired) > 1)
        return {'rows': len(subset), 'baselineSpanTol1': round(base_hit / base_total, 3),
                'repairedSpanTol1': round(rep_hit / rep_total, 3),
                'singleRows': single_rows,
                'baselineOverSplit': round(over_base / single_rows, 3) if single_rows else None,
                'repairedOverSplit': round(over_rep / single_rows, 3) if single_rows else None}

    taus = [round(0.05 * i, 2) for i in range(1, 20)]
    dev_curve = {tau: evaluate('dev', tau) for tau in taus}
    tau = max(taus, key=lambda value: dev_curve[value]['repairedSpanTol1'])
    report = {'junctions': len(y), 'positives': int(positives), 'threshold': tau,
              'devCurve': {str(k): v for k, v in dev_curve.items()}, 'splits': {}}
    for split in ('train', 'dev', 't111-train', 'talk-dev', 'plan-dev', 'test', 'unseen'):
        if any(r['split'] == split for r in rows):
            report['splits'][split] = evaluate(split, tau)
    (HERE / 'junction-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
