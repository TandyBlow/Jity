# -*- coding: utf-8 -*-
"""N52: contextual keep/delete/insert tagger (LaserTagger-style) over clause
sources, leave-one-point-out. Prototype only: 152 clauses, 0.1M params."""
import difflib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import renderer_dataset as rd

MAX_LEN = 160
MAX_SPAN = 4
EPOCHS = 40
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
            src = '，'.join(frags[i][1] for i in clause['sources'])
            tgt = clause['text'].rstrip('。')
            dels = [False] * len(src)
            ins = [''] * (len(src) + 1)
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, src, tgt).get_opcodes():
                if tag == 'equal':
                    continue
                if tag in ('delete', 'replace'):
                    for k in range(i1, min(i2, len(src))):
                        dels[k] = True
                if tag in ('insert', 'replace') and 0 < (j2 - j1) <= MAX_SPAN:
                    ins[min(i1, len(src))] = tgt[j1:j2]
            out.append({'point': ref['id'], 'src': src, 'tgt': tgt, 'dels': dels, 'ins': ins})
    return out


class Tagger(nn.Module):
    def __init__(self, vocab_size, n_ins):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, 64, padding_idx=0)
        layer = nn.TransformerEncoderLayer(64, 4, 128, batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(layer, 1)
        self.del_head = nn.Linear(64, 1)
        self.ins_head = nn.Linear(64, n_ins)

    def forward(self, x, mask):
        h = self.enc(self.emb(x), src_key_padding_mask=~mask)
        return self.del_head(h).squeeze(-1), self.ins_head(h)


def main():
    data = build_data()
    points = sorted({d['point'] for d in data})
    f1s, copy_f1, ratios, exact = [], [], [], 0
    for pi, point in enumerate(points):
        print('fold', pi + 1, '/', len(points), flush=True)
        train = [d for d in data if d['point'] != point]
        test = [d for d in data if d['point'] == point]
        chars = sorted({c for d in train for c in d['src']})
        vocab = {c: i + 2 for i, c in enumerate(chars)}
        ins_vocab = Counter()
        for d in train:
            for text in d['ins']:
                if text:
                    ins_vocab[text] += 1
        ins_list = [t for t, _ in ins_vocab.most_common(40)]
        ins_index = {t: i + 1 for i, t in enumerate(ins_list)}
        net = Tagger(len(chars) + 2, len(ins_list) + 1)
        opt = torch.optim.AdamW(net.parameters(), lr=3e-3, weight_decay=0.01)

        def encode(rows):
            xs = torch.zeros(len(rows), MAX_LEN, dtype=torch.long)
            mask = torch.zeros(len(rows), MAX_LEN, dtype=torch.bool)
            dl = torch.zeros(len(rows), MAX_LEN)
            il = torch.zeros(len(rows), MAX_LEN, dtype=torch.long)
            for r, d in enumerate(rows):
                ids = [vocab.get(c, 1) for c in d['src'][:MAX_LEN]]
                xs[r, :len(ids)] = torch.tensor(ids)
                mask[r, :len(ids)] = True
                dl[r, :len(ids)] = torch.tensor([1.0 if b else 0.0 for b in d['dels'][:MAX_LEN]])
                labels = [ins_index.get(d['ins'][k], 0) if k < len(d['ins']) else 0 for k in range(min(len(ids), MAX_LEN))]
                il[r, :len(labels)] = torch.tensor(labels)
            return xs, mask, dl, il

        xs, mask, dl, il = encode(train)
        net.train()
        for _ in range(EPOCHS):
            dlogit, ilogit = net(xs, mask)
            loss = F.binary_cross_entropy_with_logits(dlogit[mask], dl[mask])
            itarget = il[mask]
            loss = loss + F.cross_entropy(ilogit[mask], itarget)
            opt.zero_grad(); loss.backward(); opt.step()
        net.eval()
        with torch.no_grad():
            for d in test:
                ids = [vocab.get(c, 1) for c in d['src'][:MAX_LEN]]
                x = torch.zeros(1, MAX_LEN, dtype=torch.long)
                m = torch.zeros(1, MAX_LEN, dtype=torch.bool)
                x[0, :len(ids)] = torch.tensor(ids); m[0, :len(ids)] = True
                dlogit, ilogit = net(x, m)
                dp = (dlogit[0, :len(ids)].sigmoid() > 0.5).tolist()
                ip = ilogit[0, :len(ids)].argmax(-1).tolist()
                out = []
                for k, ch in enumerate(d['src'][:len(ids)]):
                    tok = ip[k]
                    if tok and ins_list[tok - 1]:
                        out.append(ins_list[tok - 1])
                    if not dp[k]:
                        out.append(ch)
                pred = ''.join(out)
                f1s.append(difflib.SequenceMatcher(None, pred, d['tgt']).ratio())
                copy_f1.append(difflib.SequenceMatcher(None, d['src'], d['tgt']).ratio())
                ratios.append(len(pred) / max(1, len(d['tgt'])))
                exact += pred == d['tgt']
    out = {'clauses': len(data), 'taggerSim': round(statistics.mean(f1s), 3),
           'copySim': round(statistics.mean(copy_f1), 3), 'exact': exact,
           'lenRatio': round(statistics.mean(ratios), 2),
           'params': sum(p.numel() for p in net.parameters())}
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'edit-tagger-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
