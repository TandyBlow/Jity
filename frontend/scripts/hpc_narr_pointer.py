# -*- coding: utf-8 -*-
"""HPC: pointer-copy seq2seq for facts-to-prose, same splits as the editor runs."""
import argparse
import difflib
import json
import math
import statistics
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_SRC = 1024
MAX_TGT = 200
CONFIGS = {
    '0.1M': {'d': 64, 'layers': 1, 'ff': 128, 'epochs': 300, 'lr': 3e-3},
    '1M': {'d': 160, 'layers': 2, 'ff': 384, 'epochs': 200, 'lr': 1.5e-3},
    '5M': {'d': 320, 'layers': 3, 'ff': 768, 'epochs': 120, 'lr': 8e-4},
    '10M': {'d': 448, 'layers': 4, 'ff': 1024, 'epochs': 80, 'lr': 5e-4},
}


class PointerSeq2Seq(nn.Module):
    def __init__(self, vocab_size, cfg):
        super().__init__()
        d = cfg['d']
        self.d = d
        self.emb_s = nn.Embedding(vocab_size, d, padding_idx=0)
        self.emb_t = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos_s = nn.Parameter(torch.zeros(1, MAX_SRC, d))
        self.pos_t = nn.Parameter(torch.zeros(1, MAX_TGT + 1, d))
        enc_layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(enc_layer, cfg['layers'])
        dec_layer = nn.TransformerDecoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.dec = nn.TransformerDecoder(dec_layer, cfg['layers'])
        self.out = nn.Linear(d, vocab_size)
        self.gate = nn.Linear(d * 2, 1)

    def encode(self, src, mask):
        return self.enc(self.emb_s(src) + self.pos_s[:, :src.size(1)], src_key_padding_mask=~mask)

    def probs(self, memory, src_mask, src_ids, tgt, tgt_mask):
        n = tgt.size(1)
        h = self.dec(self.emb_t(tgt) + self.pos_t[:, :n], memory,
                     tgt_mask=tgt_mask[:n, :n], memory_key_padding_mask=~src_mask)
        gen = self.out(h).softmax(-1)
        scores = torch.bmm(h, memory.transpose(1, 2)) / math.sqrt(self.d)
        scores = scores.masked_fill(~src_mask[:, None, :], -1e9)
        copy = scores.softmax(-1)
        context = torch.bmm(copy, memory)
        gate = torch.sigmoid(self.gate(torch.cat([h, context], -1)))
        copy_vocab = torch.zeros_like(gen).scatter_add_(
            2, src_ids[:, None, :].expand(-1, h.size(1), -1), copy)
        return (gate * gen + (1 - gate) * copy_vocab).clamp_min(1e-9)


def load_pairs(path, holdout=None, test_source=None):
    rows = [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]
    if holdout:
        train = [r for r in rows if r.get('session') != holdout]
        test = [r for r in rows if r.get('session') == holdout]
    else:
        points = sorted({r['point'] for r in rows})
        rng = __import__('random').Random(0)
        rng.shuffle(points)
        test_points = set(points[:4])
        train = [r for r in rows if r['point'] not in test_points]
        test = [r for r in rows if r['point'] in test_points]
    if test_source:
        test = [r for r in test if r.get('source') == test_source]
    return rows, train, test


def run(size, cfg, train, test, device):
    bos, eos = 1, 2
    chars = sorted({c for r in train for c in r['src'] + r['tgt']})
    vocab = {c: i + 3 for i, c in enumerate(chars)}
    inv = {i: c for c, i in vocab.items()}
    size_vocab = len(chars) + 3

    points = sorted({r['point'] for r in train})
    val_points = set(points[::7]) if len(points) >= 7 else set()
    tr = [r for r in train if r['point'] not in val_points]
    va = [r for r in train if r['point'] in val_points]

    def encode(rows):
        xs = torch.zeros(len(rows), MAX_SRC, dtype=torch.long)
        xm = torch.zeros(len(rows), MAX_SRC, dtype=torch.bool)
        ys = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.long)
        ym = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.bool)
        for i, r in enumerate(rows):
            ids = [vocab.get(c, 0) for c in r['src'][:MAX_SRC]]
            xs[i, :len(ids)] = torch.tensor(ids)
            xm[i, :len(ids)] = True
            tgt = [bos] + [vocab.get(c, 0) for c in r['tgt'][:MAX_TGT - 1]] + [eos]
            ys[i, :len(tgt)] = torch.tensor(tgt)
            ym[i, :len(tgt)] = True
        return xs.to(device), xm.to(device), ys.to(device), ym.to(device)

    xs, xm, ys, ym = encode(tr)
    vx, vm, vy, vym = encode(va) if va else (None, None, None, None)
    net = PointerSeq2Seq(size_vocab, cfg).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg.get('lr', 3e-3), weight_decay=0.01)
    mask = torch.triu(torch.ones(MAX_TGT, MAX_TGT, device=device), diagonal=1).bool()
    best, best_state, patience = float('inf'), None, 0
    for epoch in range(cfg['epochs']):
        net.train()
        memory = net.encode(xs, xm)
        probs = net.probs(memory, xm, xs, ys[:, :-1], mask)
        flat = probs[ym[:, 1:]]
        target = ys[:, 1:][ym[:, 1:]]
        loss = F.nll_loss(flat.log(), target)
        opt.zero_grad(); loss.backward(); opt.step()
        if va and epoch % 10 == 0:
            net.eval()
            with torch.no_grad():
                vmemory = net.encode(vx, vm)
                vprobs = net.probs(vmemory, vm, vx, vy[:, :-1], mask)
                vloss = F.nll_loss(vprobs[vym[:, 1:]].log(), vy[:, 1:][vym[:, 1:]])
            if float(vloss) < best - 1e-4:
                best = float(vloss)
                best_state = {k: v.clone() for k, v in net.state_dict().items()}
                patience = 0
            else:
                patience += 1
                if patience >= 3:
                    break
    if best_state:
        net.load_state_dict(best_state)
    net.eval()
    preds = []
    with torch.no_grad():
        for r in test:
            ids = [vocab.get(c, 0) for c in r['src'][:MAX_SRC]]
            x = torch.zeros(1, MAX_SRC, dtype=torch.long, device=device)
            m = torch.zeros(1, MAX_SRC, dtype=torch.bool, device=device)
            x[0, :len(ids)] = torch.tensor(ids, device=device)
            m[0, :len(ids)] = True
            memory = net.encode(x, m)
            hist = torch.tensor([[bos]], device=device)
            out, seen = [], {}
            for _ in range(MAX_TGT):
                probs = net.probs(memory, m, x, hist, mask)
                logits = probs[0, -1].log()
                history = hist[0].tolist()
                if len(history) >= 2:
                    for banned in seen.get((history[-2], history[-1]), ()):
                        logits[banned] = -1e9
                tok = int(logits.argmax())
                if tok == eos:
                    break
                if len(history) >= 2:
                    seen.setdefault((history[-2], history[-1]), []).append(tok)
                out.append(tok)
                hist = torch.cat([hist, torch.tensor([[tok]], device=device)], dim=1)
            preds.append(''.join(inv.get(t, '') for t in out))
    sims = [difflib.SequenceMatcher(None, p, r['tgt']).ratio() for p, r in zip(preds, test)]
    by_point = {}
    for p, r in zip(preds, test):
        by_point.setdefault(r['point'], []).append((p, r['tgt']))
    sims_multi = [max(difflib.SequenceMatcher(None, p, t).ratio() for p, t in pairs)
                  for pairs in by_point.values()]
    copy = [difflib.SequenceMatcher(None, r['src'], r['tgt']).ratio() for r in test]
    ratios = [len(p) / max(1, len(r['tgt'])) for p, r in zip(preds, test)]
    return {'family': 'pointer', 'params': sum(p.numel() for p in net.parameters()),
            'sim': round(statistics.mean(sims), 3),
            'simMulti': round(statistics.mean(sims_multi), 3),
            'testPoints': len(by_point),
            'copySim': round(statistics.mean(copy), 3),
            'exact': sum(1 for p, r in zip(preds, test) if p == r['tgt']),
            'lenRatio': round(statistics.mean(ratios), 2), 'size': size,
            'samples': [{'src': r['src'][:40], 'tgt': r['tgt'], 'pred': p}
                        for p, r in list(zip(preds, test))[:4]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--sizes', default='0.1M,1M,5M,10M')
    ap.add_argument('--holdout', default=None)
    ap.add_argument('--test-source', default=None)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    rows, train, test = load_pairs(args.data, args.holdout, args.test_source)
    results = {'device': str(device), 'train': len(train), 'test': len(test),
               'points': len({r['point'] for r in rows}), 'runs': []}
    for name in args.sizes.split(','):
        torch.manual_seed(0)
        res = run(name, CONFIGS[name], train, test, device)
        results['runs'].append(res)
        print(json.dumps({k: v for k, v in res.items() if k != 'samples'}, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
