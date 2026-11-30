# -*- coding: utf-8 -*-
"""Build the results-SFT pilot file: 8 train rows + 5 eval rows.

Train = derived records uo-01/02/03/05/06/08/10/15; eval = held-out uo-04/07/16
plus the two positive records rsft-02/03. target is stored as a JSON string.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRAIN = ('rsft-dr-uo-01', 'rsft-dr-uo-02', 'rsft-dr-uo-03', 'rsft-dr-uo-05',
         'rsft-dr-uo-06', 'rsft-dr-uo-08', 'rsft-dr-uo-10', 'rsft-dr-uo-15')
EVAL_DERIVED = ('rsft-dr-uo-04', 'rsft-dr-uo-07', 'rsft-dr-uo-16')
EVAL_POSITIVE = ('rsft-02-hand-goggles', 'rsft-03-place-map')


def main():
    derived = {row['id']: row for row in
               (json.loads(line) for line in (HERE / 'records-dragon.jsonl').read_text(encoding='utf-8').splitlines() if line.strip())}
    original = {row['id']: row for row in
                (json.loads(line) for line in (HERE / 'records.jsonl').read_text(encoding='utf-8').splitlines() if line.strip())}
    rows = []
    for split, ids, source in (('train', TRAIN, derived), ('eval', EVAL_DERIVED, derived),
                               ('eval', EVAL_POSITIVE, original)):
        for record_id in ids:
            record = source[record_id]
            rows.append({'id': record_id, 'split': split, 'prompt': record['prompt'],
                         'target': json.dumps(record['target'], ensure_ascii=False)})
    out = HERE / 'pilot.jsonl'
    out.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf-8')
    print('WROTE', out, len(rows), 'train', sum(1 for r in rows if r['split'] == 'train'))


if __name__ == '__main__':
    main()
