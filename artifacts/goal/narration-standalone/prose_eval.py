# -*- coding: utf-8 -*-
"""N56: input-vs-prose diagnostic.

How much prose restates the player input, and how much of the turn's new
facts it delivers. Diagnostic only; not a quality gate.
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def bigrams(text):
    text = ''.join(ch for ch in text if ch not in '，。；：、！？“”（）\n ')
    return {text[i:i + 2] for i in range(len(text) - 1)}


def recall(text, source):
    tb, sb = bigrams(text), bigrams(source)
    return len(tb & sb) / len(tb) if tb else 0.0


def coverage(prose, items):
    pb = bigrams(prose)
    vals = []
    for item in items:
        ib = bigrams(item)
        vals.append(len(ib & pb) / len(ib) if ib else 0.0)
    return sum(vals) / len(vals) if vals else 0.0


def old_prose(rev):
    out = subprocess.run(
        ['git', 'show', f'{rev}:artifacts/goal/narration-standalone/focus-annotation.json'],
        cwd=REPO, capture_output=True, text=True, encoding='utf8')
    if out.returncode != 0:
        return {}
    data = json.loads(out.stdout)
    return {turn['id']: turn['prose'] for session in data['sessions'] for turn in session['turns']}


def main():
    data = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    old = old_prose('a88b62d5')
    rows = []
    for session in data['sessions']:
        for turn in session['turns']:
            row = {'session': session['session'], 'id': turn['id'],
                   'inputRecall': round(recall(turn['prose'], turn['action']), 3),
                   'newCoverage': round(coverage(turn['prose'], turn['new']), 3)}
            if turn['id'] in old:
                row['oldInputRecall'] = round(recall(old[turn['id']], turn['action']), 3)
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False))
    current = [row['inputRecall'] for row in rows]
    matched = [row['inputRecall'] for row in rows if 'oldInputRecall' in row]
    previous = [row['oldInputRecall'] for row in rows if 'oldInputRecall' in row]
    mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None
    print(json.dumps({
        'meanInputRecall': mean(current),
        'meanMatchedInputRecall': mean(matched),
        'meanOldInputRecall': mean(previous),
        'meanNewCoverage': mean([row['newCoverage'] for row in rows]),
        'turns': len(rows),
        'matchedTurns': len(matched),
    }, ensure_ascii=False))
    (HERE / 'prose-eval.json').write_text(json.dumps({'rows': rows}, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
