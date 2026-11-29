# -*- coding: utf-8 -*-
"""N53: small char-level encoder-decoder (free generation) on the same clause
pairs, leave-one-point-out. No frame inventory, no span constraint."""
import difflib
import json
import statistics
import sys
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import renderer_dataset as rd

MAX_SRC = 160
MAX_TGT = 100
EPOCHS = 30
D = 64
torch.set_num_threads(4)


def build_data():
    refs = [r for r in json.load(open(HERE / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    rows = {r['id']: r for name in ('pairs.jsonl', 'inputs.jsonl')
            for r in (json.loads(l) for l in open(HERE / name, encoding='utf8') if l.strip())}
    out = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        for clause in ref['clauses']:
            out.append({'point': ref['id'],
                        'src': '，'.join(frags[i][1] for i in clause['sources']),
                        'tgt': clause['text'].rstrip('。')})
    return out


class Seq2Seq(nn.Module):
    def __init__(self, vocab_size, d=D):
        super().__init__()
        self.emb_s = nn.Embedding(vocab_size, d, padding_idx=0)
        self.emb_t = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos_s = nn.Parameter(torch.zeros(1, MAX_SRC, d))
        self.pos_t = nn.Parameter(torch.zeros(1, MAX_TGT, d))
        enc_layer = nn.TransformerEncoderLayer(d, 4, 128, batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(enc_layer, 1)
        dec_layer = nn.TransformerDecoderLayer(d, 4, 128, batch_first=True, dropout=0.1)
        self.dec = nn.TransformerDecoder(dec_layer, 1)
        self.out = nn.Linear(d, vocab_size)

    def forward(self, src, src_mask, tgt, tgt_mask):
        memory = self.enc(self.emb_s(src) + self.pos_s[:, :src.size(1)], src_key_padding_mask=~src_mask)
        h = self.dec(self.emb_t(tgt) + self.pos_t[:, :tgt.size(1)], memory,
                     tgt_mask=tgt_mask, memory_key_padding_mask=~src_mask)
        return self.out(h)

    def encode(self, src, src_mask):
        return self.enc(self.emb_s(src) + self.pos_s[:, :src.size(1)], src_key_padding_mask=~src_mask)

    def step(self, token, memory, src_mask, history):
        h = self.dec(self.emb_t(token) + self.pos_t[:, :token.size(1)], memory,
                     memory_key_padding_mask=~src_mask)
        return self.out(h[:, -1])


def main():
    data = build_data()
    points = sorted({d['point'] for d in data})
    eos, bos = 1, 2
    sims, copy_sims, ratios, exact = [], [], [], 0
    for pi, point in enumerate(points):
        print('fold', pi + 1, '/', len(points), flush=True)
        train = [d for d in data if d['point'] != point]
        test = [d for d in data if d['point'] == point]
        chars = sorted({c for d in train for c in d['src'] + d['tgt']})
        vocab = {c: i + 3 for i, c in enumerate(chars)}
        size = len(chars) + 3
        net = Seq2Seq(size)
        opt = torch.optim.AdamW(net.parameters(), lr=3e-3, weight_decay=0.01)

        def enc_rows(rows):
            xs = torch.zeros(len(rows), MAX_SRC, dtype=torch.long)
            xm = torch.zeros(len(rows), MAX_SRC, dtype=torch.bool)
            ys = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.long)
            ym = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.bool)
            for r, d in enumerate(rows):
                ids = [vocab.get(c, 0) for c in d['src'][:MAX_SRC]]
                xs[r, :len(ids)] = torch.tensor(ids); xm[r, :len(ids)] = True
                tgt = [bos] + [vocab.get(c, 0) for c in d['tgt'][:MAX_TGT]] + [eos]
                ys[r, :len(tgt)] = torch.tensor(tgt); ym[r, :len(tgt)] = True
            return xs, xm, ys, ym

        xs, xm, ys, ym = enc_rows(train)
        net.train()
        for _ in range(EPOCHS):
            tgt_in = ys[:, :-1]
            mask = torch.triu(torch.ones(tgt_in.size(1), tgt_in.size(1)), diagonal=1).bool()
            logits = net(xs, xm, tgt_in, mask)
            loss = F.cross_entropy(logits[ym[:, 1:]], ys[:, 1:][ym[:, 1:]])
            opt.zero_grad(); loss.backward(); opt.step()
        net.eval()
        with torch.no_grad():
            for d in test:
                ids = [vocab.get(c, 0) for c in d['src'][:MAX_SRC]]
                x = torch.zeros(1, MAX_SRC, dtype=torch.long)
                m = torch.zeros(1, MAX_SRC, dtype=torch.bool)
                x[0, :len(ids)] = torch.tensor(ids); m[0, :len(ids)] = True
                memory = net.encode(x, m)
                hist = torch.tensor([[bos]])
                out = []
                for _ in range(MAX_TGT):
                    logits = net.step(hist, memory, m, None)
                    tok = int(logits.argmax(-1)[0])
                    if tok == eos:
                        break
                    out.append(tok)
                    hist = torch.cat([hist, torch.tensor([[tok]])], dim=1)
                inv = {i: c for c, i in vocab.items()}
                pred = ''.join(inv.get(t, '') for t in out)
                sims.append(difflib.SequenceMatcher(None, pred, d['tgt']).ratio())
                copy_sims.append(difflib.SequenceMatcher(None, d['src'], d['tgt']).ratio())
                ratios.append(len(pred) / max(1, len(d['tgt'])))
                exact += pred == d['tgt']
    out = {'clauses': len(data), 'genSim': round(statistics.mean(sims), 3),
           'copySim': round(statistics.mean(copy_sims), 3), 'exact': exact,
           'lenRatio': round(statistics.mean(ratios), 2),
           'params': sum(p.numel() for p in net.parameters())}
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'gen-baseline-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
