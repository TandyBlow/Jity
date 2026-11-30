# -*- coding: utf-8 -*-
"""Export the S55 item-pair head (MiniRBT CLS, 2 logits) to ONNX int8.

Same export shape as export_extraction_onnx.py: dynamic batch/length, per-channel
int8, fp32 parity check against torch on a sample pair.
"""
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

ROOT = Path('D:/others/Jity')
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
SRC = ROOT / '.local/item-positions/item-pair-minirbt.pt'
OUT = ROOT / '.local/item-positions'
PUBLIC = ROOT / 'frontend/public/micro'


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 2)

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.out(cls)


def main():
    tok = BertTokenizer.from_pretrained(SNAP)
    saved = torch.load(SRC, map_location='cpu', weights_only=False)
    model = Head()
    model.load_state_dict(saved.state_dict())
    model.eval()
    sample = '事实：路明非把急救包塞进胸袋（达到目的）。\n物品：急救包\n容器：路明非（人物）'
    enc = tok(sample, truncation=True, max_length=192)
    ids = torch.tensor([enc['input_ids']])
    mask = torch.tensor([enc['attention_mask']])
    with torch.no_grad():
        torch_logits = model(ids, mask).numpy()
    onnx_path = OUT / 'item-pair.onnx'
    torch.onnx.export(model, (ids, mask), onnx_path,
                      input_names=['input_ids', 'attention_mask'], output_names=['logits'],
                      dynamic_axes={'input_ids': {0: 'batch', 1: 'len'}, 'attention_mask': {0: 'batch', 1: 'len'}},
                      opset_version=17)
    import onnxruntime as ort
    fp32 = ort.InferenceSession(str(onnx_path), providers=['CPUExecutionProvider'])
    np_ids = ids.numpy().astype(np.int64)
    np_mask = mask.numpy().astype(np.int64)
    out32 = fp32.run(None, {'input_ids': np_ids, 'attention_mask': np_mask})[0]
    diff32 = float(np.abs(out32 - torch_logits).max())
    from onnxruntime.quantization import QuantType, quantize_dynamic
    int8 = OUT / 'item-pair-int8.onnx'
    quantize_dynamic(str(onnx_path), str(int8), weight_type=QuantType.QInt8, per_channel=True)
    sess8 = ort.InferenceSession(str(int8), providers=['CPUExecutionProvider'])
    out8 = sess8.run(None, {'input_ids': np_ids, 'attention_mask': np_mask})[0]
    diff8 = float(np.abs(out8 - torch_logits).max())
    PUBLIC.mkdir(parents=True, exist_ok=True)
    target = PUBLIC / 'item-pair-int8.onnx'
    target.write_bytes(int8.read_bytes())
    import hashlib
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    report = {'file': str(target), 'mb': round(target.stat().st_size / 1e6, 2), 'sha256': digest,
              'fp32MaxDiff': round(diff32, 6), 'int8MaxDiff': round(diff8, 4),
              'argmaxAgree': bool((out32.argmax() == out8.argmax()))}
    (OUT / 'export-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
