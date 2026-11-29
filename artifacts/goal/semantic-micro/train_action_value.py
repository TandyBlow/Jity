#!/usr/bin/env python3
"""First learned action-value probe: 3-class outcome model on space-arm runs.

Features come from the space_action console records (verb + ranker reasons).
Labels come from the next settled outcome for the same actor. The pairing is
approximate (one actor may have several facts per action); runs are split by
file, never randomly, to keep a run's policy out of both sides.
"""
import glob
import json
import re
from collections import Counter, defaultdict

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

FILES = sorted(glob.glob('results/product/evidence/smoke-space*-extra6-*.json'))
DATASET = 'artifacts/goal/semantic-micro/action-value-dataset.v0.jsonl'
OUT = 'artifacts/goal/semantic-micro/action-value.v0.json'
VERBS = ['走向', '询问', '提醒', '检查', '确认', '报告', '查看', '求助', '等待', '委派', '守住', '示意', '观察', '递给', '放下']
STAGES = ['approach', 'confirm', 'coordinate', 'delegate', 'hold', 'support']
FLAGS = ['task', 'benefit', 'personality', 'goal_names_entity', 'urgent_goal', 'scene_danger',
         'follow_up_after_move', 'wander_after_move', 'recent_signature', 'recent_failed',
         'new_verb', 'delegated', 'delegated_own_urgent', 'critical_task', 'stage_done']
LABELS = ['completed', 'partial', 'failed']


def features(verb, reasons):
    row = {f'verb={v}': 1.0 for v in VERBS if v == verb}
    for flag in FLAGS:
        row[f'flag={flag}'] = 1.0 if flag in reasons else 0.0
    for stage in STAGES:
        row[f'stage={stage}'] = 1.0 if f'stage_{stage}' in reasons else 0.0
    return row


def load():
    import os
    if os.path.exists(DATASET):
        return [json.loads(line) for line in open(DATASET, encoding='utf-8') if line.strip()]
    samples = []
    for path in FILES:
        data = json.load(open(path, encoding='utf-8'))
        lines = (data.get('environment') or {}).get('ggmlConsole') or []
        acts = defaultdict(list)
        outs = defaultdict(list)
        for line in lines:
            m = re.search(r'\[world-local space\] (\S+) task=(\S+) verb=(\S+)(.*?)reasons=(\S+)', line)
            if m:
                acts[m.group(1)].append((m.group(2), m.group(3), m.group(5)))
            o = re.search(r'\[world-local space-outcome\] (\S+) (\S+)', line)
            if o:
                outs[o.group(1)].append(o.group(2))
        for actor, rows in acts.items():
            seq = outs.get(actor, [])
            for i, (task, verb, reasons) in enumerate(rows):
                if i >= len(seq):
                    continue
                outcome = seq[i]
                label = 'failed' if outcome in ('failed', 'blocked', 'unaffected') else outcome
                if label not in LABELS:
                    continue
                samples.append({'file': path.split('/')[-1], 'actor': actor, 'verb': verb,
                                'task': task, 'reasons': reasons.split('+'), 'label': label})
    return samples


def run_number(path):
    m = re.search(r'smoke-space(\d+)-extra6', path)
    return int(m.group(1)) if m else -1


def main():
    samples = load()
    files = sorted({s['file'] for s in samples}, key=run_number)
    test_files = set(files[-3:])
    train = [s for s in samples if s['file'] not in test_files]
    test = [s for s in samples if s['file'] in test_files]
    names = sorted({name for s in samples for name in features(s['verb'], s['reasons'])})

    def matrix(rows):
        return [[features(s['verb'], s['reasons']).get(name, 0.0) for name in names] for s in rows]

    model = LogisticRegression(max_iter=2000, multi_class='multinomial')
    model.fit(matrix(train), [s['label'] for s in train])
    pred = model.predict(matrix(test))
    truth = [s['label'] for s in test]
    majority = Counter(s['label'] for s in train).most_common(1)[0][1] / len(train)
    print(f'train={len(train)} test={len(test)} files={len(files)} test_files={sorted(test_files)}')
    print(f'majority_baseline={majority:.3f} accuracy={accuracy_score(truth, pred):.3f}')
    print(classification_report(truth, pred, labels=LABELS, zero_division=0))
    print('confusion', confusion_matrix(truth, pred, labels=LABELS).tolist())
    weights = {label: {name: round(float(value), 4) for name, value in zip(names, row)}
               for label, row in zip(model.classes_, model.coef_)}
    payload = {'feature_names': names, 'classes': list(model.classes_), 'weights': weights,
               'samples': {'train': len(train), 'test': len(test), 'files': len(files)},
               'accuracy': round(float(accuracy_score(truth, pred)), 4),
               'majority_baseline': round(float(majority), 4)}
    with open(OUT, 'w', encoding='utf-8') as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    top = sorted(zip(names, model.coef_[0]), key=lambda row: -abs(row[1]))[:10]
    print('top weights for', model.classes_[0], [(n, round(float(v), 2)) for n, v in top])


if __name__ == '__main__':
    main()
