# -*- coding: utf-8 -*-
"""T32: can a ~0.5M char seq2seq learn the teacher pairs? Train on the 53
harbor train pairs (and a 26-pair half arm), decode the 16 held-out-action
prompts, score charF1 and the free-text check against the copy baseline."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_freetext as cf

PAD, BOS, EOS = 0, 1, 2
MAX_SRC, MAX_TGT = 520, 220


class EncDec(nn.Module):
    def __init__(self, vocab, emb=128, hid=256):
        super().__init__()
        self.emb = nn.Embedding(vocab, emb, padding_idx=PAD)
        self.enc = nn.GRU(emb, hid, batch_first=True)
        self.dec = nn.GRU(emb * 2, hid, batch_first=True)
        self.att = nn.Linear(emb + hid, 1)
        self.out = nn.Linear(hid, vocab)

    def forward(self, src, tgt):
        mask = src != PAD
        e = self.emb(src)
        h, state = self.enc(e)
        dec_in = self.emb(tgt[:, :-1])
        outs = []
        for t in range(dec_in.size(1)):
            q = state[-1].unsqueeze(1).expand(-1, e.size(1), -1)
            score = self.att(torch.cat([e, q], -1)).squeeze(-1).masked_fill(~mask, -1e9)
            ctx = (torch.softmax(score, -1).unsqueeze(-1) * e).sum(1).unsqueeze(1)
            out, state = self.dec(torch.cat([dec_in[:, t:t + 1], ctx], -1), state)
            outs.append(self.out(out.squeeze(1)))
        return torch.stack(outs, 1)

    @torch.no_grad()
    def decode(self, src):
        mask = src != PAD
        e = self.emb(src)
        _, state = self.enc(e)
        cur = torch.full((src.size(0), 1), BOS, dtype=torch.long, device=src.device)
        out_ids = []
        for _ in range(MAX_TGT):
            q = state[-1].unsqueeze(1).expand(-1, e.size(1), -1)
            score = self.att(torch.cat([e, q], -1)).squeeze(-1).masked_fill(~mask, -1e9)
            ctx = (torch.softmax(score, -1).unsqueeze(-1) * e).sum(1).unsqueeze(1)
            out, state = self.dec(torch.cat([self.emb(cur), ctx], -1), state)
            logits = self.out(out.squeeze(1))
            cur = logits.argmax(-1, keepdim=True)
            out_ids.append(cur)
        return torch.cat(out_ids, 1)


def char_f1(a, b):
    ca, cb = Counter(a), Counter(b)
    common = sum((ca & cb).values())
    if not common:
        return 0.0
    p = common / max(1, len(a))
    r = common / max(1, len(b))
    return 2 * p * r / (p + r)


def build_vocab(texts):
    chars = sorted({c for t in texts for c in t})
    return {c: i + 3 for i, c in enumerate(chars)}


def encode(text, stoi, length):
    ids = [stoi.get(c, 3) for c in text][:length]
    return ids + [PAD] * (length - len(ids))


def main():
    rng = random.Random(0)
    torch.manual_seed(0)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    points = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                    encoding='utf8') if line.strip())}
    sft = [json.loads(line) for line in open(HERE / 'sft-teacher.jsonl', encoding='utf8') if line.strip()]
    train = [r for r in sft if r['split'] == 'train']
    evl = [r for r in sft if r['split'] == 'eval']
    results = {}
    for arm, rows in (('full53', train), ('half26', train[:26])):
        stoi = build_vocab([r['prompt'] + r['target'] for r in rows])
        model = EncDec(len(stoi) + 3).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
        for epoch in range(60):
            rng.shuffle(rows)
            for i in range(0, len(rows), 16):
                batch = rows[i:i + 16]
                src = torch.tensor([encode(r['prompt'][-MAX_SRC:], stoi, MAX_SRC) for r in batch]).to(device)
                tgt = torch.tensor([[BOS] + encode(r['target'], stoi, MAX_TGT - 1) for r in batch]).to(device)
                logits = model(src, tgt)
                loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), tgt[:, 1:].reshape(-1),
                                       ignore_index=PAD)
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
        inv = {v: k for k, v in stoi.items()}
        scored, passes = [], 0
        model.eval()
        for r in evl:
            src = torch.tensor([encode(r['prompt'][-MAX_SRC:], stoi, MAX_SRC)]).to(device)
            out = model.decode(src)[0].tolist()
            text = ''
            for tid in out:
                if tid == EOS:
                    break
                text += inv.get(tid, '')
            problems = cf.check(points[r['id']], text) if text else ['empty']
            passes += not problems
            scored.append({'id': r['id'], 'charF1': round(char_f1(text, r['target']), 3),
                           'chars': len(text), 'problems': problems})
        copy_scores = [char_f1(r['prompt'].split('事实：')[-1], r['target']) for r in evl]
        results[arm] = {'params': sum(p.numel() for p in model.parameters()),
                        'evalCharF1': round(sum(s['charF1'] for s in scored) / len(scored), 3),
                        'checkPass': passes,
                        'copyCharF1': round(sum(copy_scores) / len(copy_scores), 3),
                        'meanChars': round(sum(s['chars'] for s in scored) / len(scored), 1),
                        'detail': scored}
        print(arm, json.dumps({k: v for k, v in results[arm].items() if k != 'detail'}, ensure_ascii=False))
    (HERE / 'micro-probe-summary.json').write_text(json.dumps(results, ensure_ascii=False, indent=1),
                                                   encoding='utf8')


if __name__ == '__main__':
    main()
