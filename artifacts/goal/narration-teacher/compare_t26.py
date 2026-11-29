# -*- coding: utf-8 -*-
"""T26: compare the two HPC eval arms (A=base corpus, B=base+teacher rows) on
the drill holdout and the harbor held-out prompts. Reads eval_lora outputs in
.local/narr-train/."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import check_freetext as cf


def load(path):
    lines = [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]
    return lines[0], lines[1:]


def main():
    points = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                    encoding='utf8') if line.strip())}
    sft = [json.loads(line) for line in open(HERE / 'sft-teacher.jsonl', encoding='utf8') if line.strip()]
    evl_ids = [r['id'] for r in sft if r['split'] == 'eval']
    out = {}
    for arm in ('A', 'B'):
        hs, hr = load(ROOT / ('.local/narr-train/eval-%s-holdout.jsonl' % arm))
        _, hb = load(ROOT / ('.local/narr-train/eval-%s-harbor.jsonl' % arm))
        hb_by = {r['id']: r for r in hb}
        passes = []
        for rid in evl_ids:
            rec = hb_by.get(rid, {'gen': ''})
            problems = cf.check(points[rid], rec['gen']) if rec.get('gen') else ['empty']
            passes.append({'id': rid, 'charF1': rec.get('charF1', 0.0),
                           'problems': problems, 'chars': len(rec.get('gen', ''))})
        out[arm] = {
            'holdout': {k: hs.get(k) for k in ('charF1Mean', 'wordRatioMean', 'coverageMean',
                                               'inventedMean', 'empty', 'rows')},
            'harbor': {'meanCharF1': round(sum(p['charF1'] for p in passes) / max(1, len(passes)), 3),
                       'checkPass': sum(1 for p in passes if not p['problems']),
                       'meanChars': round(sum(p['chars'] for p in passes) / max(1, len(passes)), 1),
                       'detail': passes},
        }
    out['decision'] = {
        'harborWin': out['B']['harbor']['meanCharF1'] > out['A']['harbor']['meanCharF1'],
        'holdoutDelta': round(out['B']['holdout']['charF1Mean'] - out['A']['holdout']['charF1Mean'], 3),
    }
    (HERE / 't26-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    brief = {k: v for k, v in out.items() if k != 'decision'}
    print(json.dumps(brief, ensure_ascii=False, indent=1)[:1600])
    print(json.dumps(out['decision'], ensure_ascii=False))


if __name__ == '__main__':
    main()
