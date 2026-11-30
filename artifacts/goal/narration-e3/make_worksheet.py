# -*- coding: utf-8 -*-
"""Build a blinded judging worksheet from preds.json (run after generation).

Per turn the two arms are assigned to codes X/Y by a hash of the turn id; the
mapping goes to key.json, which the judge does not open until verdicts are
written. Sentences are split on 。！？ and newlines.
"""
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABELS = ROOT / 'artifacts/goal/narration-selection-e2'
PROMPTS = ROOT / 'artifacts/goal/narration-attribution/t111-player-prompts.jsonl'


def load_labels():
    labels = {}
    for name in ('labels-abn.jsonl', 'labels-abn2.jsonl', 'labels-abn3.jsonl'):
        for line in (LABELS / name).read_text(encoding='utf-8').splitlines():
            if line.strip():
                row = json.loads(line)
                labels[row['turn']] = row
    return labels


def sentences_of(text):
    parts = [part.strip() for part in re.split(r'[。！？\n]+', text) if part.strip()]
    return parts


def main():
    preds = json.loads((HERE / 'preds.json').read_text(encoding='utf-8'))['rows']
    prompts = {row['id']: row['prompt'] for row in
               (json.loads(line) for line in PROMPTS.read_text(encoding='utf-8').splitlines() if line.strip())}
    labels = load_labels()
    by_turn = {}
    for row in preds:
        arm, turn = row['id'].split('-', 1)
        by_turn.setdefault(turn, {})[arm] = row
    worksheet, key = [], {}
    for turn in sorted(by_turn):
        arms = by_turn[turn]
        if set(arms) != {'a0', 'a1'}:
            continue
        order = sorted(arms, key=lambda arm: hashlib.md5(f'{turn}:{arm}'.encode()).hexdigest())
        key[turn] = {'X': order[0], 'Y': order[1]}
        facts = prompts[turn].split('事实：\n', 1)[1].split('\n正文：', 1)[0]
        label_rows = [{'select': fact['select'], 'role': fact['role'], 'text': fact['text']}
                      for fact in labels[turn]['facts']]
        for code, arm in zip(('X', 'Y'), order):
            worksheet.append({'turn': turn, 'arm': code,
                              'sentences': sentences_of(arms[arm]['pred']),
                              'facts': facts, 'labels': label_rows})
    (HERE / 'worksheet.jsonl').write_text(
        '\n'.join(json.dumps(row, ensure_ascii=False) for row in worksheet) + '\n', encoding='utf-8')
    (HERE / 'key.json').write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'turns': len(key), 'rows': len(worksheet)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
