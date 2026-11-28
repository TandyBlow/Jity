# -*- coding: utf-8 -*-
"""N48: export the 99K frame model to ONNX, check parity with PyTorch and
measure CPU latency and file size."""
import json
import random
import sys
import time

import numpy as np
import onnxruntime as ort
import torch

sys.path.insert(0, '.')
from train_frame_model import Net, PATTERN_NAMES, encode

HERE = __import__('pathlib').Path(__file__).resolve().parent
MAX_LEN = 384


def load_model():
    ckpt = torch.load(HERE / 'frames-neural-small.pt', map_location='cpu', weights_only=False)
    net = Net(ckpt['vocab_size'], len(PATTERN_NAMES), d=48, layers=2, ff=128)
    net.load_state_dict(ckpt['state_dict'])
    net.eval()
    return net, ckpt['vocab']


def main():
    net, vocab = load_model()
    from frames_neural_annotation import load_e51, to_model_row
    real = [json.loads(l) for l in open(HERE / 'frames-real-fitted.jsonl', encoding='utf8') if l.strip()]
    points = sorted({r['point'] for r in real})
    rng = random.Random(0)
    rng.shuffle(points)
    hold = set(points[:8])
    test = [to_model_row(r) for r in real if r['point'] in hold]
    test = [r for r in test if r]

    sample = test[0]
    ids = [vocab.get(c, 1) for c in sample['text'][:MAX_LEN]]
    x = torch.zeros(1, MAX_LEN, dtype=torch.long)
    mask = torch.zeros(1, MAX_LEN, dtype=torch.bool)
    x[0, :len(ids)] = torch.tensor(ids)
    mask[0, :len(ids)] = True

    onnx_path = HERE / 'frames-neural-small.onnx'
    torch.onnx.export(
        net, (x, mask), str(onnx_path),
        input_names=['x', 'mask'], output_names=['pattern', 'start', 'end'],
        dynamic_axes={'x': {1: 'len'}, 'mask': {1: 'len'}},
        opset_version=17,
    )
    sess = ort.InferenceSession(str(onnx_path), providers=['CPUExecutionProvider'])

    agree = total = 0
    for row in test[:10]:
        ids = [vocab.get(c, 1) for c in row['text'][:MAX_LEN]]
        xt = torch.zeros(1, MAX_LEN, dtype=torch.long)
        mt = torch.zeros(1, MAX_LEN, dtype=torch.bool)
        xt[0, :len(ids)] = torch.tensor(ids)
        mt[0, :len(ids)] = True
        with torch.no_grad():
            p1, s1, e1 = net(xt, mt)
        p2, s2, e2 = sess.run(None, {'x': xt.numpy(), 'mask': mt.numpy()})
        total += 1 + len(row['roles']) * 2
        agree += int(p1.argmax(1).item() == int(np.argmax(p2, 1)[0]))
        for j in range(len(row['roles'])):
            agree += int(s1[0, j, :len(row['text'])].argmax().item() == int(np.argmax(s2[0, j, :len(row['text'])])))
            agree += int(e1[0, j, :len(row['text'])].argmax().item() == int(np.argmax(e2[0, j, :len(row['text'])])))

    def bench(fn, n=30):
        fn()
        start = time.perf_counter()
        for _ in range(n):
            fn()
        return (time.perf_counter() - start) / n * 1000

    with torch.no_grad():
        torch_ms = bench(lambda: net(x, mask))
    ort_ms = bench(lambda: sess.run(None, {'x': x.numpy(), 'mask': mask.numpy()}))
    out = {'onnxBytes': onnx_path.stat().st_size,
           'torchBytes': (HERE / 'frames-neural-small.pt').stat().st_size,
           'parity': f'{agree}/{total}', 'torchMs': round(torch_ms, 2), 'ortMs': round(ort_ms, 2),
           'params': sum(p.numel() for p in net.parameters())}
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'frames-onnx-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
