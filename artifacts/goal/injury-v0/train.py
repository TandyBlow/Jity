"""S40 baselines: hand regex vs char n-gram classifier on the injury seed set.

Development-set comparison only (LOO on 76 authored rows). The third arm,
a settlement-written injury attribute, is not a text model: if the state has
the attribute its value is the label by construction, so it is reported as the
target design, not as a score.
"""
import json
import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut

HERE = Path(__file__).resolve().parent
ROWS = [json.loads(line) for line in (HERE / 'injury-v0.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
TEXTS = [row['text'] for row in ROWS]
SELF = np.array([row['labels']['self_injured'] for row in ROWS])
OTHER = np.array([row['labels']['other_injured'] for row in ROWS])
SLICES = [row['slice'] for row in ROWS]

INJURY = re.compile(r'受伤|流血|流着血|渗血|伤口|昏迷|倒地|倒在地上|站不起来|捂着|吐血|擦伤|划伤|中弹|断了|肿|瘀|疤|滴落|血丝')
NEGATION = re.compile(r'没有|没|不|未|无|完好|没事|不是我的|轻微')
HYPOTHETICAL = re.compile(r'假装|装作|装出|如果|要是|万一|若|假如|骗')
SELF_MARK = re.compile(r'我|自己|自身')
OTHER_MARK = re.compile(r'同伴|队友|伤员|他|她|楚子航|诺诺|前面有人|倒下的那个人|队友')


def regex_self(text: str) -> str:
    if HYPOTHETICAL.search(text):
        return 'unknown'
    hit = INJURY.search(text)
    if not hit:
        return 'no'
    if NEGATION.search(text):
        return 'no'
    # A third-person subject without any first-person marker is someone else's
    # injury; this is the role rule the regex cannot apply reliably.
    if OTHER_MARK.search(text) and not SELF_MARK.search(text[:hit.start()]):
        return 'no'
    return 'yes'


def loo_predict(labels):
    pred = []
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=1)
    for train_index, test_index in LeaveOneOut().split(TEXTS):
        train_texts = [TEXTS[i] for i in train_index]
        matrix = vec.fit_transform(train_texts)
        model = LogisticRegression(max_iter=1000, class_weight='balanced')
        model.fit(matrix, labels[train_index])
        pred.append(model.predict(vec.transform([TEXTS[test_index[0]]]))[0])
    return np.array(pred)


def slice_report(pred, labels):
    out = {}
    for name in sorted(set(SLICES)):
        index = [i for i, s in enumerate(SLICES) if s == name]
        out[name] = {
            'rows': len(index),
            'accuracy': round(float((pred[index] == labels[index]).mean()), 3),
            'wrong': [{'text': TEXTS[i], 'gold': labels[i], 'pred': pred[i]} for i in index if pred[i] != labels[i]],
        }
    return out


regex_pred = np.array([regex_self(text) for text in TEXTS])
clf_pred = loo_predict(SELF)
other_pred = loo_predict(OTHER)

report = {
    'rows': len(ROWS),
    'classes': {'self': sorted(set(SELF.tolist())), 'other': sorted(set(OTHER.tolist()))},
    'regex': {
        'self_accuracy': round(float((regex_pred == SELF).mean()), 3),
        'self_by_slice': slice_report(regex_pred, SELF),
    },
    'classifier': {
        'model': 'char_wb 1-3 TF-IDF + logistic regression, leave-one-out',
        'self_accuracy': round(float((clf_pred == SELF).mean()), 3),
        'self_by_slice': slice_report(clf_pred, SELF),
        'other_accuracy': round(float((other_pred == OTHER).mean()), 3),
        'other_by_slice': slice_report(other_pred, OTHER),
    },
    'structured_attribute': {
        'note': 'If action settlement writes an injury attribute, self_injured is read from state; accuracy is 1.0 by construction. Cost moves to the settlement detector, which this text set cannot evaluate.',
        'self_accuracy': 1.0,
    },
}
(HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({
    'rows': report['rows'],
    'regex_self_acc': report['regex']['self_accuracy'],
    'clf_self_acc': report['classifier']['self_accuracy'],
    'clf_other_acc': report['classifier']['other_accuracy'],
    'regex_slices': {k: v['accuracy'] for k, v in report['regex']['self_by_slice'].items()},
    'clf_slices': {k: v['accuracy'] for k, v in report['classifier']['self_by_slice'].items()},
}, ensure_ascii=False, indent=2))
