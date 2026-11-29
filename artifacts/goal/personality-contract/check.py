# -*- coding: utf-8 -*-
"""T29: validator for personality contract rows; re-derives every label."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '阿豹', '林亦舟', '楚子航', '凯撒', '顾岚',
         '唐骁', '夏弥', '绘梨衣', '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史']
PROMPT_LIKE = re.compile(r'字以内|一句性格|输出|不要|请')
KNOWLEDGE = re.compile(r'^(知道|不知道|记得|看见|看到|听见)')


def validate(row):
    text = (row.get('text') or '').strip()
    if not text:
        return 'empty'
    if len(text) > 12:
        return 'too_long'
    if PROMPT_LIKE.search(text):
        return 'prompt_echo'
    if KNOWLEDGE.search(text):
        return 'knowledge_like'
    if any(name in text for name in NAMES):
        return 'name_in_text'
    return None


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for row in rows:
        found = validate(row)
        if row['label'] == 'valid' and found is not None:
            problems.append(f"valid_rejected:{row['id']}:{found}")
        if row['label'] == 'invalid' and found != row['violation']:
            problems.append(f"label_mismatch:{row['id']}:{found}!={row['violation']}")
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
