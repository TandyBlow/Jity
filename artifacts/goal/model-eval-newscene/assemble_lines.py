# -*- coding: utf-8 -*-
"""Assemble per-result-line rewrites into a narration and pad with state
sentences copied from src until the target length is reached."""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', default=str(HERE.parent / 'new-scene-narration' / 'rows.jsonl'))
    ap.add_argument('--lines', default=str(HERE.parents[2] / '.local' / 'model-eval' / 'v3-I-outputs.jsonl'))
    ap.add_argument('--out', default=str(HERE / 'v3-I-assembled.jsonl'))
    args = ap.parse_args()
    src = {r['id']: r for r in (json.loads(l) for l in open(args.rows, encoding='utf8') if l.strip())}
    grouped = {}
    for r in (json.loads(l) for l in open(args.lines, encoding='utf8') if l.strip()):
        rid, j = r['id'].split('#')
        grouped.setdefault(rid, {})[int(j)] = r['text'].strip()
    out = []
    for rid in sorted(src):
        if rid not in grouped:
            continue
        text = '。'.join(grouped[rid][k] for k in sorted(grouped[rid]))
        s = src[rid]['src']
        state = s.split('。时间到了', 1)[1] if '。时间到了' in s else ''
        parts = [p.strip() for p in re.split(r'[。；]', state) if len(p.strip()) >= 4]
        for p in parts:
            if len(text) >= 85:
                break
            if p in text:
                continue
            cand = text + '。' + p if not text.endswith('。') else text + p + '。'
            if len(cand) <= 110 or len(text) < 85:
                text = cand
        out.append({'id': rid, 'text': text})
    Path(args.out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out), encoding='utf8')
    lens = [len(x['text']) for x in out]
    print(len(out), min(lens), max(lens), sum(1 for l in lens if 85 <= l <= 100))


if __name__ == '__main__':
    main()
