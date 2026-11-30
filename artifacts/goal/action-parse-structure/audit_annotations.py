# -*- coding: utf-8 -*-
"""Structural audit of the frozen parse splits (no semantics).

Checks per row: actionCount == len(actions) (K=3 row exempt), compound flag,
spans exact/ordered/non-overlapping, negated spans contain a negation,
hypothetical has an intent marker in the prefix, and no span starts inside a
"：" question tail. Reports violations; exits 1 if any.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ('rows.jsonl', 't111-train.jsonl', 't111-train2.jsonl', 't111-train3.jsonl',
         't111-train4.jsonl', 't111-train5.jsonl', 't111-train6.jsonl', 'unseen-test.jsonl')
NEG = ('不', '没', '未', '别')
INTENT = ('想', '打算', '准备', '要', '如果', '万一', '要是', '除非', '让', '请', '叫')


def actions_of(row):
    return row.get('actions') or row.get('spans') or []


def main():
    problems = []
    checked = 0
    for name in FILES:
        for line in (HERE / name).read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            acts = actions_of(row)
            text = row['text']
            count = row.get('actionCount', row.get('count'))
            checked += 1
            # K=3 槽位：4 行动只记前 3 个跨度（BENCH 文档化）
            if row.get('actions') and row['actionCount'] != len(acts) and not (row['actionCount'] == 4 and len(acts) == 3):
                problems.append((name, row['id'], 'actionCount != len(actions)'))
            if 'compound' in row and row['compound'] != (count > 1):
                problems.append((name, row['id'], 'compound mismatch'))
            prev_end = -1
            for act in acts:
                if text[act['start']:act['end']] != act['span']:
                    problems.append((name, row['id'], f"span mismatch {act['span']}"))
                if act['start'] < prev_end:
                    problems.append((name, row['id'], 'overlapping spans'))
                prev_end = act['end']
                if act.get('negated') and not any(ch in act['span'] for ch in NEG):
                    problems.append((name, row['id'], f"negated without negation: {act['span']}"))
                # 计划延续（打算…，再…）由前文标记，跨度内可以没有
                if act.get('hypothetical') and not any(ch in text[:act['end']] for ch in INTENT):
                    problems.append((name, row['id'], f"hypothetical without marker: {act['span']}"))
            if '：' in text:
                colon = text.index('：')
                if any(act['start'] > colon for act in acts):
                    problems.append((name, row['id'], 'question content labelled as its own action'))
    print(json.dumps({'checked': checked, 'problems': problems}, ensure_ascii=False, indent=1))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
