# -*- coding: utf-8 -*-
"""Deterministic checks for cross-turn runtime narration rows.

Checks: length, declared names after sentence 1 exist in the facts, every
settlement result stays bound (actor + action + failure cue), sentence
grounding against the facts, and no invented 2+ digit numbers.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts' / 'goal' / 'narration-standalone'))
import check_natural as cn
import evaluate_narration as ev

SPLIT = re.compile(r'[。！？\n]')
NUM = re.compile(r'\d{2,}')
FAIL = ('没有成功', '无法完成', '失败', '只完成一部分', '部分成功')


def sentences(text):
    return [s.strip() for s in SPLIT.split(text) if s.strip()]


def result_lines(facts):
    m = re.search(r'这一回合的结算结果：(.+?)(?:；涉及=|；去向=|。时间到了|$)', facts)
    return [x for x in (m.group(1).split('；') if m else []) if x.strip()]


def parse_result(line):
    m = re.match(r'^([^：:]{1,8})[：:](.+)$', line.strip())
    if not m:
        return None
    actor, body = m.group(1).strip(), m.group(2).strip()
    outcome = next((o for o in FAIL if o in body), None)
    action = re.sub(r'[（(][^）)]*[）)]', '', body).strip('。 ')
    return actor, action, outcome


def check_row(row):
    text, facts = row['prose'], row['facts']
    sents = sentences(text)
    problems, soft = [], []
    if not 60 <= len(text) <= 500:
        problems.append(f'length:{len(text)}')
    if '玩家' in text:
        problems.append('metadata_player')
    if re.search(r'（(达到目的|没有成功|只完成一部分|部分成功|无法完成|失败)）', text):
        problems.append('metadata_outcome')
    prev = row.get('prev', '')
    for sent in sents:
        if len(sent) >= 10 and sent in prev:
            problems.append(f'prev_copy:{sent[:12]}')
    for num in NUM.findall(text):
        if num not in facts:
            problems.append(f'invented_number:{num}')
    after = [n for n in row.get('namesAfterFirst', []) if any(n in s for s in sents[1:])]
    if not after:
        problems.append('no_name_after_first')
    for name in row.get('namesAfterFirst', []):
        if name not in facts:
            problems.append(f'declared_name_not_in_facts:{name}')
    source_grams = ev.bigrams(facts)
    for sent in sents:
        if len(sent) >= 8 and ev.coverage(sent, source_grams) < 0.2:
            problems.append(f'low_grounding_sentence:{sent[:14]}')
    for frag in result_lines(facts):
        parsed = parse_result(frag)
        if not parsed:
            continue
        actor, action, outcome = parsed
        cue = cn.CUE if outcome in FAIL else None
        ok, window_hit = False, ''
        for i in range(len(sents)):
            window = sents[i] + sents[i + 1] if i + 1 < len(sents) else sents[i]
            if actor not in window or ev.coverage(action, ev.bigrams(window)) < 0.35:
                continue
            ok, window_hit = True, window
            break
        if not ok:
            problems.append(f'result_unbound:{actor}:{action[:12]}')
        elif cue and not cue.search(window_hit):
            soft.append(f'cue_unclear:{actor}:{action[:12]}')
        elif not cue and cn.CUE.search(window_hit):
            soft.append(f'success_with_cue:{actor}:{action[:12]}')
    return problems, soft


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    out, bad, soft_n = [], 0, 0
    for r in rows:
        p, soft = check_row(r)
        r['problems'] = p
        r['soft'] = soft
        bad += bool(p)
        soft_n += bool(soft)
        out.append(r)
    (HERE / 'rows.checked.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out), encoding='utf8')
    summary = {'rows': len(rows), 'failed': bad,
               'failedIds': [r['id'] for r in out if r['problems']][:20],
               'soft': soft_n,
               'softIds': [r['id'] for r in out if r['soft']][:20],
               'problemTypes': sorted({p.split(':')[0] for r in out for p in r['problems']}),
               'softTypes': sorted({p.split(':')[0] for r in out for p in r['soft']})}
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
