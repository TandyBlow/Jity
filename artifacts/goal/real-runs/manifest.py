# -*- coding: utf-8 -*-
"""Build a manifest for captured real-run sessions: raw evidence + normalized rows."""
import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw-dir', default='.local/real-runs/raw')
    ap.add_argument('--rows-dir', default='artifacts/goal/real-runs/sessions')
    ap.add_argument('--out', default='artifacts/goal/real-runs/manifest.json')
    args = ap.parse_args()
    raw_dir = Path(args.raw_dir)
    rows_dir = Path(args.rows_dir)
    entries = []
    for evidence_path in sorted(raw_dir.glob('*.json')):
        data = json.loads(evidence_path.read_text(encoding='utf8'))
        if data.get('kind') != '09-product-acceptance':
            continue
        turns = data.get('turns') or []
        if not turns:
            continue
        run_id = data.get('runId')
        rows_path = rows_dir / f"{evidence_path.stem}.jsonl"
        entry = {
            'runId': run_id, 'evidence': str(evidence_path),
            'evidenceSha256': sha256(evidence_path),
            'status': data.get('status'), 'turns': len(data.get('turns') or []),
            'base': data.get('base'), 'intent': data.get('intent'),
            'startedAt': data.get('startedAt'), 'finishedAt': data.get('finishedAt'),
            'normalized': str(rows_path) if rows_path.exists() else None,
            'normalizedSha256': sha256(rows_path) if rows_path.exists() else None,
        }
        entries.append(entry)
    Path(args.out).write_text(json.dumps({'sessions': entries}, ensure_ascii=False, indent=1),
                              encoding='utf8')
    print(len(entries), 'sessions ->', args.out)


if __name__ == '__main__':
    main()
