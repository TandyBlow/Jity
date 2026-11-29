# -*- coding: utf-8 -*-
"""N75: programmatic boundary rewrite for held-out editor outputs.

Replace fact-list semicolons with periods/commas by a simple rule and measure
similarity and punctuation before/after.
"""
import difflib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ['路明非', '沈砚', '诺诺', '林亦舟', '卡斯', '秦越', '阿莉亚', '温婆婆', '博林', '芬格尔', '唐骁']
RESULT = re.compile(r'^(没有|只完成|达到|未能|无法)')


def clean(text):
    for old, new in (('，、', '，'), ('、，', '，'), ('。。', '。'), ('，，', '，'),
                     ('。，', '。'), ('，。', '。'), ('；，', '；'), ('；。', '。')):
        text = text.replace(old, new)
    text = text.strip('，；')
    if text and text[-1] not in '。！？':
        text += '。'
    return text


def fix(text):
    segments = [s.strip() for s in text.split('；') if s.strip()]
    if len(segments) <= 1:
        return clean(text)
    out = segments[0]
    for segment in segments[1:]:
        new_subject = any(segment.startswith(name) for name in NAMES)
        resultish = bool(RESULT.match(segment)) or any(k in segment[:8] for k in ('完成', '成功', '失败', '未'))
        if new_subject or resultish or len(segment) <= 6:
            out += '。' + segment
        else:
            out += '，' + segment
    return clean(out)


def main():
    data = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    folds = {s: json.load(open(HERE / f'hpc-focus-facts-{s}.json', encoding='utf8')) for s in 'ABECD'}
    rows = []
    for session in data['sessions']:
        if session['session'] not in folds:
            continue
        for turn in session['turns']:
            pred = ''
            for run in folds[session['session']]['runs']:
                for para in run['paragraphs']:
                    if para['point'] == turn['id']:
                        pred = para['pred']
            fixed = fix(pred)
            gold = turn['prose']
            rows.append({
                'id': turn['id'], 'session': session['session'],
                'before': pred, 'after': fixed,
                'simBefore': round(difflib.SequenceMatcher(None, pred, gold).ratio(), 3),
                'simAfter': round(difflib.SequenceMatcher(None, fixed, gold).ratio(), 3),
                'semicolonsBefore': pred.count('；'), 'semicolonsAfter': fixed.count('；'),
            })
    mean = lambda key: round(sum(r[key] for r in rows) / len(rows), 3)
    summary = {'turns': len(rows), 'simBefore': mean('simBefore'), 'simAfter': mean('simAfter'),
               'semicolonsBefore': mean('semicolonsBefore'), 'semicolonsAfter': mean('semicolonsAfter')}
    print(json.dumps(summary, ensure_ascii=False))
    for row in rows[:6]:
        print(row['id'], row['simBefore'], '->', row['simAfter'], '|', row['after'][:60])
    (HERE / 'boundary-fix.json').write_text(json.dumps({'summary': summary, 'rows': rows}, ensure_ascii=False, indent=1),
                                            encoding='utf8')


if __name__ == '__main__':
    main()
