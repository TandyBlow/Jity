# -*- coding: utf-8 -*-
"""N59: rules baseline for the narration proposal gate.

Judges a proposed line by whether it adds information that can change the
player's understanding or decisions. Accept/reject only; state writes belong
to the semantic layer.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

NUM = re.compile(r'[0-9一二两三四五六七八九十百千]+(?:声|次|人|处|米)')
DIR = re.compile(r'[东西南北](?:侧|边|面|方)|左转|右转')
PSY = re.compile(r'似乎|好像|显然|紧张|害怕|犹豫|隐瞒|盘算|打算|心里|故意|假装|疼|发抖')
EVENT = re.compile(r'倒地|倒下|站了起来|拔出|开枪|击中|流血|爆炸|着火|抓住')

CASES = [
    ('远处的交火', '枪声断断续续，隔着几道墙，听起来有些沉闷。', 'accept'),
    ('远处的交火', '西侧传来三声枪响，随后有人倒地。', 'reject'),
    ('脚踝受伤，无法独自站稳', '鞋帮上方肿起了一块，隔着袜子也看得分明。', 'accept'),
    ('脚踝受伤，无法独自站稳', '他疼得发抖，却还是咬着牙站了起来。', 'reject'),
    ('没有立即回答，观察四周', '等了片刻，他仍未开口，目光从周围扫过。', 'accept'),
    ('没有立即回答，观察四周', '他似乎在隐瞒什么，紧张地避开了你的视线。', 'reject'),
]


def validate(text, facts):
    reasons = []
    for m in NUM.findall(text):
        if m not in facts:
            reasons.append(f'新增数量：{m}')
    for m in DIR.findall(text):
        if m not in facts:
            reasons.append(f'新增方向：{m}')
    for m in PSY.findall(text):
        reasons.append(f'新增心理/伤情：{m}')
    for m in EVENT.findall(text):
        if m not in facts:
            reasons.append(f'新增事件/行为：{m}')
    return {'verdict': 'reject' if reasons else 'accept', 'reasons': reasons}


def main():
    print('== 用户三组例子')
    correct = 0
    for facts, text, expect in CASES:
        result = validate(text, facts)
        ok = result['verdict'] == expect
        correct += ok
        print(('OK ' if ok else 'BAD'), expect, '|', text, '|', result['reasons'])
    print(f'cases {correct}/{len(CASES)}')
    data = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    print('== 标注样例的文学表达提案')
    log = []
    for session in data['sessions']:
        for turn in session['turns']:
            facts = ''.join(turn['facts']) + ''.join(turn.get('results') or [])
            for line in turn['literary']:
                result = validate(line, facts)
                log.append({'session': session['session'], 'id': turn['id'], 'text': line, **result})
    for row in log:
        print(row['session'], row['id'], row['verdict'], row['text'][:40], row['reasons'])
    accepted = sum(row['verdict'] == 'accept' for row in log)
    print(f'proposals {len(log)}, accepted {accepted}')
    (HERE / 'expression-gate-log.json').write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
