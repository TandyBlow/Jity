# -*- coding: utf-8 -*-
"""T23: summarize checked teacher samples and make a leakage-aware split.
Split by action so no action appears on both sides; also report the maximum
text similarity across the split."""
import difflib
import json
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_ACTIONS = ['堆沙袋', '查看闸门', '换电池']


def main():
    points = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                    encoding='utf8') if line.strip())}
    checked = [json.loads(line) for line in open(HERE / 'teacher-checked.jsonl', encoding='utf8')
               if line.strip()]
    attempted = set()
    for name in ('teacher-samples.jsonl', 'teacher-retry.jsonl', 'teacher-samples-batch2.jsonl'):
        path = HERE / name
        if path.exists():
            attempted.update(json.loads(line)['pointId'] for line in open(path, encoding='utf8') if line.strip())
    passed = [s for s in checked if not s['problems'] and s['text']]
    for s in passed:
        s['split'] = 'eval' if points[s['pointId']]['action'] in EVAL_ACTIONS else 'train'
    train = [s for s in passed if s['split'] == 'train']
    evl = [s for s in passed if s['split'] == 'eval']
    cross = 0.0
    for a in train:
        for b in evl:
            cross = max(cross, difflib.SequenceMatcher(None, a['text'], b['text']).ratio())
    lens = [len(s['text']) for s in passed]
    summary = {
        'pointsPrepared': len(points), 'attempted': len(attempted),
        'samples': len(checked), 'passed': len(passed),
        'passRate': round(len(passed) / max(1, len(attempted)), 3),
        'train': len(train), 'eval': len(evl),
        'evalActions': EVAL_ACTIONS,
        'length': {'mean': round(statistics.mean(lens), 1) if lens else 0,
                   'min': min(lens) if lens else 0, 'max': max(lens) if lens else 0},
        'uniqueTexts': len({s['text'] for s in passed}),
        'outcomes': dict(Counter(points[s['pointId']]['outcome'] for s in passed)),
        'actors': dict(Counter(points[s['pointId']]['actor'] for s in passed)),
        'maxCrossSplitSimilarity': round(cross, 3),
    }
    (HERE / 'train-samples.jsonl').write_text(
        ''.join(json.dumps({'pointId': s['pointId'], 'text': s['text'], 'chars': len(s['text'])},
                           ensure_ascii=False) + '\n' for s in train), encoding='utf8')
    (HERE / 'eval-samples.jsonl').write_text(
        ''.join(json.dumps({'pointId': s['pointId'], 'text': s['text'], 'chars': len(s['text'])},
                           ensure_ascii=False) + '\n' for s in evl), encoding='utf8')
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
