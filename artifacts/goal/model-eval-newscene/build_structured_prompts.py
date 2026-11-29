# -*- coding: utf-8 -*-
"""Build rewrite prompts whose input is JSON settlement records instead of
inline 「角色：结果」 text (T76 input-representation test)."""
import argparse
import json
import re
from pathlib import Path

LABELS = '达到目的|只完成一部分|没有成功|失败|无法完成|没有机会|放弃'
CLAUSE = re.compile(r'([^：。]+)：(.*?)（(' + LABELS + r')）。?')
PREFIX = ('只把下面这一句结算结果改写成第三人称正文的一句话，保留角色、动作、对象和结果；\n'
          '不得添加任何新内容、新动作、新地点或对白。\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--per-clause', action='store_true', help='one prompt per clause')
    ap.add_argument('--anchor-subject', action='store_true', help='require the clause character as subject')
    ap.add_argument('--with-state', action='store_true', help='append the source scene-state block')
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(args.rows, encoding='utf8') if l.strip()]
    out, bad = [], []
    for r in rows:
        m = re.search(r'这一回合的结算结果：(.+?)(?:。时间到了|$)', r['src'])
        if not m:
            bad.append((r['id'], 'no segment'))
            continue
        seg = m.group(1)
        clauses = [{'角色': a.strip(), '结果': b.strip(), '状态': c} for a, b, c in CLAUSE.findall(seg)]
        rest = CLAUSE.sub('', seg).strip()
        if not clauses or rest:
            bad.append((r['id'], f'parse rest={rest[:20]!r}'))
            continue
        record = '\n'.join(json.dumps(c, ensure_ascii=False) for c in clauses)
        state = ''
        if args.with_state and '。时间到了' in r['src']:
            state = '\n当前场景：时间到了' + r['src'].split('。时间到了', 1)[1].strip()
        if args.per_clause:
            for j, c in enumerate(clauses):
                anchor = (f"改写后的句子必须以「{c['角色']}」为主语，不得用代词代替。\n"
                          if args.anchor_subject else '')
                out.append({'id': f"{r['id']}#{j}",
                            'prompt': PREFIX + anchor + json.dumps(c, ensure_ascii=False) + state})
        else:
            out.append({'id': f"{r['id']}#0", 'prompt': PREFIX + record + state})
    Path(args.out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out),
                              encoding='utf8')
    print(len(out), 'bad', bad)


if __name__ == '__main__':
    main()
