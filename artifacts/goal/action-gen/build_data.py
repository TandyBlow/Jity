"""S61: build a generative action-structure dataset from the two parse sets.

Input: player text. Output: one compact JSON object
{"compound": bool, "actions": [{actor,verb,target,item,location,conditions,
negated,hypothetical,reference,implicitGoal,intent,span}]}.

Sources: open-action (120 authored, 97/23) and open-action-real (50 real,
38/12). Labels are assistant-authored; the program parse is never a target.
"""
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCES = [
    ('authored', Path('D:/others/Jity/artifacts/goal/open-action/rows.jsonl')),
    ('real', ROOT / 'artifacts/goal/open-action-real/rows.jsonl'),
]
FIELDS = ['actor', 'verb', 'target', 'item', 'location', 'conditions', 'negated',
          'hypothetical', 'reference', 'implicitGoal', 'intent', 'span']


def target_of(row):
    actions = [{key: action.get(key, '空') for key in FIELDS} for action in row.get('actions') or []]
    return json.dumps({'compound': bool(row.get('compound', len(actions) > 1)), 'actions': actions},
                      ensure_ascii=False, separators=(',', ':'))


def main():
    rows = []
    for source, path in SOURCES:
        if not path.exists():
            raise SystemExit(f'missing {path}')
        shutil.copyfile(path, HERE / f'source-{source}.jsonl')
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            rows.append({
                'id': f"{source}:{row['id']}", 'source': source, 'split': row['split'],
                'input': row['text'], 'target': target_of(row),
            })
    train = [row for row in rows if row['split'] == 'train']
    test_real = [row for row in rows if row['split'] == 'test' and row['source'] == 'real']
    test_authored = [row for row in rows if row['split'] == 'test' and row['source'] == 'authored']
    for name, subset in (('train', train), ('test-real', test_real), ('test-authored', test_authored)):
        (HERE / f'{name}.jsonl').write_text(
            ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in subset), encoding='utf-8')
    print(json.dumps({'train': len(train), 'testReal': len(test_real), 'testAuthored': len(test_authored),
                      'avgTargetChars': round(sum(len(row['target']) for row in rows) / len(rows), 1)},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
