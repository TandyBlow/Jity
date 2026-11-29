# -*- coding: utf-8 -*-
"""T47 baselines on the authored injury set: naive keyword, keyword with a
negation/pretense window, and a char n-gram classifier. Test split is 10 rows
per slice; slice-held-out fits show cross-capability transfer."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
KW = re.compile(r'伤|血|疼|痛|肿|破|裂|昏迷|晕|抽筋|烫|割|划|崴|扭|擦伤|淤青|绷带|石膏|缝|疤')
NEG = re.compile(r'(没|没有|不|未|别|无)[^，。；！？]{0,4}$')
PRE = re.compile(r'假装|装作|装成|装出|装得|要是|如果|万一|假如|若')


def rule(text, use_negation):
    if not KW.search(text):
        return 'no'
    if not use_negation:
        return 'yes'
    for clause in re.split(r'[，。；！？]', text):
        if not KW.search(clause):
            continue
        if PRE.search(clause):
            continue
        pos = KW.search(clause).start()
        prefix = clause[max(0, pos - 5):pos]
        if NEG.search(prefix) or re.search(r'没事|一点事都没有|毫发无伤|完好无损', clause):
            continue
        return 'yes'
    return 'no'


def report(name, y, pred):
    labels = ['yes', 'no', 'unknown']
    binary = [(a, b) for a, b in zip(y, pred) if a != 'unknown']
    return {'name': name, 'acc3': round(accuracy_score(y, pred), 3),
            'f1macro3': round(f1_score(y, pred, average='macro', labels=labels), 3),
            'binaryAcc': round(accuracy_score([a for a, _ in binary], [b for _, b in binary]), 3) if binary else None,
            'pred': dict(Counter(pred))}


def main():
    rows = [json.loads(line) for line in open(HERE / 'injury-v1.jsonl', encoding='utf8') if line.strip()]
    train = [r for r in rows if r['split'] == 'train']
    test = [r for r in rows if r['split'] == 'test']
    y = [r['labels']['self_injured'] for r in test]
    out = {'rows': {'train': len(train), 'test': len(test)},
           'baselines': [report('keyword', y, [rule(r['text'], False) for r in test]),
                         report('keyword+negation', y, [rule(r['text'], True) for r in test])]}

    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    x_train = vec.fit_transform([r['text'] for r in train])
    x_test = vec.transform([r['text'] for r in test])
    clf = LogisticRegression(max_iter=2000, class_weight='balanced')
    clf.fit(x_train, [r['labels']['self_injured'] for r in train])
    out['baselines'].append(report('char-ngram', y, clf.predict(x_test).tolist()))

    loo = []
    for name in sorted({r['slice'] for r in rows}):
        tr = [r for r in rows if r['slice'] != name]
        te = [r for r in rows if r['slice'] == name]
        v = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
        m = LogisticRegression(max_iter=2000, class_weight='balanced')
        m.fit(v.fit_transform([r['text'] for r in tr]), [r['labels']['self_injured'] for r in tr])
        pred = m.predict(v.transform([r['text'] for r in te])).tolist()
        loo.append({'slice': name, 'acc': round(accuracy_score([r['labels']['self_injured'] for r in te], pred), 3),
                    'f1macro': round(f1_score([r['labels']['self_injured'] for r in te], pred,
                                              average='macro', labels=['yes', 'no', 'unknown']), 3)})
    out['sliceHeldOut'] = loo
    out['sliceHeldOutMean'] = round(float(np.mean([x['acc'] for x in loo])), 3)
    (HERE / 'probe.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
