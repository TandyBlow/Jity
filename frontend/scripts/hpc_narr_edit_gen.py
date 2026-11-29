# -*- coding: utf-8 -*-
"""HPC: contextual edit tagger vs free-generation seq2seq at several sizes.

Same clause pairs (source text -> gold clause), grouped split by point.
Reports character similarity, exact match, length ratio and the copy baseline.
"""
import argparse
import difflib
import json
import random
import statistics
from collections import Counter
from pathlib import Path

ROOT_DATA = ''
import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_SRC = 1024
MAX_TGT = 200
MAX_SPAN = 4

CONFIGS = {
    '0.1M': {'d': 64, 'layers': 1, 'ff': 128, 'epochs': 300, 'lr': 3e-3},
    '1M': {'d': 160, 'layers': 2, 'ff': 384, 'epochs': 200, 'lr': 1.5e-3},
    '5M': {'d': 320, 'layers': 3, 'ff': 768, 'epochs': 120, 'lr': 8e-4},
    '10M': {'d': 448, 'layers': 4, 'ff': 1024, 'epochs': 80, 'lr': 5e-4},
    '30M': {'d': 768, 'layers': 6, 'ff': 2048, 'epochs': 40, 'lr': 2e-4, 'minibatch': True},
}


def load_pairs(path, holdout=None, test_source=None):
    rows = [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]
    if holdout:
        train = [r for r in rows if r.get('session') != holdout]
        test = [r for r in rows if r.get('session') == holdout]
    else:
        points = sorted({r['point'] for r in rows})
        rng = random.Random(0)
        rng.shuffle(points)
        test_points = set(points[:4])
        train = [r for r in rows if r['point'] not in test_points]
        test = [r for r in rows if r['point'] in test_points]
    if test_source:
        test = [r for r in test if r.get('source') == test_source]
    return rows, train, test


def edit_labels(src, tgt):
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
    return dels, ins


class Tagger(nn.Module):
    def __init__(self, vocab_size, n_ins, cfg):
        super().__init__()
        d = cfg['d']
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.role_emb = nn.Embedding(2, d)
        layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(layer, cfg['layers'])
        self.del_head = nn.Linear(d, 1)
        self.ins_head = nn.Linear(d, n_ins)

    def forward(self, x, mask, role):
        h = self.enc(self.emb(x) + self.role_emb(role), src_key_padding_mask=~mask)
        return self.del_head(h).squeeze(-1), self.ins_head(h)


class Seq2Seq(nn.Module):
    def __init__(self, vocab_size, cfg):
        super().__init__()
        d = cfg['d']
        self.emb_s = nn.Embedding(vocab_size, d, padding_idx=0)
        self.emb_t = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos_s = nn.Parameter(torch.zeros(1, MAX_SRC, d))
        self.pos_t = nn.Parameter(torch.zeros(1, MAX_TGT + 1, d))
        enc_layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(enc_layer, cfg['layers'])
        dec_layer = nn.TransformerDecoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.dec = nn.TransformerDecoder(dec_layer, cfg['layers'])
        self.out = nn.Linear(d, vocab_size)

    def encode(self, src, mask):
        return self.enc(self.emb_s(src) + self.pos_s[:, :src.size(1)], src_key_padding_mask=~mask)

    def forward(self, memory, src_mask, tgt, tgt_mask):
        h = self.dec(self.emb_t(tgt) + self.pos_t[:, :tgt.size(1)], memory,
                     tgt_mask=tgt_mask, memory_key_padding_mask=~src_mask)
        return self.out(h)





def params_of(net):
    return sum(p.numel() for p in net.parameters())


def run_family(family, cfg, train, test, device, length_control=False, ins_threshold=0.5,
               ins_whitelist=False):
    bos, eos = 1, 2
    chars = sorted({c for r in train for c in r['src'] + r['tgt']})
    vocab = {c: i + 3 for i, c in enumerate(chars)}
    size = len(chars) + 3
    inv = {i: c for c, i in vocab.items()}

    xs = torch.zeros(len(train), MAX_SRC, dtype=torch.long)
    xm = torch.zeros(len(train), MAX_SRC, dtype=torch.bool)
    for i, r in enumerate(train):
        ids = [vocab.get(c, 0) for c in r['src'][:MAX_SRC]]
        xs[i, :len(ids)] = torch.tensor(ids)
        xm[i, :len(ids)] = True

    if family == 'tagger':
        ins_counter = Counter()
        labels = [edit_labels(r['src'], r['tgt']) for r in train]
        for _, ins in labels:
            for text in ins:
                if text:
                    ins_counter[text] += 1
        ins_list = [t for t, _ in ins_counter.most_common(120)]
        if ins_whitelist:
            allowed = set('，。；、他她它已经了着的地得而但也又还把被和与是在没有不很就都只')
            ins_list = [t for t in ins_list if t and len(t) <= 4 and all(c in allowed for c in t)]
        ins_index = {t: i + 1 for i, t in enumerate(ins_list)}
        dl = torch.zeros(len(train), MAX_SRC)
        il = torch.zeros(len(train), MAX_SRC, dtype=torch.long)
        for i, (dels, ins) in enumerate(labels):
            n = min(len(dels), MAX_SRC)
            dl[i, :n] = torch.tensor([1.0 if b else 0.0 for b in dels[:n]])
            il[i, :n] = torch.tensor([ins_index.get(ins[k], 0) if k < len(ins) else 0 for k in range(n)])
        roles = torch.zeros(len(train), MAX_SRC, dtype=torch.long)
        for i, r in enumerate(train):
            al = min(r.get('action_len', 0), MAX_SRC)
            roles[i, :al] = 1
        net = Tagger(size, len(ins_list) + 1, cfg).to(device)
        opt = torch.optim.AdamW(net.parameters(), lr=cfg.get('lr', 3e-3), weight_decay=0.01)
        xs, xm, roles, dl, il = xs.to(device), xm.to(device), roles.to(device), dl.to(device), il.to(device)
        batch_t = 32 if cfg.get('minibatch') else len(train)
        for _ in range(cfg['epochs']):
            order = torch.randperm(len(train), device=device)
            for start in range(0, len(train), batch_t):
                idx = order[start:start + batch_t]
                keep = xm[idx]
                dlogit, ilogit = net(xs[idx], xm[idx], roles[idx])
                loss = F.binary_cross_entropy_with_logits(dlogit[keep], dl[idx][keep])
                loss = loss + F.cross_entropy(ilogit[keep], il[idx][keep])
                opt.zero_grad(); loss.backward(); opt.step()
        net.eval()
        xs = [len(r['src']) for r in train]
        ys = [len(r['tgt']) for r in train]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        denom = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom if denom else 0.0
        intercept = my - slope * mx
        preds = []
        with torch.no_grad():
            for r in test:
                ids = [vocab.get(c, 0) for c in r['src'][:MAX_SRC]]
                x = torch.zeros(1, MAX_SRC, dtype=torch.long, device=device)
                m = torch.zeros(1, MAX_SRC, dtype=torch.bool, device=device)
                x[0, :len(ids)] = torch.tensor(ids, device=device)
                m[0, :len(ids)] = True
                role = torch.zeros(1, MAX_SRC, dtype=torch.long, device=device)
                role[0, :min(r.get('action_len', 0), len(ids))] = 1
                dlogit, ilogit = net(x, m, role)
                dprob = dlogit[0, :len(ids)].sigmoid()
                probs = ilogit[0, :len(ids)].softmax(-1)
                conf, ip = probs.max(-1)
                insertions = [ins_list[tok - 1] if tok and float(conf[k]) >= ins_threshold else ''
                              for k, tok in enumerate(ip.tolist())]
                if length_control:
                    target = max(1, round(intercept + slope * len(r['src'])))
                    ins_len = sum(len(text) for text in insertions)
                    lo, hi = 0.0, 1.0
                    for _ in range(24):
                        t = (lo + hi) / 2
                        kept = int((dprob <= t).sum())
                        if kept + ins_len < target:
                            lo = t
                        else:
                            hi = t
                    dp = (dprob > (lo + hi) / 2).tolist()
                else:
                    dp = (dprob > 0.5).tolist()
                out = []
                for k, ch in enumerate(r['src'][:len(ids)]):
                    if insertions[k]:
                        out.append(insertions[k])
                    if not dp[k]:
                        out.append(ch)
                preds.append(''.join(out))
    else:
        points = sorted({r['point'] for r in train})
        val_points = set(points[::7]) if len(points) >= 7 else set()
        tr = [r for r in train if r['point'] not in val_points]
        va = [r for r in train if r['point'] in val_points]

        def encode(rows):
            xs_ = torch.zeros(len(rows), MAX_SRC, dtype=torch.long)
            xm_ = torch.zeros(len(rows), MAX_SRC, dtype=torch.bool)
            ys_ = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.long)
            ym_ = torch.zeros(len(rows), MAX_TGT + 1, dtype=torch.bool)
            for i, r in enumerate(rows):
                ids_ = [vocab.get(c, 0) for c in r['src'][:MAX_SRC]]
                xs_[i, :len(ids_)] = torch.tensor(ids_)
                xm_[i, :len(ids_)] = True
                tgt_ = [bos] + [vocab.get(c, 0) for c in r['tgt'][:MAX_TGT - 1]] + [eos]
                ys_[i, :len(tgt_)] = torch.tensor(tgt_)
                ym_[i, :len(tgt_)] = True
            return xs_.to(device), xm_.to(device), ys_.to(device), ym_.to(device)

        xs, xm, ys, ym = encode(tr)
        vx, vm, vy, vym = encode(va) if va else (None, None, None, None)
        net = Seq2Seq(size, cfg).to(device)
        opt = torch.optim.AdamW(net.parameters(), lr=cfg.get('lr', 3e-3), weight_decay=0.01)
        mask = torch.triu(torch.ones(MAX_TGT, MAX_TGT, device=device), diagonal=1).bool()
        best, best_state, patience = float('inf'), None, 0
        for epoch in range(cfg['epochs']):
            net.train()
            batch_s = 8 if cfg.get('minibatch') else len(tr)
            order = torch.randperm(len(tr), device=device)
            for start in range(0, len(tr), batch_s):
                idx = order[start:start + batch_s]
                memory = net.encode(xs[idx], xm[idx])
                logits = net(memory, xm[idx], ys[idx, :-1], mask)
                loss = F.cross_entropy(logits[ym[idx, 1:]], ys[idx, 1:][ym[idx, 1:]])
                opt.zero_grad(); loss.backward(); opt.step()
            if va and epoch % 10 == 0:
                net.eval()
                with torch.no_grad():
                    vmemory = net.encode(vx, vm)
                    vlogits = net(vmemory, vm, vy[:, :-1], mask)
                    vloss = F.cross_entropy(vlogits[vym[:, 1:]], vy[:, 1:][vym[:, 1:]])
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
                    h = net.dec(net.emb_t(hist) + net.pos_t[:, :hist.size(1)], memory,
                                memory_key_padding_mask=~m)
                    logits = net.out(h[:, -1])
                    history = hist[0].tolist()
                    if len(history) >= 2:
                        for banned in seen.get((history[-2], history[-1]), ()):
                            logits[0, banned] = -1e9
                    tok = int(logits.argmax(-1)[0])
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
    recalls = []
    for pred, r in zip(preds, test):
        action = r.get('action') or ''
        if not action:
            continue
        text = ''.join(ch for ch in pred if ch not in '，。；：、！？“”（）\n ')
        source = ''.join(ch for ch in action if ch not in '，。；：、！？“”（）\n ')
        pb = {text[i:i + 2] for i in range(len(text) - 1)}
        ab = {source[i:i + 2] for i in range(len(source) - 1)}
        recalls.append(len(pb & ab) / len(pb) if pb else 0.0)
    return {'family': family, 'params': params_of(net),
            'sim': round(statistics.mean(sims), 3),
            'simMulti': round(statistics.mean(sims_multi), 3),
            'testPoints': len(by_point),
            'copySim': round(statistics.mean(copy), 3),
            'inputRecall': round(statistics.mean(recalls), 3) if recalls else None,
            'exact': sum(1 for p, r in zip(preds, test) if p == r['tgt']),
            'lenRatio': round(statistics.mean(ratios), 2),
            'preds': preds,
            'samples': [{'src': r['src'][:40], 'tgt': r['tgt'], 'pred': p} for p, r in list(zip(preds, test))[:4]]}


def run_e2e(path, cfg, device):
    e2e = json.load(open(path, encoding='utf8'))
    rows, _, _ = load_pairs(ROOT_DATA)
    points = sorted({r['point'] for r in rows})
    results = []
    for point in points:
        train = [r for r in rows if r['point'] != point]
        chars = sorted({c for r in train for c in r['src'] + r['tgt']})
        vocab = {c: i + 3 for i, c in enumerate(chars)}
        inv = {i: c for c, i in vocab.items()}
        size = len(chars) + 3
        xs = torch.zeros(len(train), MAX_SRC, dtype=torch.long)
        xm = torch.zeros(len(train), MAX_SRC, dtype=torch.bool)
        ys = torch.zeros(len(train), MAX_TGT + 1, dtype=torch.long)
        ym = torch.zeros(len(train), MAX_TGT + 1, dtype=torch.bool)
        for i, r in enumerate(train):
            ids = [vocab.get(c, 0) for c in r['src'][:MAX_SRC]]
            xs[i, :len(ids)] = torch.tensor(ids); xm[i, :len(ids)] = True
            tgt = [1] + [vocab.get(c, 0) for c in r['tgt'][:MAX_TGT - 1]] + [2]
            ys[i, :len(tgt)] = torch.tensor(tgt); ym[i, :len(tgt)] = True
        xs, xm, ys, ym = xs.to(device), xm.to(device), ys.to(device), ym.to(device)
        net = Seq2Seq(size, cfg).to(device)
        opt = torch.optim.AdamW(net.parameters(), lr=cfg.get('lr', 3e-3), weight_decay=0.01)
        for _ in range(cfg['epochs']):
            mask = torch.triu(torch.ones(MAX_TGT, MAX_TGT, device=device), diagonal=1).bool()
            memory = net.encode(xs, xm)
            logits = net(memory, xm, ys[:, :-1], mask)
            loss = F.cross_entropy(logits[ym[:, 1:]], ys[:, 1:][ym[:, 1:]])
            opt.zero_grad(); loss.backward(); opt.step()
        net.eval()
        row = next(r for r in e2e if r['point'] == point)
        parts = []
        with torch.no_grad():
            for group in row['groups']:
                ids = [vocab.get(c, 0) for c in group[:MAX_SRC]]
                x = torch.zeros(1, MAX_SRC, dtype=torch.long, device=device)
                m = torch.zeros(1, MAX_SRC, dtype=torch.bool, device=device)
                x[0, :len(ids)] = torch.tensor(ids, device=device); m[0, :len(ids)] = True
                memory = net.encode(x, m)
                hist = torch.tensor([[1]], device=device)
                out = []
                seen_trigrams = {}
                for _ in range(MAX_TGT):
                    h = net.dec(net.emb_t(hist) + net.pos_t[:, :hist.size(1)], memory,
                                memory_key_padding_mask=~m)
                    logits = net.out(h[:, -1])
                    ids = hist[0].tolist()
                    if len(ids) >= 2:
                        banned = seen_trigrams.get(tuple(ids[-2:]), ())
                        for tok in banned:
                            logits[0, tok] = -1e9
                    tok = int(logits.argmax(-1)[0])
                    if tok == 2:
                        break
                    if len(ids) >= 2:
                        key = (ids[-2], ids[-1], tok)
                        seen_trigrams.setdefault((key[0], key[1]), []).append(tok)
                    out.append(tok)
                    hist = torch.cat([hist, torch.tensor([[tok]], device=device)], dim=1)
                parts.append(''.join(inv.get(t, '') for t in out))
        pred = '。'.join(parts) + '。'
        sim = difflib.SequenceMatcher(None, pred, row['gold']).ratio()
        results.append({'point': point, 'sim': round(sim, 3), 'groups': len(row['groups']),
                        'pred': pred, 'gold': row['gold']})
        print(json.dumps({'point': point, 'sim': round(sim, 3)}, ensure_ascii=False), flush=True)
    return {'e2e': True, 'points': len(results), 'meanSim': round(statistics.mean(r['sim'] for r in results), 3),
            'results': results}


def main():
    global ROOT_DATA
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--sizes', default='0.1M,1M,5M,10M')
    ap.add_argument('--families', default='tagger,seq2seq')
    ap.add_argument('--e2e', default=None)
    ap.add_argument('--holdout', default=None)
    ap.add_argument('--length-control', action='store_true')
    ap.add_argument('--ins-threshold', type=float, default=0.5)
    ap.add_argument('--ins-whitelist', action='store_true')
    ap.add_argument('--test-source', default=None)
    args = ap.parse_args()
    ROOT_DATA = args.data
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    torch.set_num_threads(8)
    if args.e2e:
        out = run_e2e(args.e2e, CONFIGS['0.1M'], torch.device('cuda' if torch.cuda.is_available() else 'cpu'))
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
        return
    rows, train, test = load_pairs(args.data, args.holdout, args.test_source)
    results = {'device': str(device), 'train': len(train), 'test': len(test),
               'points': len({r['point'] for r in rows}), 'runs': []}
    for name in args.sizes.split(','):
        cfg = CONFIGS[name]
        for family in args.families.split(','):
            torch.manual_seed(0)
            res = run_family(family, cfg, train, test, device, args.length_control, args.ins_threshold,
                             args.ins_whitelist)
            res['size'] = name
            # 段落指标：同一 point 的测试子句按顺序拼接，比较整段
            by_point = {}
            for r, pred in zip(test, res.pop('preds')):
                by_point.setdefault(r['point'], {'pred': [], 'tgt': []})
                by_point[r['point']]['pred'].append(pred)
                by_point[r['point']]['tgt'].append(r['tgt'])
            paras = []
            for point, parts in by_point.items():
                pred_para = '。'.join(parts['pred']) + '。'
                tgt_para = '。'.join(parts['tgt']) + '。'
                paras.append({'point': point, 'sim': round(difflib.SequenceMatcher(None, pred_para, tgt_para).ratio(), 3),
                              'pred': pred_para, 'tgt': tgt_para})
            res['paraSim'] = round(statistics.mean([p['sim'] for p in paras]), 3) if paras else None
            res['paragraphs'] = paras
            results['runs'].append(res)
            print(json.dumps({k: v for k, v in res.items() if k != 'samples'}, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
