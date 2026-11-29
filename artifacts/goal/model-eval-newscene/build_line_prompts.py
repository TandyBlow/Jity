# -*- coding: utf-8 -*-
"""Build per-result-line rewrite prompts from rows with {id, src}."""
import argparse
import json
import re
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(args.rows, encoding='utf8') if l.strip()]
    out = []
    for r in rows:
        s = r['src']
        m = re.search(r'这一回合的结算结果：(.+?)(?:。时间到了|$)', s)
        if not m:
            continue
        lines = [x.strip() for x in m.group(1).split('；') if x.strip()]
        for j, line in enumerate(lines):
            prompt = ('只把下面这一句结算结果改写成第三人称正文的一句话，保留角色、动作、对象和结果；\n'
                      f'不得添加任何新内容、新动作、新地点或对白。\n{line}')
            out.append({'id': f'{r["id"]}#{j}', 'prompt': prompt})
    Path(args.out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out), encoding='utf8')
    print(len(out))


if __name__ == '__main__':
    main()
