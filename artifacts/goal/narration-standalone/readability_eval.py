# -*- coding: utf-8 -*-
"""Readability diagnostic: held-out editor outputs vs gold prose."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    return json.load(open(HERE / name, encoding='utf8'))


def pred_for(fold, turn_id):
    for run in fold['runs']:
        for para in run['paragraphs']:
            if para['point'] == turn_id:
                return para['pred']
    return ''


def stats(text):
    segments = [x for x in re.split(r'[，；。]', text) if x.strip()]
    return {
        'chars': len(text),
        'semicolons': text.count('；'),
        'punctuation': sum(text.count(c) for c in '，；。'),
        'meanSegment': round(sum(len(x) for x in segments) / len(segments), 1) if segments else 0,
    }


def main():
    data = load('focus-annotation.json')
    folds = {s: load(f'hpc-focus-facts-{s}.json') for s in 'ABECD'}
    rows = []
    for session in data['sessions']:
        if session['session'] not in folds:
            continue
        for turn in session['turns']:
            pred = pred_for(folds[session['session']], turn['id'])
            rows.append({'id': turn['id'], 'session': session['session'],
                         'pred': pred, 'gold': turn['prose'],
                         'predStats': stats(pred), 'goldStats': stats(turn['prose'])})
    for row in rows:
        ps, gs = row['predStats'], row['goldStats']
        print(f"{row['session']:<2} {row['id']:<28} pred 分号{ps['semicolons']} "
              f"段长{ps['meanSegment']:<5} | gold 分号{gs['semicolons']} 段长{gs['meanSegment']}")
    mean = lambda key, side: round(sum(r[f'{side}Stats'][key] for r in rows) / len(rows), 2)
    print(json.dumps({
        'turns': len(rows),
        'pred': {'semicolons': mean('semicolons', 'pred'), 'meanSegment': mean('meanSegment', 'pred'),
                 'chars': mean('chars', 'pred')},
        'gold': {'semicolons': mean('semicolons', 'gold'), 'meanSegment': mean('meanSegment', 'gold'),
                 'chars': mean('chars', 'gold')},
    }, ensure_ascii=False))
    (HERE / 'readability-eval.json').write_text(json.dumps({'rows': rows}, ensure_ascii=False, indent=1),
                                                encoding='utf8')


if __name__ == '__main__':
    main()
