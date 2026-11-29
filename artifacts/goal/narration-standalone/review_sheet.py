# -*- coding: utf-8 -*-
"""Generate the per-turn review sheet (input -> prose) from the dataset."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'design' / 'research' / 'review-turns.md'


def load(name):
    return json.load(open(HERE / name, encoding='utf8'))


def main():
    data = load('focus-annotation.json')
    metrics = {row['id']: row for row in load('prose-eval.json')['rows']}
    gate = {}
    for row in load('expression-gate-log.json'):
        gate.setdefault(row['id'], []).append(row)
    total = sum(len(session['turns']) for session in data['sessions'])
    lines = [
        f'# {total} 回合审阅表（输入 → 正文）', '',
        '生成自 `focus-annotation.json`。评分时只看输入与正文，判断正文提供了什么新增体验；'
        '复述率与覆盖只作诊断。', '',
    ]
    for session in data['sessions']:
        note = f"（{session['note']}）" if session.get('note') else ''
        lines += [f"## {session['session']} 段{note}", '']
        for turn in session['turns']:
            lines += [f"### {turn['turn']}. {turn['id']}（{turn['type']}）", '']
            lines += ['**输入**：' + (turn['action'] or '（无玩家输入）'), '', '**正文**：']
            for index, para in enumerate(turn['prose'].split('\n\n')):
                if index:
                    lines.append('>')
                lines.append('> ' + para)
            lines += ['', '**新增**：' + '；'.join(turn['new'])]
            if turn['literary']:
                lines += ['', '**文学表达**：' + '；'.join(turn['literary'])]
            metric = metrics.get(turn['id'], {})
            lines += ['', f"**诊断**：复述率 {metric.get('inputRecall', '-')}；"
                          f"新增覆盖 {metric.get('newCoverage', '-')}", '']
            if turn['id'] in gate:
                lines += ['**闸门**：' + '；'.join(
                    f"{row['verdict']}「{row['text'][:20]}」" for row in gate[turn['id']]), '']
    OUT.write_text('\n'.join(lines), encoding='utf8')
    print(OUT, len(lines))


if __name__ == '__main__':
    main()
