# -*- coding: utf-8 -*-
"""N41: learn the teacher's frame choice (search-fitting on real clauses) and
run the deterministic filler with the predicted pattern. Tests whether the
annotation bottleneck is learnable at 308 rows."""
import json
import random
import sys
from collections import Counter, defaultdict

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, '.')
sys.path.insert(0, '../narration-standalone')
import frames_filler_v1 as F
import frames_selector as S
from render_frames_v2 import PATTERNS, render
from train_frame_model import char_f1

HERE = F.HERE
PERSONS = ['路明非', '诺诺', '芬格尔', '秦越', '阿豹', '楚子航', '凯撒', '顾岚', '林亦舟', '苏茜',
           '唐骁', '周映', '沈澄', '富山雅史', '曼施坦因', '对方', '两人']


def features(row):
    text = '；'.join(row['facts'])
    feats = {}
    for key, chars in (('quote', '‘“「'), ('said', '低声说'), ('neg', '没有不未'), ('contrast', '却但'),
                       ('causal', '因为所以于是'), ('seq', '先后来'), ('ba', '把'), ('zai', '在'),
                       ('from', '从'), ('dao', '到'), ('also', '也又才便')):
        feats[key] = float(any(c in text for c in chars))
    feats['facts'] = str(min(len(row['facts']), 3))
    feats['len'] = str(min(len(text) // 12, 6))
    feats['persons'] = str(min(sum(text.count(n) for n in PERSONS), 3))
    return feats


def main():
    real = [json.loads(l) for l in open(HERE / 'frames-real-fitted.jsonl', encoding='utf8') if l.strip()]
    points = sorted({r['point'] for r in real})
    rng = random.Random(0)
    rng.shuffle(points)
    hold = set(points[:8])
    test = [r for r in real if r['point'] in hold]
    train = [r for r in real if r['point'] not in hold]
    e51 = S.load_rows()
    train_rows = [{'facts': r['facts'], 'pattern': r['pattern'],
                   'slots': r['slots'], 'roles': PATTERNS[r['pattern']][1]} for r in train] + e51
    table = S.build_table(train_rows)

    vec = DictVectorizer(sparse=True)
    X = vec.fit_transform([features(r) for r in train_rows])
    y = np.array([sorted(PATTERNS).index(r['pattern']) for r in train_rows])
    model = LogisticRegression(max_iter=3000, class_weight='balanced').fit(X, y)
    names = sorted(PATTERNS)

    acc, f1s, ratios, oracle_f1 = 0, [], [], []
    for row in test:
        p = model.predict(vec.transform([features(row)]))[0]
        pattern = names[int(p)]
        acc += pattern == row['pattern']
        slots = S.fill(row, pattern, table)
        try:
            text = render({'pattern': pattern, 'slots': slots})
        except Exception:
            continue
        f1s.append(char_f1(text.rstrip('。'), row['gold']))
        ratios.append(len(text) / max(1, len(row['gold'])))
        # oracle：用 teacher 句式
        oslots = S.fill(row, row['pattern'], table)
        try:
            otext = render({'pattern': row['pattern'], 'slots': oslots})
            oracle_f1.append(char_f1(otext.rstrip('。'), row['gold']))
        except Exception:
            pass
    out = {'test': len(test), 'trainRows': len(train_rows), 'patternAcc': round(acc / len(test), 3),
           'pipelineCharF1': round(sum(f1s) / len(f1s), 3),
           'lenRatio': round(sum(ratios) / len(ratios), 2),
           'oraclePatternCharF1': round(sum(oracle_f1) / max(1, len(oracle_f1)), 3)}
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'frames-pattern-model-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
