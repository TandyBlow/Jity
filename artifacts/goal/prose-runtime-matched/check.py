# -*- coding: utf-8 -*-
"""Deterministic checks for runtime defect pairs: minimal edit, no new names or
numbers, one defect type, accept kept verbatim."""
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts' / 'goal' / 'narration-standalone'))
import check_natural as cn

NUM = re.compile(r'\d{2,}')
SPLIT = re.compile(r'[。！？\n]')


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    base = {json.loads(l)['pairId']: json.loads(l)
            for l in open(ROOT / '.local' / 'prose-runtime-matched' / 'input.jsonl', encoding='utf8')
            if l.strip()}
    problems = []
    for r in rows:
        b = base.get(r['pairId'])
        if not b:
            problems.append(f'{r["pairId"]}:missing-base')
            continue
        if r['accept'] != b['prose']:
            problems.append(f'{r["pairId"]}:accept-changed')
        if r['reject'] == r['accept']:
            problems.append(f'{r["pairId"]}:no-change')
        ratio = difflib.SequenceMatcher(None, r['accept'], r['reject']).ratio()
        if ratio < 0.85:
            problems.append(f'{r["pairId"]}:edit-too-large:{ratio:.3f}')
        if r['reject'].count('\n') != r['accept'].count('\n'):
            problems.append(f'{r["pairId"]}:paragraph-change')
        source = r['accept'] + r['facts']
        for name in cn.NAMES:
            if name in r['reject'] and name not in source:
                problems.append(f'{r["pairId"]}:new-name:{name}')
        for num in NUM.findall(r['reject']):
            if num not in source:
                problems.append(f'{r["pairId"]}:new-number:{num}')
    summary = {
        'rows': len(rows),
        'defectType': {t: sum(1 for r in rows if r['defectType'] == t)
                       for t in sorted({r['defectType'] for r in rows})},
        'minSimilarity': round(min((difflib.SequenceMatcher(None, r['accept'], r['reject']).ratio()
                                    for r in rows), default=0), 3),
        'problemCount': len(problems),
        'problems': problems[:40],
    }
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
