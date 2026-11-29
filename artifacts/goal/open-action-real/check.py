# -*- coding: utf-8 -*-
"""Deterministic checks for real-input open-action parses: spans are substrings,
verbs sit inside spans, spans are ordered and non-overlapping, compound is
consistent with the action count."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verb_ok(action, span):
    verb = action.get('verb') or ''
    if not verb or verb in span:
        return True
    if action.get('negated') and len(verb) >= 2:
        return any(verb[0] + neg + verb[1:] in span for neg in ('不', '没'))
    return False


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    problems = []
    for r in rows:
        text, acts = r['text'], r['actions']
        if r['compound'] != (len(acts) > 1):
            problems.append(f'{r["id"]}:compound-{r["compound"]}-{len(acts)}')
        last_end = -1
        for i, a in enumerate(acts):
            span = a.get('span') or ''
            if not span or span not in text:
                problems.append(f'{r["id"]}:span-not-substring:{span[:20]}')
                continue
            if not verb_ok(a, span):
                problems.append(f'{r["id"]}:verb-outside-span:{a["verb"]}')
            start = text.index(span)
            if start < last_end:
                problems.append(f'{r["id"]}:span-overlap-or-order:{i}')
            last_end = start + len(span)
    summary = {
        'rows': len(rows),
        'actions': sum(len(r['actions']) for r in rows),
        'compound': sum(1 for r in rows if r['compound']),
        'intents': {k: sum(1 for r in rows for a in r['actions'] if a['intent'] == k)
                    for k in ('new', 'change', 'continue', 'cancel')},
        'negated': sum(1 for r in rows for a in r['actions'] if a['negated']),
        'conditional': sum(1 for r in rows for a in r['actions'] if a['conditions']),
        'problemCount': len(problems),
        'problems': problems[:40],
    }
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
