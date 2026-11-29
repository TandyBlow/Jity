# -*- coding: utf-8 -*-
"""T97: apply the packaged gate to the 40 real runtime actions from T61 (no
sanity labels; checks over-firing on a second real sample)."""
import json
from pathlib import Path

import joblib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    gate = joblib.load(ROOT / 'artifacts/goal/sanity-gate-runtime/gate.joblib')
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-runtime-ctx/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    x = gate['vectorizer'].transform([r['action'] for r in rows])
    p = gate['clf'].predict_proba(x)[:, 1]
    out = {'n': len(rows), 'predYes': int((p >= 0.5).sum()),
           'meanP': round(float(p.mean()), 3), 'maxP': round(float(p.max()), 3),
           'fired': [r['id'] for r, v in zip(rows, p) if v >= 0.5],
           'rows': [{'id': r['id'], 'p': round(float(v), 3), 'action': r['action']}
                    for r, v in zip(rows, p)]}
    (HERE / 'probe-t61.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({k: out[k] for k in ('n', 'predYes', 'meanP', 'maxP')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
