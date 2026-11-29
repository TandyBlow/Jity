# -*- coding: utf-8 -*-
"""Assemble a fact-safe core (result-only model output) with state sentences
copied from src until the target length is reached."""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cores', default=str(ROOT / '.local' / 'model-eval' / 'v3-E-outputs.jsonl'))
    ap.add_argument('--out', default=str(HERE / 'v3-G-outputs.jsonl'))
    args = ap.parse_args()
    src = {r['id']: r for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/new-scene-narration/rows.jsonl', encoding='utf8'))}
    cores = [json.loads(l) for l in open(args.cores, encoding='utf8') if l.strip()]
    out = []
    for r in cores:
        s = src[r['id']]['src']
        state = s.split('。时间到了', 1)[1] if '。时间到了' in s else ''
        parts = [p.strip() for p in re.split(r'[。；]', state) if len(p.strip()) >= 4]
        text = r['text'].strip()
        for p in parts:
            if len(text) >= 85:
                break
            if p in text:
                continue
            cand = text + '。' + p if not text.endswith('。') else text + p + '。'
            if len(cand) <= 110 or len(text) < 85:
                text = cand
        out.append({'id': r['id'], 'text': text})
    Path(args.out).write_text(
        ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out), encoding='utf8')
    lens = [len(x['text']) for x in out]
    print(len(out), min(lens), max(lens), sum(1 for l in lens if 85 <= l <= 100))


if __name__ == '__main__':
    main()
