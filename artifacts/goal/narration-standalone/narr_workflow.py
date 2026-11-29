# -*- coding: utf-8 -*-
"""Composed narration run on one session with swappable components.

Model components: selection (1M char tagger) + generation (1M seq2seq).
Program components are control-only (explicit flag) per the 2026-11-29 rule.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'frontend' / 'scripts'))
from hpc_narr_arch import EncDec, decode, select_text  # noqa: E402

DATA = HERE.parent / 'narration-data'


def program_control(facts):
    text = re.sub(r'（[^）]*）', '', facts)
    text = text.split('这一回合的结算结果：', 1)[-1]
    return text.replace('；', '。').replace('涉及=', '')[:180]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--session', default='n2')
    ap.add_argument('--ckpt', default=str(DATA / 'arch-ckpt-1M.pt'))
    ap.add_argument('--out', default=str(DATA / 'composed-n2.json'))
    ap.add_argument('--program-control', action='store_true',
                    help='include the program renderer arm (control only)')
    args = ap.parse_args()
    device = torch.device('cpu')
    ckpt = torch.load(args.ckpt, map_location=device)
    chars = ckpt['chars']
    vocab = {c: i + 3 for i, c in enumerate(chars)}
    inv = {i: c for c, i in vocab.items()}
    cfg = ckpt['cfg']
    nv = len(chars) + 3
    single = EncDec(nv, cfg).to(device); single.load_state_dict(ckpt['single']); single.eval()
    sel = EncDec(nv, cfg, select=True).to(device); sel.load_state_dict(ckpt['sel']); sel.eval()
    gen = EncDec(nv, cfg).to(device); gen.load_state_dict(ckpt['gen']); gen.eval()
    points = {}
    for line in open(DATA / 'points.jsonl', encoding='utf8'):
        row = json.loads(line)
        if row['id'].startswith(args.session + '-'):
            points[row['id']] = row
    agent = {}
    for line in open(DATA / 'accepted-runtime.jsonl', encoding='utf8'):
        if not line.strip():
            continue
        row = json.loads(line)
        if row['turn'].startswith(args.session + '-'):
            agent.setdefault(row['turn'], row['prose'])
    out = {'session': args.session, 'ckpt': Path(args.ckpt).name, 'turns': []}
    for pid in sorted(points):
        row = points[pid]
        started = time.perf_counter()
        selected = select_text(sel, row, vocab, inv, device)
        select_ms = round((time.perf_counter() - started) * 1000, 1)
        started = time.perf_counter()
        pipeline = decode(gen, selected, vocab, inv, device)
        pipeline_ms = round((time.perf_counter() - started) * 1000, 1)
        started = time.perf_counter()
        single_text = decode(single, row['facts'], vocab, inv, device)
        single_ms = round((time.perf_counter() - started) * 1000, 1)
        arms = {'single': single_text, 'pipeline': pipeline,
                'selected': selected,
                'timingMs': {'select': select_ms, 'pipeline': pipeline_ms, 'single': single_ms}}
        if args.program_control:
            arms['programControl'] = program_control(row['facts'])
        out['turns'].append({'id': pid, 'action': row['action'],
                             'reference': agent.get(pid), 'modelText': row.get('text'),
                             'arms': arms})
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({'turns': len(out['turns']), 'out': args.out}, ensure_ascii=False))


if __name__ == '__main__':
    main()
