# -*- coding: utf-8 -*-
"""T83: verify each clause rewrite against its record, then regenerate flagged lines.

build: rows + clause lines -> verification prompts
apply: verification outputs -> regen prompts for flagged lines + plan
merge: plan + regen outputs -> revised clause lines
"""
import argparse
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BSP = HERE.parent / 'model-eval-newscene' / 'build_structured_prompts.py'
spec = importlib.util.spec_from_file_location('bsp', BSP)
bsp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bsp)


def load_jsonl(path):
    return [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]


def row_state(src):
    return src.split('。时间到了', 1)[1].strip() if '。时间到了' in src else ''


def cmd_build(args):
    rows = {r['id']: r for r in load_jsonl(args.rows)}
    out = []
    for line in load_jsonl(args.lines):
        rid, j = line['id'].split('#')
        m = re.search(r'这一回合的结算结果：(.+?)(?:。时间到了|$)', rows[rid]['src'])
        clauses = [{'角色': a.strip(), '结果': b.strip(), '状态': c}
                   for a, b, c in bsp.CLAUSE.findall(m.group(1))]
        record = json.dumps(clauses[int(j)], ensure_ascii=False)
        prompt = ('下面是一条结算记录、场景状态和一句改写。判断改写是否只包含记录中的角色、动作、'
                  '对象和结果，没有添加或遗漏内容；场景状态只用于核对地点和人物，不要求改写包含它。\n'
                  f'记录：{record}\n场景状态：时间到了{row_state(rows[rid]["src"])}\n'
                  f'改写：{line["text"]}\n'
                  '如果符合，只回答 OK；否则用一句话指出问题（不超过20字）。')
        out.append({'id': line['id'], 'prompt': prompt})
    Path(args.out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out),
                              encoding='utf8')
    print(len(out))


def cmd_apply(args):
    rows = {r['id']: r for r in load_jsonl(args.rows)}
    lines = {x['id']: x['text'] for x in load_jsonl(args.lines)}
    checks = {x['id']: x['text'] for x in load_jsonl(args.checks)}
    regen, plan = [], {}
    for lid, text in lines.items():
        verdict = checks.get(lid, '').strip()
        if verdict.upper().startswith('OK') or not verdict:
            plan[lid] = {'keep': text}
            continue
        rid, j = lid.split('#')
        m = re.search(r'这一回合的结算结果：(.+?)(?:。时间到了|$)', rows[rid]['src'])
        clauses = [{'角色': a.strip(), '结果': b.strip(), '状态': c}
                   for a, b, c in bsp.CLAUSE.findall(m.group(1))]
        record = json.dumps(clauses[int(j)], ensure_ascii=False)
        prompt = (bsp.PREFIX + f"改写后的句子必须以「{clauses[int(j)]['角色']}」为主语，不得用代词代替。\n"
                  + record + f"\n上一版：{text}\n问题：{verdict[:40]}\n"
                  '请重写这一句，只使用记录中的内容，不要添加地点、人物或细节。')
        regen.append({'id': lid, 'prompt': prompt})
        plan[lid] = {'regen': True}
    Path(args.regen_out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in regen),
                                    encoding='utf8')
    Path(args.plan_out).write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf8')
    print(f'keep {len(plan) - len(regen)} regen {len(regen)}')


def cmd_merge(args):
    plan = json.load(open(args.plan, encoding='utf8'))
    regen = {x['id']: x['text'] for x in load_jsonl(args.regen)}
    out = []
    for lid in sorted(plan):
        if plan[lid].get('keep') is not None:
            text = plan[lid]['keep']
        else:
            text = regen.get(lid, '').strip()
        out.append({'id': lid, 'text': text})
    Path(args.out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out),
                              encoding='utf8')
    print(len(out), sum(1 for x in out if not x['text']))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--rows', required=True)
    b.add_argument('--lines', required=True)
    b.add_argument('--out', required=True)
    a = sub.add_parser('apply')
    a.add_argument('--rows', required=True)
    a.add_argument('--lines', required=True)
    a.add_argument('--checks', required=True)
    a.add_argument('--regen-out', required=True)
    a.add_argument('--plan-out', required=True)
    m = sub.add_parser('merge')
    m.add_argument('--plan', required=True)
    m.add_argument('--regen', required=True)
    m.add_argument('--out', required=True)
    args = ap.parse_args()
    {'build': cmd_build, 'apply': cmd_apply, 'merge': cmd_merge}[args.cmd](args)


if __name__ == '__main__':
    main()
