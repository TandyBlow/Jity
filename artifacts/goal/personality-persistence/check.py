# -*- coding: utf-8 -*-
"""T39: re-apply the personality operations and verify the final active set and
supersede links."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def validate(row):
    records = {}
    for step in row['steps']:
        op = step['op']
        if op == 'add':
            for old in step.get('supersedes') or []:
                if old not in records or not records[old]['active']:
                    return 'bad_supersede'
                records[old]['active'] = False
            records[step['id']] = {'id': step['id'], 'text': step['text'], 'active': True}
        elif op == 'remove':
            if step['id'] not in records or not records[step['id']]['active']:
                return 'remove_missing'
            records[step['id']]['active'] = False
        else:
            return 'bad_op'
    final = {r['id']: r['active'] for r in row['finalActive']}
    actual = {rid: rec['active'] for rid, rec in records.items()}
    return 'ok' if final == actual else 'final_mismatch'


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    problems = [f"{r['id']}:{validate(r)}" for r in rows if validate(r) != 'ok']
    recovery_ok = all(any(not rec['active'] for rec in r['finalActive'])
                      for r in rows if r['scenario'] == 'recovery')
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems),
                      'recoveryHasInactive': recovery_ok}, ensure_ascii=False))


if __name__ == '__main__':
    main()
