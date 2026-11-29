# -*- coding: utf-8 -*-
"""N53: does the semantic existence head use entity names, and does renaming
augmentation buy invariance? Probe on the env/info head architecture
(MiniRBT-H256) with a scenario-grouped split and two unseen name maps."""
import hashlib
import json
import os
import random
import re
from pathlib import Path

import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
DATA = ROOT / 'artifacts/goal/micro-workflow/semantic-existence.jsonl'
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'
HERE = Path(__file__).resolve().parent
FIELDS = ['env', 'info']
MAXLEN = 512
SEEDS = [20261129, 20261130, 20261201]
EPOCHS = 15
BATCH = 8


class One(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.head = nn.Linear(self.bert.config.hidden_size, 2)

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.head(cls)


def pref(row):
    return '-'.join(row['rowId'].split('-')[:2])


def split(rows):
    test = [r for r in rows if int(hashlib.md5(pref(r).encode()).hexdigest(), 16) % 4 == 0]
    train = [r for r in rows if r not in test]
    return train, test


POOL = list('青白乌银淡厚轻窄宽半暖冷干湿木石竹铁灰红漆藤金玉水云山海风雨雪松柏梅兰菊'
            '灯匣环牌壶囊尺盒瓶绳钩箱册杖席罩钟鼎盏屏帘帐桥塔楼仓港码头岸滩湾堤闸井泉溪河'
            '湖池塘园院墙门柱梁阶台坪场屋棚窖坊铺市巷街径路站亭阁')


def name_maps():
    world = json.load(open(WORLD, encoding='utf8'))
    chars = [v['name'] for v in world['initial']['characters'].values()]
    items = [v['name'] for v in world['initial']['items'].values()]
    locs = [v['name'] for v in world['initial']['locations'].values()]
    nouns = sorted({re.sub(r'^[^的]{1,5}的', '', x) if '的' in x else x for x in items})
    olds = chars + nouns + locs
    old_set = set(olds)

    def make(seed):
        rng = random.Random(seed)
        used, mapping = set(), {}
        for old in olds:
            for _ in range(20000):
                cand = ''.join(rng.choice(POOL) for _ in range(len(old)))
                if cand in used or cand in old_set or any(o in cand for o in old_set):
                    continue
                used.add(cand)
                mapping[old] = cand
                break
            else:
                raise RuntimeError('name pool exhausted')
        return mapping

    return make(1), make(2)


def renamer(mapping):
    order = sorted(mapping, key=len, reverse=True)
    pattern = re.compile('|'.join(re.escape(k) for k in order))

    def apply(text):
        return pattern.sub(lambda m: mapping[m.group(0)], text)
    return apply


def encode(tok, texts, device):
    enc = tok(texts, truncation=True, max_length=MAXLEN, padding=True, return_tensors='pt')
    return enc['input_ids'].to(device), enc['attention_mask'].to(device)


def train_model(tok, rows, field, device, seed):
    model = One().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    lossf = nn.CrossEntropyLoss()
    texts = [r['text'] for r in rows]
    labels = [int(r['label']) for r in rows]
    idx = list(range(len(texts)))
    random.seed(seed)
    torch.manual_seed(seed)
    for epoch in range(EPOCHS):
        random.shuffle(idx)
        model.train()
        for start in range(0, len(idx), BATCH):
            batch = idx[start:start + BATCH]
            ids, mask = encode(tok, [texts[i] for i in batch], device)
            y = torch.tensor([labels[i] for i in batch], device=device)
            opt.zero_grad()
            loss = lossf(model(ids, mask), y)
            loss.backward()
            opt.step()
    return model


@torch.no_grad()
def predict(model, tok, texts, device):
    model.eval()
    probs, preds = [], []
    for start in range(0, len(texts), 16):
        ids, mask = encode(tok, texts[start:start + 16], device)
        logits = model(ids, mask)
        p = torch.softmax(logits, -1)[:, 1]
        probs.extend(float(x) for x in p.cpu())
        preds.extend(int(x) for x in (p > 0.5).cpu())
    return preds, probs


def stats(labels, preds, probs):
    acc = sum(int(p == y) for p, y in zip(preds, labels)) / len(labels)
    pos = [i for i, y in enumerate(labels) if y == 1]
    neg = [i for i, y in enumerate(labels) if y == 0]
    recall_pos = sum(preds[i] for i in pos) / max(1, len(pos))
    recall_neg = sum(1 - preds[i] for i in neg) / max(1, len(neg))
    return {'n': len(labels), 'pos': len(pos), 'neg': len(neg), 'acc': round(acc, 3),
            'recallPos': round(recall_pos, 3), 'recallNeg': round(recall_neg, 3),
            'probMean': round(sum(probs) / len(probs), 3)}


def main():
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    tok = BertTokenizer.from_pretrained(SNAP)
    rows = [json.loads(l) for l in open(DATA, encoding='utf8') if l.strip()]
    train_all, test = split(rows)
    map_a, map_b = name_maps()
    rename_a, rename_b = renamer(map_a), renamer(map_b)
    report = {'device': device, 'seeds': SEEDS, 'epochs': EPOCHS, 'batch': BATCH,
              'split': {'train': len(train_all), 'test': len(test)},
              'testGroups': sorted({pref(r) for r in test}), 'data': {}}
    texts_by_field, labels_by_field = {}, {}
    for field in FIELDS:
        tr = [r for r in train_all if r['field'] == field]
        te = [r for r in test if r['field'] == field]
        labels_by_field[field] = [int(r['label']) for r in te]
        texts_by_field[field] = {'original': [r['text'] for r in te],
                                 'renamedA': [rename_a(r['text']) for r in te],
                                 'renamedB': [rename_b(r['text']) for r in te]}
        lengths = {k: [len(tok(t)['input_ids']) for t in v] for k, v in texts_by_field[field].items()}
        report['data'][field] = {'trainRows': len(tr), 'trainPos': sum(int(r['label']) for r in tr),
                                 'testRows': len(te), 'testPos': sum(labels_by_field[field]),
                                 'lengthMean': {k: round(sum(v) / len(v), 1) for k, v in lengths.items()},
                                 'truncated': {k: sum(1 for x in v if x >= MAXLEN) for k, v in lengths.items()}}
    runs = []
    for seed in SEEDS:
        for field in FIELDS:
            tr = [r for r in train_all if r['field'] == field]
            texts = texts_by_field[field]
            labels = labels_by_field[field]
            arms = {'baseline': tr, 'duplicate': tr + tr,
                    'augment': tr + [{**r, 'text': rename_a(r['text'])} for r in tr]}
            for arm, arm_rows in arms.items():
                model = train_model(tok, arm_rows, field, device, seed)
                res = {}
                base_pred = None
                for key, tt in texts.items():
                    preds, probs = predict(model, tok, tt, device)
                    res[key] = stats(labels, preds, probs)
                    if key == 'original':
                        base_pred = preds
                    else:
                        res[key]['flipVsOriginal'] = round(
                            sum(1 for a, b in zip(base_pred, preds) if a != b) / len(preds), 3)
                runs.append({'seed': seed, 'field': field, 'arm': arm, **res})
    agg = {}
    for field in FIELDS:
        for arm in ('baseline', 'duplicate', 'augment'):
            sub = [r for r in runs if r['field'] == field and r['arm'] == arm]
            agg[f'{field}/{arm}'] = {}
            for key, metric in (('original', 'acc'), ('renamedA', 'acc'), ('renamedB', 'acc'),
                                ('renamedB', 'flipVsOriginal'), ('renamedB', 'recallPos'),
                                ('renamedB', 'recallNeg')):
                vals = [r[key][metric] for r in sub]
                agg[f'{field}/{arm}'][f'{key}.{metric}'] = {
                    'mean': round(sum(vals) / len(vals), 3), 'min': min(vals), 'max': max(vals)}
    report['runs'] = runs
    report['aggregate'] = agg
    (HERE / 'summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(agg, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
