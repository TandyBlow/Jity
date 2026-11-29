# -*- coding: utf-8 -*-
"""Compare the authored labels with the blind second annotation."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ['out-v1.jsonl', 'out-v2a.jsonl', 'out-v2b1.jsonl', 'out-v2b2.jsonl', 'out-v3.jsonl']
FIELDS = ['self_injured', 'other_injured', 'certainty', 'temporal', 'negated', 'hypothetical', 'severity']


def main():
    rows = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'injury-v1.jsonl', encoding='utf8')
                                 if line.strip())}
    outs = [json.loads(line) for f in FILES for line in open(HERE / 'verify' / f, encoding='utf8')
            if line.strip()]
    agree, total, dis = Counter(), Counter(), []
    for out in outs:
        want, got = rows[out['id']]['labels'], out['labels']
        for field in FIELDS:
            total[field] += 1
            if want[field] == got[field]:
                agree[field] += 1
            elif field == 'self_injured':
                dis.append({'id': out['id'], 'authored': want[field], 'blind': got[field],
                            'text': rows[out['id']]['text']})
    summary = {'rows': len(outs), 'agreement': {f: round(agree[f] / total[f], 3) for f in FIELDS},
               'counts': {f: f'{agree[f]}/{total[f]}' for f in FIELDS},
               'selfDisagreements': dis}
    (HERE / 'verify' / 'agreement.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                   encoding='utf8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'selfDisagreements'}, ensure_ascii=False, indent=1))
    print('selfDisagreements', len(dis))


if __name__ == '__main__':
    main()
