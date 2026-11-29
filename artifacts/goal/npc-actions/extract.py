# -*- coding: utf-8 -*-
"""T40: real NPC action records with structured parses and failure feedback
(source, fallback, issues, error). Deduped by (actor, text)."""
import glob
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))


def main():
    rows, seen = [], {}
    files = 0
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        files += 1
        for turn in data.get('turns') or []:
            for entry in turn.get('actions') or []:
                if entry.get('task') != 'action':
                    continue
                value = entry.get('value') or {}
                text = (value.get('text') or '').strip()
                if not text:
                    continue
                structured = value.get('structured') or {}
                rec = {'source': Path(path).name, 'turnId': turn.get('id'),
                       'actorId': structured.get('actorId') or entry.get('key'),
                       'text': text, 'category': structured.get('category'),
                       'targetIds': structured.get('targetIds') or [],
                       'itemIds': structured.get('itemIds') or [],
                       'destination': structured.get('destination'),
                       'actionSource': entry.get('source'), 'fallback': bool(entry.get('fallback')),
                       'issues': entry.get('issues') or [], 'error': entry.get('error')}
                key = (rec['actorId'], rec['text'])
                if key in seen:
                    seen[key]['count'] += 1
                else:
                    seen[key] = {**rec, 'id': 'npc-%03d' % (len(seen) + 1), 'count': 1}
                    rows.append(seen[key])
    (HERE / 'npc-actions.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                            encoding='utf8')
    summary = {
        'files': files, 'events': sum(r['count'] for r in rows), 'unique': len(rows),
        'actorSource': dict(Counter(r['actionSource'] for r in rows)),
        'fallback': sum(1 for r in rows if r['fallback']),
        'withError': sum(1 for r in rows if r['error']),
        'issueTypes': dict(Counter(i for r in rows for i in r['issues'])),
        'categories': dict(Counter(r['category'] for r in rows)),
        'protagonistRows': sum(1 for r in rows if r['actorId'] == 'lu'),
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
