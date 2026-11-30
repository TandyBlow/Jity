# -*- coding: utf-8 -*-
"""Architecture comparison: single model vs select+generate pipeline vs shared encoder.

All three arms use the same facts, targets, sizes, split and epochs. Selection
targets come from an LCS alignment between the fact bag and the new-facts layer.
"""
import argparse
import difflib
import json
import math
import re
import statistics
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_SRC = 640
MAX_TGT = 120
CONFIGS = {
    '0.1M': {'d': 64, 'layers': 1, 'ff': 128, 'epochs': 300, 'lr': 3e-3},
    '1M': {'d': 160, 'layers': 2, 'ff': 384, 'epochs': 200, 'lr': 1.5e-3},
    '5M': {'d': 320, 'layers': 3, 'ff': 768, 'epochs': 120, 'lr': 8e-4},
}
HERE = Path(__file__).resolve().parents[2] / 'artifacts' / 'goal'
DATA = HERE / 'narration-data'


class EncDec(nn.Module):
    def __init__(self, vocab_size, cfg, select=False):
        super().__init__()
        d = cfg['d']
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.emb_t = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos_s = nn.Parameter(torch.zeros(1, MAX_SRC, d))
        self.pos_t = nn.Parameter(torch.zeros(1, MAX_TGT + 1, d))
        enc_layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(enc_layer, cfg['layers'])
        dec_layer = nn.TransformerDecoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.dec = nn.TransformerDecoder(dec_layer, cfg['layers'])
        self.out = nn.Linear(d, vocab_size)
        self.sel = nn.Linear(d, 1) if select else None

    def encode(self, src, mask):
        return self.enc(self.emb(src) + self.pos_s[:, :src.size(1)], src_key_padding_mask=~mask)

    def forward(self, memory, src_mask, tgt, tgt_mask):
        n = tgt.size(1)
        h = self.dec(self.emb_t(tgt) + self.pos_t[:, :n], memory,
                     tgt_mask=tgt_mask[:n, :n], memory_key_padding_mask=~src_mask)
        return self.out(h)


def lcs_keep(src, tgt):
    n, m = len(src), len(tgt)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            dp[i][j] = dp[i + 1][j + 1] + 1 if src[i] == tgt[j] else max(dp[i + 1][j], dp[i][j + 1])
    keep = [0] * n
    i = j = 0
    while i < n and j < m:
        if src[i] == tgt[j] and dp[i][j] == dp[i + 1][j + 1] + 1:
            keep[i] = 1
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return keep


def load_rows(holdout, base):
    annotation_path = base / 'focus-annotation.json'
    if not annotation_path.exists():
        annotation_path = HERE / 'narration-standalone' / 'focus-annotation.json'
    annotations = json.load(open(annotation_path, encoding='utf8'))
    variants = {}
    for line in open(base / 'scale-pairs.jsonl', encoding='utf8'):
        row = json.loads(line)
        variants.setdefault(row['point'], []).append(row['tgt'])
    rows = []
    for session in annotations['sessions']:
        sess = session['session']
        for turn in session['turns']:
            bag = '；'.join(turn['known'] + turn['new'] + turn['literary'])
            new = '；'.join(turn['new'])
            targets = variants.get(turn['id']) or [turn['prose']]
            rows.append({'point': turn['id'], 'session': sess, 'facts': bag, 'new': new,
                         'targets': targets})
    points = {}
    for line in open(base / 'points.jsonl', encoding='utf8'):
        row = json.loads(line)
        points[row['id']] = row
    focus = {}
    for line in open(base / 'focus-rows-runtime.jsonl', encoding='utf8'):
        if line.strip():
            row = json.loads(line)
            focus[row['id']] = row['tgt']
    prose = {}
    for line in open(base / 'accepted-runtime.jsonl', encoding='utf8'):
        if line.strip():
            row = json.loads(line)
            prose.setdefault(row['turn'], []).append(row['prose'])
    for pid, row in points.items():
        if pid.startswith('cap') or pid not in focus or pid not in prose:
            continue
        session = pid.split('-')[0]
        rows.append({'point': pid, 'session': session, 'facts': row['facts'],
                     'new': focus[pid], 'targets': prose[pid]})
    return rows, holdout


def enc_rows(rows, vocab, device):
    xs = torch.zeros(len(rows), MAX_SRC, dtype=torch.long)
    xm = torch.zeros(len(rows), MAX_SRC, dtype=torch.bool)
    for i, r in enumerate(rows):
        ids = [vocab.get(c, 0) for c in r['facts'][:MAX_SRC]]
        xs[i, :len(ids)] = torch.tensor(ids)
        xm[i, :len(ids)] = True
    return xs.to(device), xm.to(device)


def _encode(rows, field, vocab, device, with_target=True, with_keep=False):
    xs = torch.zeros(len(rows), MAX_SRC, dtype=torch.long)
    xm = torch.zeros(len(rows), MAX_SRC, dtype=torch.bool)
    ys = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.long)
    ym = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.bool)
    ks = torch.zeros(len(rows), MAX_SRC)
    for i, r in enumerate(rows):
        ids = [vocab.get(c, 0) for c in r[field][:MAX_SRC]]
        xs[i, :len(ids)] = torch.tensor(ids)
        xm[i, :len(ids)] = True
        if with_target:
            tgt = [1] + [vocab.get(c, 0) for c in r['targets'][0][:MAX_TGT - 1]] + [2]
            ys[i, :len(tgt)] = torch.tensor(tgt)
            ym[i, :len(tgt)] = True
        if with_keep:
            keep = lcs_keep(r['facts'][:MAX_SRC], r['new'])
            ks[i, :len(keep)] = torch.tensor(keep, dtype=torch.float32)
    empty = ~xm.any(dim=1)
    if bool(empty.any()):
        xs[empty, 0] = 3
        xm[empty, 0] = True
    return xs.to(device), xm.to(device), ys.to(device), ym.to(device), ks.to(device)


def train_select(train, vocab, size, cfg, device):
    xs, xm, _, _, ks = _encode(train, 'facts', vocab, device, with_target=False, with_keep=True)
    net = EncDec(size, cfg, select=True).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    for _ in range(cfg['epochs']):
        memory = net.encode(xs, xm)
        logit = net.sel(memory).squeeze(-1)
        loss = F.binary_cross_entropy_with_logits(logit[xm], ks[xm])
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net


def train_gen(train, vocab, size, cfg, device):
    xs, xm, ys, ym, _ = _encode(train, 'new', vocab, device)
    net = EncDec(size, cfg).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    mask = torch.triu(torch.ones(MAX_TGT, MAX_TGT, device=device), diagonal=1).bool()
    for _ in range(cfg['epochs']):
        memory = net.encode(xs, xm)
        logits = net(memory, xm, ys[:, :-1], mask)
        loss = F.cross_entropy(logits[ym[:, 1:]], ys[:, 1:][ym[:, 1:]])
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net


def train_single(train, vocab, size, cfg, device):
    xs, xm = enc_rows(train, vocab, device)
    ys = torch.zeros(len(train), MAX_TGT + 1, dtype=torch.long)
    ym = torch.zeros(len(train), MAX_TGT + 1, dtype=torch.bool)
    for i, r in enumerate(train):
        tgt = [1] + [vocab.get(c, 0) for c in r['targets'][0][:MAX_TGT - 1]] + [2]
        ys[i, :len(tgt)] = torch.tensor(tgt)
        ym[i, :len(tgt)] = True
    ys, ym = ys.to(device), ym.to(device)
    net = EncDec(size, cfg).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    mask = torch.triu(torch.ones(MAX_TGT, MAX_TGT, device=device), diagonal=1).bool()
    for _ in range(cfg['epochs']):
        memory = net.encode(xs, xm)
        logits = net(memory, xm, ys[:, :-1], mask)
        loss = F.cross_entropy(logits[ym[:, 1:]], ys[:, 1:][ym[:, 1:]])
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net


def train_multi(train, vocab, size, cfg, device):
    xs, xm, ys, ym, ks = _encode(train, 'facts', vocab, device, with_keep=True)
    net = EncDec(size, cfg, select=True).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    mask = torch.triu(torch.ones(MAX_TGT, MAX_TGT, device=device), diagonal=1).bool()
    for _ in range(cfg['epochs']):
        memory = net.encode(xs, xm)
        logit = net.sel(memory).squeeze(-1)
        sel_loss = F.binary_cross_entropy_with_logits(logit[xm], ks[xm])
        logits = net(memory, xm, ys[:, :-1], mask)
        gen_loss = F.cross_entropy(logits[ym[:, 1:]], ys[:, 1:][ym[:, 1:]])
        loss = gen_loss + sel_loss
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net


def select_text(net, row, vocab, inv, device):
    ids = [vocab.get(c, 0) for c in row['facts'][:MAX_SRC]]
    x = torch.zeros(1, MAX_SRC, dtype=torch.long, device=device)
    m = torch.zeros(1, MAX_SRC, dtype=torch.bool, device=device)
    x[0, :len(ids)] = torch.tensor(ids, device=device)
    m[0, :len(ids)] = True
    with torch.no_grad():
        memory = net.encode(x, m)
        keep = (net.sel(memory).squeeze(-1)[0, :len(ids)].sigmoid() > 0.5).tolist()
    return ''.join(ch for ch, k in zip(row['facts'][:len(ids)], keep) if k)


def decode(net, src, vocab, inv, device):
    ids = [vocab.get(c, 0) for c in src[:MAX_SRC]]
    if not ids:
        ids = [3]
    x = torch.zeros(1, MAX_SRC, dtype=torch.long, device=device)
    m = torch.zeros(1, MAX_SRC, dtype=torch.bool, device=device)
    x[0, :len(ids)] = torch.tensor(ids, device=device)
    m[0, :len(ids)] = True
    with torch.no_grad():
        memory = net.encode(x, m)
        hist = torch.tensor([[1]], device=device)
        out, seen = [], {}
        for _ in range(MAX_TGT):
            h = net.dec(net.emb_t(hist) + net.pos_t[:, :hist.size(1)], memory,
                        memory_key_padding_mask=~m)
            logits = net.out(h[:, -1])
            history = hist[0].tolist()
            if len(history) >= 2:
                for banned in seen.get((history[-2], history[-1]), ()):
                    logits[0, banned] = -1e9
            tok = int(logits.argmax(-1)[0])
            if tok == 2:
                break
            if len(history) >= 2:
                seen.setdefault((history[-2], history[-1]), []).append(tok)
            out.append(tok)
            hist = torch.cat([hist, torch.tensor([[tok]], device=device)], dim=1)
    return ''.join(inv.get(t, '') for t in out)



def split_units(text):
    spans = []
    start = 0
    for match in re.finditer(r'[。；!?]', text):
        end = match.end()
        if text[start:end].strip():
            spans.append((start, end))
        start = end
    if start < len(text) and text[start:].strip():
        spans.append((start, len(text)))
    return spans


def unit_keeps(text, spans, new):
    new_bg = {(new[i], new[i + 1]) for i in range(len(new) - 1)}
    keeps = []
    for start, end in spans:
        unit = text[start:end]
        bg = {(unit[i], unit[i + 1]) for i in range(len(unit) - 1)}
        ratio = len(bg & new_bg) / max(1, len(bg))
        keeps.append(1.0 if ratio >= 0.3 else 0.0)
    return keeps


class UnitSel(nn.Module):
    def __init__(self, vocab_size, cfg):
        super().__init__()
        d = cfg['d']
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos = nn.Parameter(torch.zeros(1, MAX_SRC, d))
        layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(layer, cfg['layers'])
        self.head = nn.Linear(d, 1)

    def encode(self, src, mask):
        return self.enc(self.emb(src) + self.pos[:, :src.size(1)], src_key_padding_mask=~mask)


def train_unitsel(train, vocab, size, cfg, device):
    net = UnitSel(size, cfg).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    xs, xm, _, _, _ = _encode(train, 'facts', vocab, device, with_target=False)
    spans = [split_units(r['facts'][:MAX_SRC]) for r in train]
    labels = [unit_keeps(r['facts'][:MAX_SRC], sp, r['new']) for r, sp in zip(train, spans)]
    for _ in range(cfg['epochs']):
        memory = net.encode(xs, xm)
        loss = torch.zeros((), device=device)
        count = 0
        for i, sp in enumerate(spans):
            if not sp:
                continue
            vecs = torch.stack([memory[i, s:e].mean(0) for s, e in sp])
            logits = net.head(vecs).squeeze(-1)
            target = torch.tensor(labels[i], device=device)
            loss = loss + F.binary_cross_entropy_with_logits(logits, target)
            count += 1
        loss = loss / max(1, count)
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net


def select_units(net, row, vocab, device):
    text = row['facts'][:MAX_SRC]
    ids = [vocab.get(c, 0) for c in text]
    x = torch.zeros(1, MAX_SRC, dtype=torch.long, device=device)
    m = torch.zeros(1, MAX_SRC, dtype=torch.bool, device=device)
    if not ids:
        ids = [3]
    x[0, :len(ids)] = torch.tensor(ids, device=device)
    m[0, :len(ids)] = True
    sp = split_units(text)
    with torch.no_grad():
        memory = net.encode(x, m)
        if not sp:
            return ''
        vecs = torch.stack([memory[0, s:e].mean(0) for s, e in sp])
        keep = (net.head(vecs).squeeze(-1).sigmoid() > 0.5).tolist()
    return '。'.join(text[s:e].strip('。；') for (s, e), k in zip(sp, keep) if k)


def selection_prf(pred, new):
    from collections import Counter
    pc = Counter(pred)
    nc = Counter(new)
    hit = sum(min(pc[c], nc[c]) for c in nc)
    return (hit / max(1, len(pred)), hit / max(1, len(new)))


def run_arch(size, cfg, train, test, device, selection='char', ckpt_dir=None):
    chars = sorted({c for r in train for c in r['facts'] + r['new'] + ''.join(r['targets'])})
    vocab = {c: i + 3 for i, c in enumerate(chars)}
    inv = {i: c for c, i in vocab.items()}
    nv = len(chars) + 3
    results = {}
    single = train_single(train, vocab, nv, cfg, device)
    sel = train_unitsel(train, vocab, nv, cfg, device) if selection == 'unit' else train_select(train, vocab, nv, cfg, device)
    gen = train_gen(train, vocab, nv, cfg, device)
    multi = train_multi(train, vocab, nv, cfg, device)
    arms = {'single': single, 'pipeline': (sel, gen), 'multi': multi,
            'pipeline-oracle': ('oracle', gen)}
    if ckpt_dir:
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        torch.save({'chars': chars, 'cfg': cfg, 'selection': selection,
                    'single': single.state_dict(), 'sel': sel.state_dict(),
                    'gen': gen.state_dict(), 'multi': multi.state_dict()},
                   str(ckpt_dir / f'{size}.pt'))
    for arm, net in arms.items():
        preds, refs = [], []
        p_scores, r_scores = [], []
        for row in test:
            if arm == 'pipeline':
                selected = (select_units(sel, row, vocab, device) if selection == 'unit'
                            else select_text(sel, row, vocab, inv, device))
                p, r = selection_prf(selected, row['new'])
                p_scores.append(p); r_scores.append(r)
                pred = decode(gen, selected, vocab, inv, device)
            elif arm == 'pipeline-oracle':
                selected = row['new']
                pred = decode(gen, selected, vocab, inv, device)
            else:
                pred = decode(net, row['facts'], vocab, inv, device)
            preds.append(pred)
            refs.append(max(difflib.SequenceMatcher(None, pred, tgt).ratio() for tgt in row['targets']))
        results[arm] = {'sim': round(statistics.mean(refs), 3),
                        'preds': [{'point': row['point'], 'pred': pred,
                                   'sim': round(sim, 3)}
                                  for row, pred, sim in zip(test, preds, refs)],
                        'params': sum(p.numel() for module in
                                      ([net] if isinstance(net, nn.Module) else [m for m in net if isinstance(m, nn.Module)])
                                      for p in module.parameters()),
                        'selP': round(statistics.mean(p_scores), 3) if p_scores else None,
                        'selR': round(statistics.mean(r_scores), 3) if r_scores else None,
                        'samples': [{'point': row['point'], 'pred': pred[:80]}
                                    for row, pred in list(zip(test, preds))[:2]]}
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--holdout', default='E,n2')
    ap.add_argument('--sizes', default='0.1M,1M')
    ap.add_argument('--data-dir', default=None)
    ap.add_argument('--selection', choices=['char', 'unit'], default='char')
    ap.add_argument('--ckpt-dir', default=None)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    base = Path(args.data_dir).resolve() if args.data_dir else DATA
    rows, holdout = load_rows([h.strip() for h in args.holdout.split(',') if h.strip()], base)
    train = [r for r in rows if r['session'] not in holdout]
    test = [r for r in rows if r['session'] in holdout]
    out = {'device': str(device), 'train': len(train), 'test': len(test),
           'holdout': holdout, 'runs': {}}
    for name in args.sizes.split(','):
        torch.manual_seed(0)
        out['runs'][name] = run_arch(name, CONFIGS[name], train, test, device, args.selection,
                                   Path(args.ckpt_dir) if args.ckpt_dir else None)
        print(json.dumps({name: {k: v for k, v in out['runs'][name].items() if k != 'samples'}},
                         ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
