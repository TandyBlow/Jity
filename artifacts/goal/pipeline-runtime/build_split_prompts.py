# -*- coding: utf-8 -*-
"""T101: split each real runtime settlement segment on ； into one prompt per
clause (metadata trimmed), then assemble."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFIX = ('只把下面这一句结算结果改写成第三人称正文的一句话，保留角色、动作、对象和结果；\n'
          '不得添加任何新内容、新动作、新地点或对白。\n')


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    out, skipped = [], []
    for r in rows:
        m = re.search(r'这一回合的结算结果：(.+?)(?:。时间到了|$)', r['src'])
        if not m:
            skipped.append(r['id'])
            continue
        seg = re.split(r'；\s*(?:涉及=|去向=|环境=)', m.group(1))[0].strip()
        clauses = [c.strip().rstrip('。') for c in seg.split('；') if c.strip()]
        if not clauses:
            skipped.append(r['id'])
            continue
        for j, c in enumerate(clauses):
            out.append({'id': f"{r['id']}#{j}", 'prompt': PREFIX + c})
    (HERE / 'prompts-split.jsonl').write_text(
        ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out), encoding='utf8')
    print(len(out), 'skipped', len(skipped), skipped)


if __name__ == '__main__':
    main()
