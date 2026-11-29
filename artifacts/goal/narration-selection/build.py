# -*- coding: utf-8 -*-
"""T48 batch 1: facts-unit selection rows from existing accepted turns.
Units are fact clauses; selected units are those the accepted prose expresses
(runtime rows, bigram coverage) or that the author listed as new (agent rows).
Silver labels, not hand gold; see README."""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-standalone'))
import evaluate_narration as ev
import renderer_dataset as rd

SPLIT = re.compile(r'[。；\n]+')
COMMIT = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True,
                        text=True, encoding='utf8').stdout.strip()


def git_jsonl(rel):
    """Read a tracked JSONL at HEAD, not the concurrent working tree."""
    text = subprocess.run(['git', '-C', str(ROOT), 'show', f'{COMMIT}:{rel}'],
                          capture_output=True, text=True, encoding='utf8').stdout
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def units_of(facts):
    out = []
    for clause in SPLIT.split(facts):
        clause = clause.strip(' ，,')
        if len(clause) >= 2:
            out.append(clause)
    return out


def keep_units(units, prose, threshold=0.3):
    grams = ev.bigrams(prose)
    return [i for i, u in enumerate(units) if ev.coverage(u, grams) >= threshold]


def main():
    rows = []
    accepted = git_jsonl('artifacts/goal/narration-data/accepted.jsonl')
    for rec in accepted:
        items = list(dict.fromkeys(rec.get('known', []) + rec.get('new', [])))
        units = [{'id': f'u{i + 1:02d}', 'kind': 'fact', 'text': t} for i, t in enumerate(items)]
        selected = [u['id'] for u in units if u['text'] in rec.get('new', [])]
        rows.append({'id': rec['id'], 'turn': rec['turn'], 'session': rec['turn'].split('-')[0],
                     'action': rec['action'], 'units': units, 'selected': selected,
                     'new': rec.get('new', []), 'prose': rec['prose'], 'source': 'agent'})

    runtime = git_jsonl('artifacts/goal/narration-data/accepted-runtime.jsonl')
    for rec in runtime:
        units = [{'id': f'u{i + 1:02d}', 'kind': 'fact', 'text': t}
                 for i, t in enumerate(units_of(rec['facts']))]
        selected = [units[i]['id'] for i in keep_units([u['text'] for u in units], rec['prose'])]
        rows.append({'id': rec['id'], 'turn': rec['id'].rsplit('-', 1)[0], 'session': rec['id'].split('-')[0],
                     'action': rec['action'], 'units': units, 'selected': selected,
                     'new': [units[i]['text'] for i in keep_units([u['text'] for u in units], rec['prose'])],
                     'prose': rec['prose'], 'source': 'runtime-silver'})

    focus = git_jsonl('artifacts/goal/narration-data/focus-rows-runtime.jsonl')
    for rec in focus:
        units = [{'id': f'u{i + 1:02d}', 'kind': 'fact', 'text': t}
                 for i, t in enumerate(units_of(rec['src']))]
        keep = keep_units([u['text'] for u in units], rec['tgt'])
        selected = [units[max(keep, key=lambda i: ev.coverage(units[i]['text'], ev.bigrams(rec['tgt'])))]['id']] if keep else []
        rows.append({'id': rec['id'], 'turn': rec['point'], 'session': rec['session'],
                     'action': rec['action'], 'units': units, 'selected': selected,
                     'new': [rec['tgt']], 'prose': None, 'source': 'focus-silver'})

    points = {r['id']: r for r in git_jsonl('artifacts/goal/narration-teacher/synth-points.jsonl')}
    refs = [('artifacts/goal/narration-teacher/teacher-checked.jsonl', 'teacher-harbor')]
    refs += [(f'artifacts/goal/narration-teacher/me-teacher/batch{i}.jsonl', 'teacher-assistant')
             for i in (1, 2, 3)]
    for rel, source in refs:
        for rec in git_jsonl(rel):
            point = points[rec['pointId']]
            units = [{'id': f'u{i + 1:02d}', 'kind': kind, 'text': text}
                     for i, (kind, text) in enumerate(rd.fragments(point))]
            keep = keep_units([u['text'] for u in units], rec['text'])
            rows.append({'id': f'select-{rec["pointId"]}', 'turn': rec['pointId'], 'session': source,
                         'action': point['playerLine'], 'units': units,
                         'selected': [units[i]['id'] for i in keep],
                         'new': [units[i]['text'] for i in keep],
                         'prose': rec['text'], 'source': source})

    for rec in (json.loads(line) for line in open(HERE / 'authored.jsonl', encoding='utf8') if line.strip()):
        rows.append({'id': rec['id'], 'turn': rec['id'], 'session': rec['session'],
                     'action': rec['action'], 'units': rec['units'], 'selected': rec['selected'],
                     'new': rec['new'], 'prose': None, 'source': 'authored',
                     'world': rec.get('world'), 'reason': rec.get('reason')})

    empty = sum(1 for r in rows if not r['selected'])
    rows = [r for r in rows if r['selected']]
    (HERE / 'rows-silver.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                            encoding='utf8')
    def canon(value):
        for suffix in ('-restrained', '-sensory', '-dialogue'):
            if value.endswith(suffix):
                return value[:-len(suffix)]
        return value

    labels = {}
    for path in sorted((ROOT / '.local/selection-relabel').glob('out-*.jsonl')):
        for line in open(path, encoding='utf8'):
            if line.strip():
                rec = json.loads(line)
                labels[canon(rec['id'])] = rec
    for row in rows:
        if row['source'] == 'authored':
            row['labelSource'] = 'authored'
            continue
        rec = labels.get(canon(row['id'])) or labels.get(canon(row['turn']))
        if rec:
            row['selected'] = rec['selected']
            row['new'] = rec['new']
            row['reason'] = rec.get('reason')
            row['labelSource'] = 'assistant-independent'
        else:
            row['labelSource'] = 'coverage-silver'
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    turns = {}
    for row in rows:
        key = (row['session'], row['turn'])
        old = turns.get(key)
        if old is None or ('restrained' in row['id'] and 'restrained' not in old['id']):
            turns[key] = row
    (HERE / 'turns.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                              for r in turns.values()), encoding='utf8')
    summary = {'sourceCommit': COMMIT, 'rows': len(rows), 'uniqueTurns': len(turns),
               'units': sum(len(r['units']) for r in rows),
               'selected': sum(len(r['selected']) for r in rows),
               'bySource': dict(Counter(r['source'] for r in rows)),
               'bySession': dict(Counter(r['session'] for r in rows)),
               'droppedEmpty': empty}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
