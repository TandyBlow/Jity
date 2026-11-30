# -*- coding: utf-8 -*-
"""Compose evaluation: BIO runs + count head decides k (top-k by run score).

Run-only reproduction of compose-report.json from the checkpoints under .local/.
Counts and spanTol1 per BENCH.md splits; never trains.
"""
import json
import os
import sys
from pathlib import Path

import torch
from transformers import BertTokenizerFast

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from train_bio import BioModel, load_rows  # noqa: E402
from train_count import CountModel  # noqa: E402

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
OUT = ROOT / '.local' / 'action-parse-structure'


def bio_runs(model, tok, text):
    enc = tok(text, return_offsets_mapping=True)
    ids = torch.tensor([enc['input_ids']])
    mask = torch.tensor([enc['attention_mask']])
    with torch.no_grad():
        probs = model(ids, mask)[0].softmax(-1)
    preds = probs.argmax(-1).tolist()
    runs, cur = [], None
    for i, (cs, ce) in enumerate(enc['offset_mapping']):
        if cs == ce:
            continue
        tag = preds[i]
        if tag == 1:
            if cur:
                runs.append(cur)
            cur = [cs, ce, float(probs[i].max())]
        elif tag == 2 and cur:
            cur[1] = ce
            cur[2] += float(probs[i].max())
        else:
            if cur:
                runs.append(cur)
                cur = None
    if cur:
        runs.append(cur)
    scored = [{'start': s, 'end': e, 'score': total / max(1, e - s)} for s, e, total in runs]
    return sorted(scored, key=lambda r: -r['score'])


def load(path, cls):
    checkpoint = torch.load(path, map_location='cpu', weights_only=False)
    if isinstance(checkpoint, dict) and not isinstance(checkpoint, BioModel):
        model = cls()
        model.load_state_dict(checkpoint)
        return model.eval()
    return checkpoint.eval()


def arg(flag, default):
    return Path(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else default


def main():
    # 整模型 checkpoint 需补 __main__ 类别名；state_dict 不需要
    import __main__ as entry
    entry.BioModel = BioModel
    entry.CountModel = CountModel
    tok = BertTokenizerFast.from_pretrained(SNAP)
    bio = load(arg('--bio', OUT / 'action-bio-minirbt-v2.pt'), BioModel)
    count = load(arg('--count', OUT / 'action-count-minirbt.pt'), CountModel)
    out = arg('--out', HERE / 'compose-report-repro.json')
    dump = '--dump' in sys.argv
    rows = load_rows()
    report = {}
    unseen_rows = []
    for split in ('train', 'dev', 't111-train', 'talk-dev', 'plan-dev', 'test', 'unseen'):
        subset = [r for r in rows if r['split'] == split]
        if not subset:
            continue
        count_ok, span_ok, span_total = 0, 0, 0
        for r in subset:
            enc = tok([r['text']], padding=True, return_tensors='pt')
            with torch.no_grad():
                k = max(1, int(count(enc['input_ids'], enc['attention_mask']).argmax()))
            picked = bio_runs(bio, tok, r['text'])[:k]
            count_ok += int(len(picked) == r['actionCount'])
            for act in r['actions']:
                span_total += 1
                span_ok += int(any(abs(p['start'] - act['start']) <= 1 and abs(p['end'] - act['end']) <= 1 for p in picked))
            if dump:
                unseen_rows.append({'split': split, 'id': r['id'], 'goldCount': r['actionCount'], 'predCount': k,
                                    'gold': [{'span': a['span'], 'start': a['start'], 'end': a['end']} for a in r['actions']],
                                    'picked': picked})
        report[split] = {'rows': len(subset), 'countAccuracy': round(count_ok / len(subset), 3),
                         'spanTol1': round(span_ok / span_total, 3) if span_total else None}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    if dump and unseen_rows:
        (out.parent / 'compose-rows-dump.json').write_text(json.dumps(unseen_rows, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
