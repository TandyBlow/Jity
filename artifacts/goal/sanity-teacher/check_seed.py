# -*- coding: utf-8 -*-
"""T22: invariants for the sanity teacher seed."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(line) for line in open(HERE / 'seed.jsonl', encoding='utf8') if line.strip()]
    train = [json.loads(line) for line in open(HERE / 'train-seed.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for r in rows:
        if not isinstance(r.get('teacherValue'), int) or not 0 <= r['teacherValue'] <= 100:
            problems.append(f"teacher_range:{r.get('id')}")
        if not r.get('personality'):
            problems.append(f"no_personality:{r.get('id')}")
        if r.get('teacherChanged') != (r.get('teacherValue') != r.get('productValue')):
            problems.append(f"flag_mismatch:{r.get('id')}")
        if r.get('delta') != r.get('teacherValue') - r.get('currentSanity'):
            problems.append(f"delta_mismatch:{r.get('id')}")
    for r in train:
        if r.get('split') != 'train-run':
            problems.append(f"test_row_in_train:{r.get('id')}")
    print(json.dumps({'rows': len(rows), 'trainRows': len(train), 'problems': problems}, ensure_ascii=False))
    print('total problems', len(problems))


if __name__ == '__main__':
    main()
