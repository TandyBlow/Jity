# -*- coding: utf-8 -*-
"""Emit the composed session comparison for one runtime session (n2)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def main(session='n2', size='1M'):
    points = {}
    for line in open(DATA / 'points.jsonl', encoding='utf8'):
        row = json.loads(line)
        if row['id'].startswith(session + '-'):
            points[row['id']] = row
    agent = {}
    for line in open(DATA / 'accepted-runtime.jsonl', encoding='utf8'):
        if not line.strip():
            continue
        row = json.loads(line)
        if row['turn'].startswith(session + '-'):
            agent.setdefault(row['turn'], row['prose'])
    arch = json.load(open(DATA / f'hpc-arch-char-{size}.json', encoding='utf8'))
    run = next(iter(arch['runs'].values()))
    preds = {arm: {p['point']: p['pred'] for p in run[arm].get('preds') or []} for arm in run}
    out = [f'# 会话 {session}：同一批结算事实下的各臂正文（{size}）\n']
    for pid in sorted(points):
        row = points[pid]
        out.append(f'## {pid}\n')
        out.append(f"**行动**：{row['action']}\n")
        out.append(f"**事实（截断）**：{row['facts'][:120]}…\n")
        arms = [
            ('参考（Agent 核验通过）', agent.get(pid)),
            ('页面 0.6B 模型', row.get('text')),
            (f'单模型 {size}', preds.get('single', {}).get(pid)),
            (f'流水线 {size}', preds.get('pipeline', {}).get(pid)),
            (f'共享编码器 {size}', preds.get('multi', {}).get(pid)),
            (f'Oracle 选择 {size}', preds.get('pipeline-oracle', {}).get(pid)),
        ]
        for name, text in arms:
            out.append(f'- **{name}**：{text or "（无）"}')
        out.append('')
    Path(DATA / f'session-report-{session}.md').write_text('\n'.join(out), encoding='utf8')
    print(json.dumps({'session': session, 'points': len(points)}, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'n2',
         sys.argv[2] if len(sys.argv) > 2 else '1M')
