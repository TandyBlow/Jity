# -*- coding: utf-8 -*-
"""Shared JSONL validator for data batches. Schema is a small JSON file:
{"minRows":1,"maxRows":1000,"idField":"id","idPrefix":"oa-",
 "unique":["id"],"uniqueText":"text",
 "fields":{"id":"str","text":"str","actions":"list","actions[].actor":"str"},
 "enums":{"decision":["accept","adjust"]},
 "split":{"field":"split","train":0.8,"group":"session"}}
Paths use [] for list items. Writes <path>.check.json and, with split, rewrites
the file with a per-group hash split."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

TYPES = {'str': str, 'bool': bool, 'int': int, 'float': (int, float), 'list': list, 'dict': dict}


def values_at(row, path):
    parts = path.split('.')

    def walk(node, rest):
        if not rest:
            return [node]
        head, tail = rest[0], rest[1:]
        if head.endswith('[]'):
            arr = node.get(head[:-2]) if isinstance(node, dict) else None
            if not isinstance(arr, list):
                return [None]
            return [v for item in arr for v in walk(item, tail)]
        if not isinstance(node, dict):
            return [None]
        return walk(node.get(head), tail)

    return walk(row, parts)


def check_row(row, schema):
    bad = []
    for path, kind in schema.get('fields', {}).items():
        for value in values_at(row, path):
            if kind == 'list' and not isinstance(value, list):
                bad.append(f'{path}:not-list')
            elif kind == 'dict' and not isinstance(value, dict):
                bad.append(f'{path}:not-dict')
            elif kind not in ('list', 'dict') and not isinstance(value, TYPES[kind]):
                bad.append(f'{path}:{type(value).__name__}')
            elif kind == 'str' and isinstance(value, str) and not value.strip():
                bad.append(f'{path}:empty')
    for path, allowed in schema.get('enums', {}).items():
        for value in values_at(row, path):
            if value not in allowed:
                bad.append(f'{path}:{value}')
    for path, (low, high) in schema.get('ranges', {}).items():
        for value in values_at(row, path):
            if not isinstance(value, (int, float)) or not low <= value <= high:
                bad.append(f'{path}:{value}')
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--path', required=True)
    ap.add_argument('--schema', required=True)
    args = ap.parse_args()
    path, schema = Path(args.path), json.loads(Path(args.schema).read_text(encoding='utf8'))
    rows = [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]
    bad = []
    if not schema.get('minRows', 0) <= len(rows) <= schema.get('maxRows', 10 ** 9):
        bad.append(f'rows:{len(rows)}')
    id_field = schema.get('idField', 'id')
    ids = [r.get(id_field) for r in rows]
    if len(ids) != len(set(ids)):
        bad.append('duplicate-id')
    if schema.get('idPrefix'):
        bad.extend(f'id-prefix:{i}' for i in ids if not str(i).startswith(schema['idPrefix']))
    for key in schema.get('unique', []):
        vals = [r.get(key) for r in rows]
        if len(vals) != len(set(vals)):
            bad.append(f'duplicate:{key}')
    if schema.get('uniqueText'):
        vals = [r.get(schema['uniqueText']) for r in rows]
        if len(vals) != len(set(vals)):
            bad.append(f'duplicate-text:{len(vals) - len(set(vals))}')
    for row in rows:
        bad.extend(f'{row.get(id_field)}:{p}' for p in check_row(row, schema))
    split = schema.get('split')
    if split:
        for row in rows:
            key = row.get(split.get('group', id_field))
            digest = int(hashlib.sha256(str(key).encode()).hexdigest(), 16) / 16 ** 64
            row[split['field']] = 'train' if digest < split.get('train', 0.8) else 'test'
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf8')
    summary = {'path': str(path), 'rows': len(rows), 'ids': len(set(ids)),
               'bySplit': dict(Counter(r.get('split') for r in rows)) if split else None,
               'problems': bad[:30], 'problemCount': len(bad)}
    out = path.with_suffix(path.suffix + '.check.json')
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
