# -*- coding: utf-8 -*-
"""T10: the lexical support rule (claim in facts after punctuation stripping)
as a baseline for the support head. Writes rule-baseline.json."""
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STRIP = re.compile(r'[\s　，。；：、！？…—–\-·,.;:!?()（）【】\[\]《》<>"\'“”‘’「」『』]')


def skeleton(text):
    return STRIP.sub('', text)


def stats(rows):
    confusion = Counter()
    for row in rows:
        pred = int(skeleton(row['claim']) in skeleton(row['facts']))
        confusion[(int(row['label']), pred)] += 1
    tp, fp, fn = confusion[(1, 1)], confusion[(0, 1)], confusion[(1, 0)]
    return {'rows': len(rows), 'acc': round((tp + confusion[(0, 0)]) / len(rows), 4),
            'f1': round(2 * tp / max(1, 2 * tp + fp + fn), 4),
            'confusion': {f'{y}->{p}': n for (y, p), n in sorted(confusion.items())}}


def main():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/micro-workflow/semantic-support.jsonl',
                                        encoding='utf8') if l.strip()]
    mistport = [json.loads(l) for l in open(HERE / 'mistport-support.jsonl', encoding='utf8') if l.strip()]
    out = {field: stats([r for r in rows if r['field'] == field]) for field in ('info', 'env')}
    out['all'] = stats(rows)
    out['mistport'] = stats(mistport)
    (HERE / 'rule-baseline.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
