# -*- coding: utf-8 -*-
"""T24: convert kept teacher samples into product-style SFT rows.
Prompt template mirrors .local/narr-train/sft-v13.jsonl; target is the teacher
paragraph. Also writes the eval prompts (no target) for generation tests."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = (
    '你是中文小说作者。下面是这一回合已经结算的事实，请写成 {actor} 视角的小说正文，'
    '按这一回合的内容决定长短。\n'
    '要求：只写事实里明确出现的动作、位置、外观和结果；不要复述这份清单；'
    '不要写时间、地点、人物之类的标题；不要用 Markdown；'
    '不要新增人物、地点、物品、事件、数字、伤情、往事或心理活动；'
    '事实里没有直接引用的原话时不要写对白；短句，分 2 到 3 段。\n'
    '事实：\n{facts}\n正文：\n'
)


def facts_of(point):
    return (point['playerLine'] + '。这一回合的结算结果：'
            + '；'.join(point['resultLines']) + point['factsText'])


def main():
    points = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                    encoding='utf8') if line.strip())}
    kept = [json.loads(line) for line in open(HERE / 'teacher-checked.jsonl', encoding='utf8')
            if line.strip()]
    train = [json.loads(line) for line in open(HERE / 'train-samples.jsonl', encoding='utf8') if line.strip()]
    train_ids = {s['pointId'] for s in train}
    sft = []
    for s in kept:
        p = points[s['pointId']]
        sft.append({'id': s['pointId'], 'source': 'harbor-teacher',
                    'prompt': TEMPLATE.format(actor=p['actor'], facts=facts_of(p)),
                    'target': s['text'], 'split': 'train' if s['pointId'] in train_ids else 'eval'})
    (HERE / 'sft-teacher.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in sft), encoding='utf8')
    evl = [r for r in sft if r['split'] == 'eval']
    (HERE / 'eval-prompts.jsonl').write_text(
        ''.join(json.dumps({'id': r['id'], 'prompt': r['prompt']}, ensure_ascii=False) + '\n' for r in evl),
        encoding='utf8')
    print(json.dumps({'sftRows': len(sft), 'train': len(sft) - len(evl), 'eval': len(evl)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
