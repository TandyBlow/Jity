"""S49: export the T56 update head to ONNX int8 for the browser gate arm.

The encoder is shared MiniRBT; only the update head is exported. Parity is
checked on the 60 character-held-out rows against the PyTorch checkpoint.
"""
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
CHECKPOINT = ROOT / '.local/micro-heads/psyche-update.pt'
OUT = ROOT / 'frontend/public/micro/sanity-update-int8.onnx'
ROWS = Path('D:/others/Jity/artifacts/goal/psyche-transition/rows.jsonl')
MAXLEN = 128


class UpdateOnly(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.update = nn.Linear(self.bert.config.hidden_size, 2)

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.update(cls)


def text_of(row):
    base = row['baseline']
    return (f"人格：{base['personality']} 理智：{base['sanity']}"
            f" 关系：{base.get('relationships', '')} 事件：{row['event']}")


def main():
    tok = BertTokenizer(vocab_file=str(SNAP / 'vocab.txt'))
    state = torch.load(CHECKPOINT, map_location='cpu')
    model = UpdateOnly()
    model.load_state_dict({key: value for key, value in state.items()
                           if key.startswith('bert.') or key.startswith('update.')})
    model.eval()
    enc = tok('测试', truncation=True, padding='max_length', max_length=MAXLEN)
    ids = torch.tensor([enc['input_ids']])
    mask = torch.tensor([enc['attention_mask']])
    raw = ROOT / '.local/micro-heads/sanity-update.onnx'
    torch.onnx.export(model, (ids, mask), raw,
                      input_names=['input_ids', 'attention_mask'], output_names=['logits'],
                      dynamic_axes={'input_ids': {0: 'batch', 1: 'len'}, 'attention_mask': {0: 'batch', 1: 'len'}},
                      opset_version=17)
    from onnxruntime.quantization import QuantType, quantize_dynamic
    quantize_dynamic(str(raw), str(OUT), weight_type=QuantType.QInt8, per_channel=True)

    import onnxruntime as ort
    session = ort.InferenceSession(str(OUT), providers=['CPUExecutionProvider'])
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    test = [row for row in rows if row['split'] == 'test']
    agree = 0
    correct = 0
    torch_pred, ort_pred = [], []
    with torch.no_grad():
        for row in test:
            enc = tok(text_of(row), truncation=True, padding='max_length', max_length=MAXLEN)
            x = torch.tensor([enc['input_ids']])
            m = torch.tensor([enc['attention_mask']])
            predicted = int(model(x, m).argmax(1))
            logits = session.run(None, {'input_ids': x.numpy().astype(np.int64),
                                        'attention_mask': m.numpy().astype(np.int64)})[0]
            quantized = int(np.argmax(logits[0]))
            torch_pred.append(predicted)
            ort_pred.append(quantized)
            agree += int(predicted == quantized)
            truth = 0 if row['judgment']['update'] == 'yes' else 1
            correct += int(quantized == truth)
    report = {'rows': len(test), 'parity': agree / len(test), 'int8_update_accuracy': correct / len(test),
              'raw_bytes': raw.stat().st_size, 'int8_bytes': OUT.stat().st_size}
    (HERE / 'export-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
