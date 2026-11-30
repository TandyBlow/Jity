# -*- coding: utf-8 -*-
"""Render a normalized real-run JSONL as a readable Markdown session record."""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    rows = [json.loads(line) for line in open(args.rows, encoding='utf8') if line.strip()]
    lines = [f"# 真实运行会话 {rows[0].get('session') if rows else ''}", '']
    for row in rows:
        lines.append(f"## 回合 {row.get('turn')} · {row.get('id')}")
        lines.append('')
        lines.append(f"**玩家输入**：{row.get('input')}")
        lines.append('')
        acts = [d for d in (row.get('npc') or {}).get('decisions') or []
                if d.get('decision') == 'act' and d.get('text')]
        if acts:
            lines.append('**NPC 实际行动**：')
            for act in acts[:12]:
                lines.append(f"- {act.get('actorId')}（{act.get('source')}）：{act.get('text')}")
            lines.append('')
        settlement = row.get('settlement') or {}
        if settlement.get('stops'):
            lines.append(f"**结算停止**：{json.dumps(settlement['stops'], ensure_ascii=False)}")
            lines.append('')
        lines.append('**正文**：')
        lines.append('')
        lines.append(row.get('narration', {}).get('text') or '（无）')
        lines.append('')
        problems = row.get('problems') or []
        if problems:
            lines.append(f"**问题标记**：{', '.join(problems)}")
            lines.append('')
    Path(args.out).write_text('\n'.join(lines), encoding='utf8')
    print(len(rows), 'turns ->', args.out)


if __name__ == '__main__':
    main()
