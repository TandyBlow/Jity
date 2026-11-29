# -*- coding: utf-8 -*-
"""T23: free-text check for teacher narration. Sentences must bind every result
(actor + action + outcome cue), names and numbers must come from the fragments,
and the text must be within the requested length."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import check_natural as cn
import evaluate_narration as ev
import renderer_dataset as rd

EXTRA = ['周砚', '林鸥', '老鲁', '阿澈', '水里的人']
NAMES = cn.NAMES + EXTRA
NUM = re.compile(r'\d{2,}')
SPLIT = re.compile(r'[。！？；\n]')


def sentences(text):
    return [s.strip() for s in SPLIT.split(text) if s.strip()]


def check(point, text):
    cn.NAMES = NAMES
    frags = rd.fragments(point)
    source_text = '，'.join(t for _, t in frags)
    problems = []
    if not 60 <= len(text) <= 500:
        problems.append(f'length:{len(text)}')
    for name in NAMES:
        if name != '对方' and name in text and name not in source_text:
            problems.append(f'invented_name:{name}')
    for num in NUM.findall(text):
        if num not in source_text:
            problems.append(f'invented_number:{num}')
    sents = sentences(text)
    source_grams = ev.bigrams(source_text)
    for sent in sents:
        if len(sent) >= 8 and ev.coverage(sent, source_grams) < 0.2:
            problems.append(f'low_grounding_sentence:{sent[:14]}')
    for kind, frag in frags:
        if kind != 'result':
            continue
        parsed = cn.parse_fragment_result(frag)
        if not parsed:
            continue
        actor, action = parsed['actor'], parsed['action']
        cue = cn.CUE if parsed['outcome'] in ('没有成功', '无法完成', '失败', '只完成一部分', '部分成功') else None
        ok, contradicted = False, False
        for sent in sents:
            if actor not in sent:
                continue
            if ev.coverage(action, ev.bigrams(sent)) < 0.35:
                continue
            if cue and not cue.search(sent):
                continue
            if not cue and cn.CUE.search(sent):
                contradicted = True
                continue
            ok = True
            break
        if not ok:
            tag = 'success_with_failure_cue' if (not cue and contradicted) else 'result_unbound'
            problems.append(f'{tag}:{actor}:{action[:12]}')
    return problems


def main():
    rows = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                 encoding='utf8') if line.strip())}
    samples = [json.loads(line) for line in open(HERE / 'teacher-samples.jsonl', encoding='utf8')
               if line.strip()]
    out, bad = [], 0
    for s in samples:
        problems = check(rows[s['pointId']], s['text'])
        s['problems'] = problems
        out.append(s)
        bad += bool(problems)
    (HERE / 'teacher-checked.jsonl').write_text(
        ''.join(json.dumps(s, ensure_ascii=False) + '\n' for s in out), encoding='utf8')
    print(json.dumps({'samples': len(out), 'failed': bad,
                      'failedIds': [s['pointId'] for s in out if s['problems']][:20]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
