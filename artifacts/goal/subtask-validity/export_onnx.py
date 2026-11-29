"""S52: export the T59 subtask-validity head to ONNX int8."""
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
CHECKPOINT = ROOT / '.local/micro-heads/subtask-validity.pt'
OUT = ROOT / 'frontend/public/micro/subtask-validity-int8.onnx'
ROWS = Path('D:/others/Jity/artifacts/goal/subtask-validity/rows.jsonl')
LABELS = ['valid', 'restatement', 'wrong_owner', 'parent_conflict']
MAXLEN = 160


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, len(LABELS))

    def forward(self, ids, mask):
        return self.out(self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0])


def text_of(row):
    proposal = row['proposal']
    return (f"父任务：{row['parentGoal']} 状态：{row['state']} 事件：{row['event']}"
            f" 提议：{proposal['subtask']} 执行者：{proposal['owner']}")


def main():
    tok = BertTokenizer(vocab_file=str(SNAP / 'vocab.txt'))
    model = Head()
    model.load_state_dict(torch.load(CHECKPOINT, map_location='cpu'))
    model.eval()
    enc = tok('测试', truncation=True, padding='max_length', max_length=MAXLEN)
    ids = torch.tensor([enc['input_ids']])
    mask = torch.tensor([enc['attention_mask']])
    raw = ROOT / '.local/micro-heads/subtask-validity.onnx'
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
    agree = correct = 0
    with torch.no_grad():
        for row in test:
            enc = tok(text_of(row), truncation=True, padding='max_length', max_length=MAXLEN)
            x = torch.tensor([enc['input_ids']])
            m = torch.tensor([enc['attention_mask']])
            torch_pred = int(model(x, m).argmax(1))
            logits = session.run(None, {'input_ids': x.numpy().astype(np.int64),
                                        'attention_mask': m.numpy().astype(np.int64)})[0]
            quantized = int(np.argmax(logits[0]))
            agree += int(torch_pred == quantized)
            correct += int(LABELS[quantized] == row['judgment']['label'])
    report = {'rows': len(test), 'parity': agree / len(test), 'int8_accuracy': correct / len(test),
              'int8_bytes': OUT.stat().st_size}
    (HERE / 'export-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
