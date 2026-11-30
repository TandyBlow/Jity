# -*- coding: utf-8 -*-
"""Score the minimal-brief experiment: restatement rate vs the full brief."""
import json
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / '.local/narr-brief'
STRIP = re.compile(r'[\s，,。；;：:、！？!?（）()「」“”"\'·…—\-]+')


def squash(text):
    return STRIP.sub('', text or '')


def sentences(text):
    return [squash(s) for s in re.split(r'[。！？!?]', text or '') if len(squash(s)) >= 6]


def lcs(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b)).size


def main():
    samples = json.loads((OUT / 'samples.json').read_text(encoding='utf-8'))
    evidence = json.loads((ROOT / 'results/product/evidence/scenarios-20261201.json').read_text(encoding='utf-8'))
    briefs = {}
    for turn in evidence['turns']:
        name = turn['id'].split('-')[0]
        prompts = (turn.get('product') or {}).get('pointPrompts') or []
        if prompts:
            brief = prompts[0]['prompt'].split('事实：\n', 1)[-1].split('\n正文：')[0]
            briefs[name] = [squash(s) for s in re.split(r'[。；]', brief) if len(squash(s)) >= 6]
    rows = []
    for key, outputs in samples.items():
        name, arm = key.split('-')
        lines = briefs.get(name) or []
        rates, empties = [], 0
        for text in outputs:
            if text.startswith('ERROR') or not text.strip():
                empties += 1
                continue
            ss = sentences(text)
            if not ss:
                empties += 1
                continue
            hits = 0
            for s in ss:
                best = max((lcs(s, b) for b in lines), default=0)
                hits += int(best >= 8)
            rates.append(hits / len(ss))
        rows.append({'key': key, 'samples': len(outputs), 'empty': empties,
                     'restatementRate': round(sum(rates) / len(rates), 3) if rates else None})
    by_arm = defaultdict(list)
    for row in rows:
        by_arm[row['key'].split('-')[1]].append(row['restatementRate'])
    summary = {arm: round(sum(v) / len(v), 3) for arm, v in by_arm.items() if any(x is not None for x in v)}
    report = {'rows': rows, 'armMeans': summary,
              'note': 'restatement measured against each turn\'s FULL recorded brief; '
                      'action presence and new hard errors are judged manually'}
    (HERE / 'brief-minimal-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
