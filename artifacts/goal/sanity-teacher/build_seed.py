# -*- coding: utf-8 -*-
"""T22: turn teacher-raw.jsonl into the sanity teacher seed and summary."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    events = {r['id']: r for r in (json.loads(line) for line in open(
        ROOT / 'artifacts/goal/sanity-recalc/events.jsonl', encoding='utf8') if line.strip())}
    raw = [json.loads(line) for line in open(HERE / 'teacher-raw.jsonl', encoding='utf8') if line.strip()]
    seed, bad = [], []
    for r in raw:
        ev = events.get(r['eventId'])
        if not ev:
            continue
        value = r.get('teacherValue')
        if not isinstance(value, int) or not 0 <= value <= 100:
            bad.append(r['eventId'])
            continue
        seed.append({
            'id': ev['id'], 'source': ev['source'], 'turnId': ev['turnId'], 'pointId': ev['pointId'],
            'characterId': ev['characterId'], 'currentSanity': ev['currentSanity'],
            'productValue': ev['sanitySet'], 'teacherValue': value,
            'teacherChanged': value != ev['sanitySet'], 'delta': value - ev['currentSanity'],
            'personality': ev['personality'], 'tasksAchieved': ev['tasksAchieved'],
            'split': ev['split'], 'promptChars': r['promptChars'],
        })
    (HERE / 'seed.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in seed),
                                     encoding='utf8')
    train = [r for r in seed if r['split'] == 'train-run']
    (HERE / 'train-seed.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in train),
                                           encoding='utf8')
    summary = {
        'teacherPrompts': len(raw), 'parsed': len(seed), 'failed': bad,
        'changedByTeacher': sum(1 for r in seed if r['teacherChanged']),
        'productIdentity': sum(1 for r in seed if r['productValue'] == r['currentSanity']),
        'bySplit': {s: sum(1 for r in seed if r['split'] == s) for s in ('train-run', 'test-scenario')},
        'changedTrainRun': sum(1 for r in train if r['teacherChanged']),
        'deltaRange': [min((r['delta'] for r in seed), default=None),
                       max((r['delta'] for r in seed), default=None)],
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
