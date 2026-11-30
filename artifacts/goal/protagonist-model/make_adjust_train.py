# -*- coding: utf-8 -*-
"""Build SFT rows for the adjust generator (prompt/target, input-grouped split)."""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261201
EVAL_FRACTION = 0.2


def main():
    rows = []
    for name in ('adjust-seed.jsonl', 'adjust-extra.jsonl'):
        for line in (HERE / name).read_text(encoding='utf-8').splitlines():
            if line.strip():
                rows.append(json.loads(line))
    inputs = sorted({row['input'] for row in rows})
    rng = random.Random(SEED)
    rng.shuffle(inputs)
    eval_inputs = set(inputs[:max(1, round(len(inputs) * EVAL_FRACTION))])
    out = []
    for row in rows:
        facts = '；'.join(row['visibleFacts']) if row['visibleFacts'] else '无'
        out.append({
            'id': row['id'],
            'prompt': f"玩家输入：{row['input']}\n场景事实：{facts}",
            'target': row['adjustedAction'],
            'split': 'eval' if row['input'] in eval_inputs else 'train',
            'condition': row['condition'],
            'input': row['input'],
        })
    train_inputs = {r['input'] for r in out if r['split'] == 'train'}
    assert not (train_inputs & eval_inputs)
    assert len(out) == len(rows) == 201
    assert all(r['target'] and '我' not in r['target'] and len(r['target']) <= 80 for r in out)
    (HERE / 'adjust-train.jsonl').write_text(
        '\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n', encoding='utf-8')
    counts = {s: sum(1 for r in out if r['split'] == s) for s in ('train', 'eval')}
    print('WROTE', HERE / 'adjust-train.jsonl', counts,
          'evalInputs', len(eval_inputs), 'trainInputs', len(train_inputs))


if __name__ == '__main__':
    main()
