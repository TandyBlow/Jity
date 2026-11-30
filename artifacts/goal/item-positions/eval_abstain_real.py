# -*- coding: utf-8 -*-
"""S55 real-text abstention check: facts that name an item without any transfer
verb must not produce a move. Slice definition uses a verb list; the labels
come from that slice construction, not from the program position stage.

Reads the normalized T111 sessions (artifacts/goal/real-runs/sessions/*.jsonl),
builds (fact clause, item, every container) pairs and reports the share of
clauses where the trained pair model predicts any container with p >= 0.5.
"""
import glob
import json
import os
import re
from pathlib import Path

import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
MODEL = ROOT / '.local/item-positions/item-pair-minirbt.pt'
MAXLEN = 192
TRANSFER = re.compile(r'拿|捡|拾|收|塞|放|摆|搁|挂|戴|递给|交给|装进|放进|插进|掏出|取出|夺|抢|扔|丢|藏|别在|系上|解开|取下|摘下|拎|揣')


class Head(nn.Module):
    """Same shape as train_minirbt_pairs.Head; needed to unpickle the module."""

    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 2)


def containers_and_items():
    world = json.loads((ROOT / 'frontend/public/worlds/dragon-raja-free-day.world.json').read_text(encoding='utf-8'))
    initial = world.get('initial') or world
    containers = []
    for cid, row in (initial.get('locations') or {}).items():
        containers.append({'id': cid, 'name': row.get('name') or cid, 'kind': 'location'})
    for iid, row in (initial.get('items') or {}).items():
        if row.get('slots'):
            containers.append({'id': iid, 'name': row.get('name') or iid, 'kind': 'item'})
    for cid, row in (initial.get('characters') or {}).items():
        containers.append({'id': cid, 'name': row.get('name') or cid, 'kind': 'character'})
    items = {iid: row.get('name') or iid for iid, row in (initial.get('items') or {}).items()}
    return containers, items


def main():
    tok = BertTokenizer.from_pretrained(SNAP)
    head = torch.load(MODEL, map_location='cpu', weights_only=False)
    head.eval()
    containers, items = containers_and_items()
    clauses = []
    for path in sorted(glob.glob(str(ROOT / 'artifacts/goal/real-runs/sessions/*.jsonl'))):
        for line in open(path, encoding='utf-8'):
            if not line.strip():
                continue
            turn = json.loads(line)
            text = str((turn.get('narration') or {}).get('prompt') or '')
            marker = text.find('这一回合的结算结果：')
            body = text[marker + len('这一回合的结算结果：'):] if marker >= 0 else ''
            for clause in re.split(r'[；。\n]', body):
                clause = clause.strip()
                if not clause or TRANSFER.search(clause):
                    continue
                named = [iid for iid, name in items.items() if len(name) >= 2 and name in clause]
                for iid in named:
                    clauses.append({'source': os.path.basename(path), 'turn': turn.get('id'),
                                    'clause': clause[:120], 'item': iid})
    if not clauses:
        print(json.dumps({'clauses': 0}))
        return
    hits = 0
    valid_hits = 0
    examples = []
    with torch.no_grad():
        for row in clauses:
            texts = [f"事实：{row['clause']}\n物品：{items[row['item']]}\n容器：{c['name']}（{c['kind']}）" for c in containers]
            enc = tok(texts, padding=True, truncation=True, max_length=MAXLEN, return_tensors='pt')
            logits = head.bert(input_ids=enc['input_ids'], attention_mask=enc['attention_mask']).last_hidden_state[:, 0]
            probs = torch.softmax(head.out(logits), dim=1)[:, 1]
            best = float(probs.max())
            row['maxProb'] = round(best, 3)
            row['best'] = containers[int(probs.argmax())]['id']
            if best >= 0.5:
                hits += 1
                if row['best'] not in (row['item'],):
                    valid_hits += 1
                if len(examples) < 8:
                    examples.append(row)
    out = {'clauses': len(clauses), 'uniqueClauses': len({(c['clause'], c['item']) for c in clauses}),
           'predictedMove': hits, 'selfOrSamePredicted': hits - valid_hits,
           'validMovePredicted': valid_hits,
           'abstainRate': round(1 - valid_hits / len(clauses), 3), 'examples': examples}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
