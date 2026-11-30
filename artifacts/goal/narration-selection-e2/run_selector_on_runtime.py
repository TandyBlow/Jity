# -*- coding: utf-8 -*-
"""Run the E2 int8 selector on constrained-pipeline SceneFact texts.

Purpose: after the text-overlap measurement, check whether the trained
selector assigns the intended class to each runtime fact kind (result -> must,
scene material -> optional, intent/metadata -> forbidden). Analysis only.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import onnxruntime as ort
from transformers import BertTokenizerFast

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
ONNX = ROOT / '.local/selector-final/selector-minirbt-int8.onnx'
GAP = ROOT / '.local/e2-gap/scene-facts.json'
LABELS = ['must', 'optional', 'forbidden']


def predict(session, tok, pairs, batch=16):
    out = []
    for start in range(0, len(pairs), batch):
        chunk = pairs[start:start + batch]
        enc = tok([p for p, _ in chunk], padding=True, truncation=True, max_length=192, return_tensors='np')
        logits = session.run(['logits'], {'input_ids': enc['input_ids'].astype(np.int64),
                                          'attention_mask': enc['attention_mask'].astype(np.int64)})[0]
        out.extend(LABELS[i] for i in logits.argmax(-1).tolist())
    return out


def main():
    tok = BertTokenizerFast.from_pretrained(SNAP)
    session = ort.InferenceSession(str(ONNX), providers=['CPUExecutionProvider'])
    # 1) sanity: labeled brief fragments (final model trained on all of them).
    labels = []
    for name in ('labels-abn.jsonl', 'labels-abn2.jsonl', 'labels-abn3.jsonl'):
        for line in (HERE / name).read_text(encoding='utf-8').splitlines():
            if line.strip():
                labels.append(json.loads(line))
    pairs, gold = [], []
    for rec in labels:
        for fact in rec['facts']:
            pairs.append((f"玩家输入：{rec['input']}\n片段：{fact['text']}", fact['text']))
            gold.append(fact['select'])
    sanity = predict(session, tok, pairs)
    agree = sum(1 for a, b in zip(sanity, gold) if a == b) / len(gold)
    # 2) runtime facts.
    rows = json.loads(GAP.read_text(encoding='utf-8'))
    by_kind = defaultdict(Counter)
    pairs2 = []
    for row in rows:
        if row.get('error'):
            continue
        for fact in row['facts']:
            pairs2.append((f"玩家输入：{row['input']}\n片段：{fact['text']}", fact['kind']))
    preds2 = predict(session, tok, [(p, k) for p, k in pairs2])
    for (text, kind), label in zip(pairs2, preds2):
        by_kind[kind][label] += 1
    report = {
        'sanityAgreementOnLabeledFragments': round(agree, 3),
        'labeledFragments': len(gold),
        'runtimeFacts': len(preds2),
        'byKind': {kind: dict(counter) for kind, counter in by_kind.items()},
    }
    (HERE / 'selector-runtime-probe.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
