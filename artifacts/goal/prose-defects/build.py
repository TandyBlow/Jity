# -*- coding: utf-8 -*-
"""T46: erroneous-prose review corpus. Start from checked references, inject one
defect, and keep only rows where the free-text checker reports the expected
problem. Labels are defect types, verified by the checker."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-teacher'))
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-standalone'))
import check_freetext as cf
import check_natural as cn
import evaluate_narration as ev
import renderer_dataset as rd

HARBOR = ['周砚', '林鸥', '老鲁', '阿澈']
NAME_CLAUSES = ['{n}也跟了过来', '{n}在门口停下脚步', '远处传来{n}的声音', '她想起{n}还在外面']
NUMBER_CLAUSES = ['等了{k}分钟后，{s}', '又过了{k}分钟，{s}', '她看了眼表，已经过去{k}分钟，{s}']
NUMBERS = [33, 47, 58, 72, 86, 91]
FILLERS = ['众人沉默了一会儿，觉得今晚总算能睡个安稳觉了',
           '远处的灯忽明忽暗，谁也没有再开口',
           '风从门缝里钻进来，吹得纸页轻轻作响',
           '有人轻轻叹了口气，把手插进了口袋']
CUE_CLAUSES = ['，却没有成功', '，但最终没能做到', '，结果还是失败了', '，没能成']
TAG = '（达到目的）'


def pick(pool, pid, offset=0):
    return pool[(sum(ord(c) for c in pid) + offset) % len(pool)]
EXPECT = {
    'result_missing': 'result_unbound',
    'wrong_actor': 'result_unbound',
    'invented_name': 'invented_name',
    'invented_number': 'invented_number',
    'contradiction': 'success_with_failure_cue',
    'low_grounding': 'low_grounding_sentence',
    'metadata': None,
}



def sentences(text):
    return [s.strip() for s in re.split(r'[。！？\n]+', text) if s.strip()]


def join(sents):
    return '。'.join(sents) + '。'


def result_sentence(point, text):
    sents = sentences(text)
    rindex = 0
    for kind, frag in rd.fragments(point):
        if kind != 'result':
            continue
        rid = f'result-{rindex}'
        rindex += 1
        parsed = cn.parse_fragment_result(frag)
        if not parsed:
            continue
        cue = cn.CUE if parsed['outcome'] in ('没有成功', '无法完成', '失败', '只完成一部分', '部分成功') else None
        for sent in sents:
            if parsed['actor'] not in sent:
                continue
            if ev.coverage(parsed['action'], ev.bigrams(sent)) < 0.35:
                continue
            if cue and not cue.search(sent):
                continue
            return sent, parsed, rid
    return None, None, None


def main():
    points = {r['id']: r for r in (json.loads(line) for line in open(
        ROOT / 'artifacts/goal/narration-teacher/synth-points.jsonl', encoding='utf8') if line.strip())}
    refs = []
    for path, field in ((ROOT / 'artifacts/goal/narration-teacher/teacher-checked.jsonl', 'text'),
                        *[(ROOT / f'artifacts/goal/narration-teacher/me-teacher/batch{i}.jsonl', 'text')
                          for i in (1, 2, 3)]):
        for line in open(path, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                refs.append({'pointId': row['pointId'], 'text': row[field], 'refSource': path.parent.name + '/' + path.stem})
    rows, skipped = [], 0
    for ref in refs:
        pid, text = ref['pointId'], ref['text']
        point = points[pid]
        if cf.check(point, text):
            skipped += 1
            continue
        rows.append({'id': f'{pid}-valid', 'pointId': pid, 'refSource': ref['refSource'], 'text': text,
                     'label': 'ok', 'defectType': None, 'expectedProblem': None})
        sents = sentences(text)
        target, parsed, rid = result_sentence(point, text)
        if target:
            rows.append({'id': f'{pid}-result_missing', 'pointId': pid,
                         'text': join([s for s in sents if s != target]),
                         'label': 'defect', 'defectType': 'result_missing',
                         'expectedProblem': EXPECT['result_missing'], 'violated': [rid]})
            others = [n for n in HARBOR if n != parsed['actor'] and n in point['factsText']]
            if others:
                mutated = target.replace(parsed['actor'], others[0], 1)
                rows.append({'id': f'{pid}-wrong_actor', 'pointId': pid,
                             'text': join([mutated if s == target else s for s in sents]),
                             'label': 'defect', 'defectType': 'wrong_actor',
                             'expectedProblem': EXPECT['wrong_actor'], 'violated': [rid]})
        name = pick([n for n in cn.NAMES if n not in point['factsText']], pid)
        clause = pick(NAME_CLAUSES, pid, 1).format(n=name)
        rows.append({'id': f'{pid}-invented_name', 'pointId': pid,
                     'text': join([sents[0] + '，' + clause] + sents[1:]),
                     'label': 'defect', 'defectType': 'invented_name',
                     'expectedProblem': EXPECT['invented_name']})
        num = pick([k for k in NUMBERS if str(k) not in point['factsText']], pid, 2)
        num_text = pick(NUMBER_CLAUSES, pid, 3).format(k=num, s=sents[0])
        rows.append({'id': f'{pid}-invented_number', 'pointId': pid,
                     'text': join([num_text] + sents[1:]),
                     'label': 'defect', 'defectType': 'invented_number',
                     'expectedProblem': EXPECT['invented_number']})
        # success contradiction: append a failure cue to a success result sentence
        rindex = 0
        for kind, frag in rd.fragments(point):
            if kind != 'result':
                continue
            rid = f'result-{rindex}'
            rindex += 1
            p = cn.parse_fragment_result(frag)
            if not p or p['outcome'] in ('没有成功', '无法完成', '失败', '只完成一部分', '部分成功'):
                continue
            ssent = next((s for s in sents if p['actor'] in s
                          and ev.coverage(p['action'], ev.bigrams(s)) >= 0.35
                          and not cn.CUE.search(s)), None)
            if ssent:
                cue_clause = pick(CUE_CLAUSES, pid, 4)
                rows.append({'id': f'{pid}-contradiction', 'pointId': pid,
                             'text': join([(s + cue_clause) if s == ssent else s for s in sents]),
                             'label': 'defect', 'defectType': 'contradiction',
                             'expectedProblem': EXPECT['contradiction'], 'violated': [rid]})
                break
        if point.get('outcome') == '达到目的':
            rows.append({'id': f'{pid}-metadata', 'pointId': pid,
                         'text': join([sents[0] + TAG] + sents[1:]),
                         'label': 'defect', 'defectType': 'metadata',
                         'expectedProblem': EXPECT['metadata']})
        rows.append({'id': f'{pid}-low_grounding', 'pointId': pid,
                     'text': join(sents + [pick(FILLERS, pid, 5)]),
                     'label': 'defect', 'defectType': 'low_grounding',
                     'expectedProblem': EXPECT['low_grounding']})
    kept, dropped = [], 0
    for row in rows:
        problems = cf.check(points[row['pointId']], row['text'])
        if row['label'] == 'ok':
            if not problems:
                kept.append({**row, 'problems': []})
            else:
                dropped += 1
            continue
        expect = row['expectedProblem']
        if expect is None:
            if not problems and TAG in row['text']:
                kept.append({**row, 'problems': []})
            else:
                dropped += 1
            continue
        if [p.split(':')[0] for p in problems] == [expect]:
            kept.append({**row, 'problems': problems})
        else:
            dropped += 1
    src_by_point = {r['pointId']: r['refSource'] for r in refs}
    for row in kept:
        row['source'] = points[row['pointId']]['factsText']
        row.setdefault('refSource', src_by_point[row['pointId']])
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in kept),
                                     encoding='utf8')
    summary = {'rows': len(kept), 'valid': sum(1 for r in kept if r['label'] == 'ok'),
               'defects': sum(1 for r in kept if r['label'] == 'defect'), 'dropped': dropped,
               'byType': {t: sum(1 for r in kept if r['defectType'] == t) for t in EXPECT}}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
