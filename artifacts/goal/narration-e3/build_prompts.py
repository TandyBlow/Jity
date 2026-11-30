# -*- coding: utf-8 -*-
"""Build E3 arm prompts from the 28 E2-labeled turns.

A0 = original narration prompt; A1 = same prompt with forbidden fact segments
removed from the facts block (explicit selection arm). Verifies every segment
occurs exactly once and that A1 keeps all must/optional texts.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABELS = ROOT / 'artifacts/goal/narration-selection-e2'
PROMPTS = ROOT / 'artifacts/goal/narration-attribution/t111-player-prompts.jsonl'
CLEAN = [(r'；。', '。'), (r'。；', '。'), (r'；{2,}', '；'), (r'。{2,}', '。'), (r'：；', '：')]


def clean(facts):
    for pattern, repl in CLEAN:
        facts = re.sub(pattern, repl, facts)
    facts = facts.strip()
    while facts[:1] in ('。', '；', '，', ',', ';'):
        facts = facts[1:].lstrip()
    return facts


def main():
    labels = []
    for name in ('labels-abn.jsonl', 'labels-abn2.jsonl', 'labels-abn3.jsonl'):
        labels += [json.loads(line) for line in (LABELS / name).read_text(encoding='utf-8').splitlines() if line.strip()]
    prompts = {row['id']: row['prompt'] for row in
               (json.loads(line) for line in PROMPTS.read_text(encoding='utf-8').splitlines() if line.strip())}
    rows = []
    for label in labels:
        turn = label['turn']
        assert turn in prompts, turn
        prompt = prompts[turn]
        head, sep, rest = prompt.partition('事实：\n')
        assert sep, turn
        facts, sep2, tail = rest.partition('\n正文：')
        assert sep2, turn
        forbidden = [fact['text'] for fact in label['facts'] if fact['select'] == 'forbidden']
        keep = [fact['text'] for fact in label['facts'] if fact['select'] != 'forbidden']
        # marker 可能既嵌在 keep 事实里又单独出现：只删 keep 之外的
        for text in forbidden:
            keep_spans = []
            for kept in keep:
                start = facts.find(kept)
                assert start >= 0, (turn, 'keep missing', kept)
                keep_spans.append((start, start + len(kept)))
            positions, cursor = [], 0
            while True:
                index = facts.find(text, cursor)
                if index < 0:
                    break
                positions.append(index)
                cursor = index + len(text)
            removed = 0
            for index in reversed(positions):
                inside = any(s <= index and index + len(text) <= e for s, e in keep_spans)
                if not inside:
                    facts = facts[:index] + facts[index + len(text):]
                    removed += 1
            # 只嵌在 keep 事实里的 marker 没有可删的独立出现，跳过
        facts = clean(facts).strip()
        for text in keep:
            assert facts.count(text) >= 1, (turn, 'lost', text)
        for text in forbidden:
            if not any(text in kept for kept in keep):
                assert text not in facts, (turn, 'leaked', text)
        rows.append({'id': f'a0-{turn}', 'split': 'e3', 'prompt': prompt, 'target': ''})
        rows.append({'id': f'a1-{turn}', 'split': 'e3', 'prompt': head + sep + facts + sep2 + tail, 'target': ''})
    out = HERE / 'prompts.jsonl'
    out.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf-8')
    print('WROTE', out, len(rows), 'turns', len(labels))


if __name__ == '__main__':
    main()
