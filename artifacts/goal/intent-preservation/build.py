# -*- coding: utf-8 -*-
"""T35: protagonist intent-preservation rows. Same player intent under five
personas, with one decision that keeps the stated verb+object and one that
replaces it with a persona-typical action. Labels are program-checked by verb
and object presence."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
INPUTS = [
    ('砸开器材箱', '砸开', '器材箱'), ('踹开锁门', '踹开', '锁门'),
    ('撞开检修门', '撞开', '检修门'), ('硬闯钟楼门', '硬闯', '钟楼门'),
    ('撬开药柜', '撬开', '药柜'), ('拖走沙袋', '拖走', '沙袋'),
    ('扯断绳子', '扯断', '绳子'), ('翻过矮墙', '翻过', '矮墙'),
]
PERSONAS = [
    ('cautious', '先确认门锁和周围动静，'), ('impulsive', '没等别人说完就抬手，'),
    ('injured', '扶着墙缓了一口气，'), ('low_sanity', '手有点抖，还是'),
    ('duty', '按值守规矩先报了一声，'),
]


def main():
    rows, counter = [], 0
    for text, verb, obj in INPUTS:
        for persona, style in PERSONAS:
            counter += 1
            rows.append({'id': 'intent-%03d-preserved' % counter, 'input': '玩家：' + text,
                         'persona': persona, 'verb': verb, 'object': obj,
                         'decision': style + verb + '了' + obj + '。', 'label': 'preserved'})
            rows.append({'id': 'intent-%03d-replaced' % counter, 'input': '玩家：' + text,
                         'persona': persona, 'verb': verb, 'object': obj,
                         'decision': style + '只检查了门锁，退到一边，没有碰' + obj + '。',
                         'label': 'replaced'})
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    summary = {'rows': len(rows), 'preserved': sum(1 for r in rows if r['label'] == 'preserved'),
               'replaced': sum(1 for r in rows if r['label'] == 'replaced'),
               'inputs': len(INPUTS), 'personas': len(PERSONAS)}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
