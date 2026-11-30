# -*- coding: utf-8 -*-
"""Export the final E2 selector to int8 ONNX (run locally after fetching state).

Input: selector-final-state.pt (path-free, produced by train_selector_final.py).
Output: selector-minirbt-int8.onnx + export report (bytes, sha256).
"""
import hashlib
import json
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from train_selector_final import Selector  # noqa: E402


def main():
    state = torch.load(HERE / 'selector-final-state.pt', map_location='cpu', weights_only=True)
    model = Selector()
    model.load_state_dict(state)
    model.eval()
    dummy = (torch.randint(0, 1000, (1, 192)), torch.ones(1, 192, dtype=torch.long))
    out_dir = HERE.parents[2] / '.local' / 'selector-final'
    out_dir.mkdir(parents=True, exist_ok=True)
    fp32 = out_dir / 'selector-minirbt-fp32.onnx'
    torch.onnx.export(model, dummy, fp32, input_names=['input_ids', 'attention_mask'],
                      output_names=['logits'], dynamic_axes={'input_ids': {0: 'batch', 1: 'length'},
                                                             'attention_mask': {0: 'batch', 1: 'length'},
                                                             'logits': {0: 'batch'}}, opset_version=17)
    from onnxruntime.quantization import QuantType, quantize_dynamic
    int8 = out_dir / 'selector-minirbt-int8.onnx'
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8)
    digest = hashlib.sha256(int8.read_bytes()).hexdigest()
    report = {'fp32Bytes': fp32.stat().st_size, 'int8Bytes': int8.stat().st_size,
              'int8Sha256': digest}
    (HERE / 'selector-export-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
