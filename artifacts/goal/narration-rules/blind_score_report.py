# -*- coding: utf-8 -*-
"""Decode a blind score sheet into per-arm means and preferences.

Usage: python blind_score_report.py <scores.json> [blind-8|tuple-blind]
Scores: [{"id": ..., "甲": {"fact","coherence","natural","rank"}, "乙": {...}}, ...]
"""
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    scores_path = Path(sys.argv[1])
    packet = sys.argv[2] if len(sys.argv) > 2 else 'blind-8'
    base = HERE / packet
    key = json.load(open(base / 'key.json', encoding='utf8'))
    scores = json.load(open(scores_path, encoding='utf8'))
    if isinstance(scores, dict):
        scores = [dict(v, id=k) for k, v in scores.items()]
    dims = ['fact', 'coherence', 'natural']
    per_arm = {}
    prefs = {'甲': 0, '乙': 0, '相当': 0}
    pref_arms = {}
    for row in scores:
        pid = row['id']
        if pid not in key:
            continue
        labels = key[pid]
        for label in ('甲', '乙'):
            arm = labels[label]
            vals = [row[label][d] for d in dims if isinstance(row[label].get(d), (int, float)) and row[label][d] > 0]
            if not vals:
                continue
            per_arm.setdefault(arm, {'fact': [], 'coherence': [], 'natural': []})
            for d in dims:
                v = row[label].get(d)
                if isinstance(v, (int, float)) and v > 0:
                    per_arm[arm][d].append(v)
        rank = row.get('rank') or ''
        prefs[rank] = prefs.get(rank, 0) + 1
        if rank in ('甲', '乙'):
            pref_arms[labels[rank]] = pref_arms.get(labels[rank], 0) + 1
    print('rows', len(scores))
    for arm, vals in per_arm.items():
        print(arm, {d: round(statistics.mean(v), 2) for d, v in vals.items() if v}, 'n=', len(vals['fact']))
    print('preferences', prefs, 'decoded', pref_arms)


if __name__ == '__main__':
    main()
