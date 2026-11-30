# -*- coding: utf-8 -*-
"""Distillation baseline for the protagonist decision policy (S31b).

Model A: decision tree on the schema flags the policy already uses.
Model B: char n-gram TF-IDF + context one-hots, no policy regex flags.
Target: labels.program.decision (the current program policy). Labels are
synthetic; this measures fidelity and the policy's blind spots, not truth.

Run: PYTHONUTF8=1 python artifacts/goal/protagonist-model/train.py
"""
import copy
import hashlib
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.model_selection import GroupShuffleSplit
from sklearn.tree import DecisionTreeClassifier

HERE = Path(__file__).resolve().parent
DATA = HERE / 'dataset.jsonl'
SUMMARY = HERE / 'dataset-summary.json'
REPORT = HERE / 'train-report.json'
SEED = 20261129
DECISION_ORDER = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']


def load_rows():
    return [json.loads(line) for line in DATA.read_text(encoding='utf8').splitlines() if line.strip()]


def dict_a(row):
    return {
        f"risk={row['intent']['verbClass']}": 1,
        'lockInText': row['intent']['lockInText'],
        'worldLocked': row['world']['locked'],
        'dangerScene': row['scene']['danger'],
        'dangerInText': row['intent']['dangerInText'],
        'cautious': row['actor']['traits']['cautious'],
        'impulsive': row['actor']['traits']['impulsive'],
        'sanity': row['actor']['sanity'],
        f"task={row['actor']['task']['conflict']}": 1,
        f"outcome={row['actor']['recentOutcome']['kind']}": 1,
        f"target={row['intent']['target']['kind']}": 1,
        f"location={row['intent']['target']['location']}": 1,
    }


def dict_b(row):
    return {
        'personality': row['actor']['personalityId'],
        'task': row['actor']['task']['conflict'],
        'outcome': row['actor']['recentOutcome']['kind'],
        'target': row['intent']['target']['kind'],
        'dangerScene': row['scene']['danger'],
        'worldLocked': row['world']['locked'],
        'sanity': row['actor']['sanity'] / 100.0,
    }


def eval_block(y_true, y_pred):
    labels = [l for l in DECISION_ORDER if l in set(y_true) | set(y_pred)]
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    precision, recall, f1, support = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    per_class = {
        label: {
            'precision': round(float(precision[i]), 4),
            'recall': round(float(recall[i]), 4),
            'f1': round(float(f1[i]), 4),
            'support': int(support[i]),
        } for i, label in enumerate(labels)
    }
    supported = [(label, float(recall[i]), int(support[i])) for i, label in enumerate(labels) if support[i] > 0]
    weakest = min(supported, key=lambda item: (item[1], -item[2])) if supported else None
    return {
        'n': int(len(y_true)),
        'accuracy': round(float(accuracy_score(y_true, y_pred)), 4),
        'macroF1': round(float(f1_score(y_true, y_pred, labels=labels, average='macro', zero_division=0)), 4),
        'perClass': per_class,
        'confusion': {'labels': labels, 'matrix': matrix.tolist()},
        'weakestClass': weakest[0] if weakest else None,
        'weakestRecall': round(weakest[1], 4) if weakest else None,
    }


def group_split(rows, key, test_size=0.2):
    groups = np.array([key(r) for r in rows])
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=SEED)
    train_idx, test_idx = next(splitter.split(np.zeros(len(rows)), groups=groups))
    return [rows[i] for i in train_idx], [rows[i] for i in test_idx]


def probe(rows, predicate, mutate, predict_many):
    base = [r for r in rows if predicate(r)]
    if not base:
        return {'n': 0, 'changed': 0, 'rate': None}
    clones = []
    for row in base:
        clone = copy.deepcopy(row)
        mutate(clone)
        clones.append(clone)
    before = predict_many(base)
    after = predict_many(clones)
    changed = int(sum(a != b for a, b in zip(before, after)))
    return {'n': len(base), 'changed': changed, 'rate': round(changed / len(base), 4)}


def task_flip_predicate(row):
    return (
        row['labels']['program']['decision'] == 'accept'
        and row['intent']['verbClass'] != 'none'
        and row['actor']['task']['id'] != 'none'
        and row['actor']['task']['conflict'] == 'compatible'
    )


def flip_task(row):
    row['actor']['task']['conflict'] = 'critical'


def outcome_flip_predicate(row):
    return row['actor']['recentOutcome']['kind'] == 'none'


def flip_outcome(row):
    row['actor']['recentOutcome'] = {'kind': 'same_target_failure', 'text': '上次对同一目标动手失败，门和锁纹丝不动。'}


def lock_flip_predicate(row):
    return True


def flip_lock(row):
    row['world']['locked'] = not row['world']['locked']


def fit_model_a(train_rows, test_rows):
    vectorizer = DictVectorizer(sparse=False)
    x_train = vectorizer.fit_transform([dict_a(r) for r in train_rows])
    x_test = vectorizer.transform([dict_a(r) for r in test_rows])
    model = DecisionTreeClassifier(max_depth=10, min_samples_leaf=5, random_state=SEED)
    model.fit(x_train, [r['labels']['program']['decision'] for r in train_rows])
    names = vectorizer.get_feature_names_out()
    order = np.argsort(model.feature_importances_)[::-1][:12]
    importances = [
        {'feature': str(names[i]), 'importance': round(float(model.feature_importances_[i]), 4)}
        for i in order if model.feature_importances_[i] > 0
    ]
    predict = lambda rows: model.predict(vectorizer.transform([dict_a(r) for r in rows]))
    return model, predict, importances


def fit_model_b(train_rows):
    text_vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=2, max_features=20000)
    text_train = text_vectorizer.fit_transform([r['intent']['text'] for r in train_rows])
    context_vectorizer = DictVectorizer(sparse=True)
    context_train = context_vectorizer.fit_transform([dict_b(r) for r in train_rows])
    x_train = hstack([text_train, context_train]).tocsr()
    model = LogisticRegression(max_iter=2000, C=1.0, random_state=SEED)
    model.fit(x_train, [r['labels']['program']['decision'] for r in train_rows])

    def predict(rows):
        text = text_vectorizer.transform([r['intent']['text'] for r in rows])
        context = context_vectorizer.transform([dict_b(r) for r in rows])
        return model.predict(hstack([text, context]).tocsr())

    return model, predict, {'textFeatures': int(len(text_vectorizer.vocabulary_)), 'contextFeatures': int(len(context_vectorizer.get_feature_names_out()))}


def preferred_reference(rows):
    critical_accept = [
        r for r in rows
        if r['labels']['program']['decision'] == 'accept'
        and r['intent']['verbClass'] != 'none'
        and r['actor']['task']['conflict'] == 'critical'
    ]
    counts = Counter(r['labels']['preferred']['decision'] for r in critical_accept)
    non_accept = len(critical_accept) - counts['accept']
    return {
        'criticalAcceptRows': len(critical_accept),
        'preferredCounts': dict(counts),
        'preferredNonAcceptRate': round(non_accept / len(critical_accept), 4) if critical_accept else None,
    }


def mixed_seed_sweep(rows, seeds=range(20)):
    """Both-traits-true rows are absent from training; tree split order is arbitrary."""
    train_rows = [r for r in rows if r['actor']['personalityId'] != 'mixed']
    test_rows = [r for r in rows if r['actor']['personalityId'] == 'mixed']
    vectorizer = DictVectorizer(sparse=False)
    x_train = vectorizer.fit_transform([dict_a(r) for r in train_rows])
    x_test = vectorizer.transform([dict_a(r) for r in test_rows])
    y_train = [r['labels']['program']['decision'] for r in train_rows]
    y_test = [r['labels']['program']['decision'] for r in test_rows]
    accuracies = []
    for seed in seeds:
        model = DecisionTreeClassifier(max_depth=10, min_samples_leaf=5, random_state=seed)
        model.fit(x_train, y_train)
        accuracies.append(round(float(accuracy_score(y_test, model.predict(x_test))), 4))
    return {
        'seeds': len(accuracies),
        'accuracies': accuracies,
        'min': min(accuracies),
        'median': round(float(np.median(accuracies)), 4),
        'max': max(accuracies),
        'below90': sum(a < 0.9 for a in accuracies),
    }


def run_split(name, train_rows, test_rows):
    y_train = [r['labels']['program']['decision'] for r in train_rows]
    y_test = [r['labels']['program']['decision'] for r in test_rows]
    y_preferred = [r['labels']['preferred']['decision'] for r in test_rows]
    result = {'name': name, 'trainRows': len(train_rows), 'testRows': len(test_rows), 'trainClassCounts': dict(Counter(y_train))}

    _, predict_a, importances = fit_model_a(train_rows, test_rows)
    pred_a = predict_a(test_rows)
    result['modelA'] = eval_block(y_test, pred_a)
    result['modelA']['topFeatures'] = importances
    result['modelA']['counterfactual'] = {
        'taskConflictFlip': probe(test_rows, task_flip_predicate, flip_task, predict_a),
        'recentOutcomeFlip': probe(test_rows, outcome_flip_predicate, flip_outcome, predict_a),
        'worldLockFlip': probe(test_rows, lock_flip_predicate, flip_lock, predict_a),
    }
    result['modelA']['preferredAgreement'] = eval_block(y_preferred, list(pred_a))

    _, predict_b, b_info = fit_model_b(train_rows)
    pred_b = predict_b(test_rows)
    result['modelB'] = eval_block(y_test, pred_b)
    result['modelB'].update(b_info)
    result['modelB']['counterfactual'] = {
        'taskConflictFlip': probe(test_rows, task_flip_predicate, flip_task, predict_b),
        'recentOutcomeFlip': probe(test_rows, outcome_flip_predicate, flip_outcome, predict_b),
        'worldLockFlip': probe(test_rows, lock_flip_predicate, flip_lock, predict_b),
    }
    result['modelB']['preferredAgreement'] = eval_block(y_preferred, list(pred_b))

    program_preferred = eval_block(y_preferred, y_test)
    result['programVsPreferred'] = {
        'programAccuracy': program_preferred['accuracy'],
        'programMacroF1': program_preferred['macroF1'],
        'modelAAccuracy': result['modelA']['preferredAgreement']['accuracy'],
        'modelBAccuracy': result['modelB']['preferredAgreement']['accuracy'],
    }
    return result


def run_template(train_rows, test_rows):
    train_adjust = [r for r in train_rows if r['labels']['program']['decision'] == 'adjust']
    test_adjust = [r for r in test_rows if r['labels']['program']['decision'] == 'adjust']
    vectorizer = DictVectorizer(sparse=False)
    x_train = vectorizer.fit_transform([dict_a(r) for r in train_adjust])
    x_test = vectorizer.transform([dict_a(r) for r in test_adjust])
    y_train = [r['labels']['program']['templateId'] for r in train_adjust]
    y_test = [r['labels']['program']['templateId'] for r in test_adjust]
    model = DecisionTreeClassifier(max_depth=4, min_samples_leaf=5, random_state=SEED)
    model.fit(x_train, y_train)
    pred = model.predict(x_test)
    labels = sorted(set(y_test) | set(pred))
    matrix = confusion_matrix(y_test, pred, labels=labels)
    lock_non_door = [
        (r, p) for r, p in zip(test_adjust, pred)
        if r['labels']['program']['templateId'] == 'adjust.lock_check' and r['intent']['target']['kind'] != 'door'
    ]
    mismatch = sum(p != r['labels']['preferred']['templateId'] for r, p in lock_non_door)
    return {
        'trainRows': len(train_adjust),
        'testRows': len(test_adjust),
        'accuracy': round(float(accuracy_score(y_test, pred)), 4),
        'labels': labels,
        'confusion': matrix.tolist(),
        'lockCheckOnNonDoorRows': len(lock_non_door),
        'literalTemplateMismatchRows': mismatch,
        'literalTemplateMismatchRate': round(mismatch / len(lock_non_door), 4) if lock_non_door else None,
    }


def main():
    started = time.time()
    rows = load_rows()
    summary = json.loads(SUMMARY.read_text(encoding='utf8'))
    digest = hashlib.sha256(DATA.read_bytes()).hexdigest()
    assert digest == summary['sha256'], 'dataset changed after summary was written'

    report = {
        'dataset': {k: summary[k] for k in ('dataset', 'path', 'sha256', 'rows', 'humanLabels', 'grid')},
        'target': 'labels.program.decision (synthetic policy labels, not human labels)',
        'programClassSupport': {label: summary['programDecisionCounts'].get(label, 0) for label in DECISION_ORDER},
        'preferredClassSupport': {label: summary['preferredDecisionCounts'].get(label, 0) for label in DECISION_ORDER},
        'models': {
            'A': 'DecisionTreeClassifier(max_depth=10, min_samples_leaf=5) on policy-visible schema flags',
            'B': 'LogisticRegression on char_wb 1-3 TF-IDF of intent + context one-hots (no risk/lock/danger flags)',
        },
        'splits': {},
        'preferredReference': preferred_reference(rows),
    }

    train, test = group_split(rows, lambda r: r['permutation'])
    report['splits']['condition'] = run_split('condition', train, test)

    train, test = group_split(rows, lambda r: r['intent']['id'])
    report['splits']['text'] = run_split('text', train, test)

    train = [r for r in rows if r['actor']['personalityId'] != 'mixed']
    test = [r for r in rows if r['actor']['personalityId'] == 'mixed']
    report['splits']['personalityMixed'] = run_split('personalityMixed', train, test)
    report['splits']['personalityMixed']['modelASeedSweep'] = mixed_seed_sweep(rows)

    train, test = group_split(rows, lambda r: r['permutation'])
    report['templateModel'] = run_template(train, test)

    condition = report['splits']['condition']
    report['conclusion'] = {
        'distillationOnly': True,
        'modelAConditionAccuracy': condition['modelA']['accuracy'],
        'modelBConditionAccuracy': condition['modelB']['accuracy'],
        'programClassesWithoutSupport': [l for l in DECISION_ORDER if summary['programDecisionCounts'].get(l, 0) == 0],
        'modelATaskConflictSensitivity': condition['modelA']['counterfactual']['taskConflictFlip']['rate'],
        'modelBTaskConflictSensitivity': condition['modelB']['counterfactual']['taskConflictFlip']['rate'],
        'preferredReferenceNonAcceptRate': report['preferredReference']['preferredNonAcceptRate'],
        'literalTemplateMismatchRate': report['templateModel']['literalTemplateMismatchRate'],
        'weakestClassModelB': condition['modelB']['weakestClass'],
        'weakestRecallModelB': condition['modelB']['weakestRecall'],
        'mixedPersonalitySeedSweepMin': report['splits']['personalityMixed']['modelASeedSweep']['min'],
        'mixedPersonalitySeedsBelow90': report['splits']['personalityMixed']['modelASeedSweep']['below90'],
        'runtimeSeconds': round(time.time() - started, 2),
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report['conclusion'], ensure_ascii=False, indent=2))
    for name, split in report['splits'].items():
        print(name, 'A', split['modelA']['accuracy'], split['modelA']['macroF1'], 'B', split['modelB']['accuracy'], split['modelB']['macroF1'])


if __name__ == '__main__':
    main()
