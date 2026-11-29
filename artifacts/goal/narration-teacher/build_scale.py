# -*- coding: utf-8 -*-
"""T49: accepted bulk teacher rows -> product SFT rows and narration scale pairs.
Source is `.local/narr-train/teacher-bulk-clean.jsonl` (independent 283264 run,
229 rows); the older `teacher-bulk.jsonl` head is damaged by interleaved writers
and must not be used. Only assistant-accepted rows are kept."""
import glob
import json
from collections import Counter
from pathlib import Path

from build_sft import TEMPLATE, facts_of

HERE = Path(__file__).resolve().parent


def main():
    verdict = {}
    for path in glob.glob(str(HERE.parents[2] / '.local/narr-train/bulk-review/out-*.jsonl')):
        for line in open(path, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                verdict[row['id']] = row
    points = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                    encoding='utf8') if line.strip())}
    rows = [json.loads(line) for line in open(HERE.parents[2] / '.local/narr-train/teacher-bulk-clean.jsonl',
                                              encoding='utf8') if line.strip()]
    keep = [r for r in rows if verdict.get(r['id'], {}).get('verdict') == 'accept']
    sft, pairs = [], []
    for row in keep:
        point = points[row['id']]
        prompt = TEMPLATE.format(actor=point['actor'], facts=facts_of(point))
        sft.append({'id': row['id'], 'source': 'harbor-teacher-bulk',
                    'prompt': prompt, 'target': row['text'], 'split': 'train'})
        pairs.append({'id': row['id'], 'point': row['id'], 'session': 'harbor-bulk',
                      'action': point['playerLine'], 'src': prompt.split('事实：\n', 1)[-1].rsplit('\n正文：', 1)[0],
                      'tgt': row['text'], 'source': 'teacher-bulk'})
    (HERE / 'sft-bulk.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in sft),
                                         encoding='utf8')
    (HERE / 'scale-pairs-bulk.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in pairs),
                                                 encoding='utf8')
    eval_actions = {points[r['pointId']]['action'] for r in
                    (json.loads(line) for line in open(HERE / 'eval-samples.jsonl', encoding='utf8')
                     if line.strip()) if r.get('pointId') in points}
    scale_bulk = [r for r in sft if points[r['id']]['action'] not in eval_actions]
    teacher = [json.loads(line) for line in open(HERE / 'sft-teacher.jsonl', encoding='utf8') if line.strip()]
    train_rows = [r for r in teacher if r['split'] == 'train'] + scale_bulk
    out_path = HERE.parents[2] / '.local/narr-train/sft-scale.jsonl'
    out_path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in train_rows), encoding='utf8')
    summary = {'sourceFile': '.local/narr-train/teacher-bulk-clean.jsonl',
               'sourceRun': '283264 (independent clean run)',
               'teacherRows': len(rows), 'reviewed': sum(1 for r in rows if r['id'] in verdict),
               'accepted': len(keep), 'rejected': sum(1 for r in rows if r['id'] in verdict) - len(keep),
               'verdicts': dict(Counter(v['verdict'] for v in verdict.values())),
               'minChars': min((len(r['text']) for r in keep), default=0),
               'maxChars': max((len(r['text']) for r in keep), default=0),
               'scaleTrain': len(train_rows), 'scaleBulk': len(scale_bulk),
               'heldOutActions': sorted(eval_actions)}
    (HERE / 'scale-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
