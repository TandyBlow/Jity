# -*- coding: utf-8 -*-
"""T31: validator for the sanity policy seed; re-checks category ranges and
sampled deltas."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RANGES = {
    'normal_failure': (0, 0),
    'expected_danger': (-2, 0),
    'sudden_severe_threat': (-8, -3),
    'witness_major_death': (-25, -10),
    'long_safe': (1, 3),
    'relieve_major_stress': (3, 10),
}


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for row in rows:
        lo, hi = RANGES.get(row['category'], (None, None))
        if (row['deltaMin'], row['deltaMax']) != (lo, hi):
            problems.append(f"range:{row['id']}")
        if not lo <= row['delta'] <= hi:
            problems.append(f"delta:{row['id']}")
        if not 0 <= row['newSanity'] <= 100:
            problems.append(f"value:{row['id']}")
        if row['newSanity'] != max(0, min(100, row['currentSanity'] + row['delta'])):
            problems.append(f"apply:{row['id']}")
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
