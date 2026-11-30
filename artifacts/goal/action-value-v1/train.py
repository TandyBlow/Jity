#!/usr/bin/env python3
"""Train v1 action-value probes on the exact-pairing dataset.

Two families (multinomial logistic regression, gradient boosting) under two
grouped splits: leave-one-turn-out within runs (turns grouped) and leave-one-run-out.
All metrics come from out-of-fold predictions; no random row split.
"""
import argparse
import json
from collections import Counter, defaultdict

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_recall_curve
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut

LABELS = ['achieved', 'partial', 'blocked', 'failed']
UTILITY = {'achieved': 1.0, 'partial': 0.5, 'blocked': 0.0, 'failed': 0.0}
RELEVANCE = {'achieved': 2, 'partial': 1, 'blocked': 0, 'failed': 0}
STAGE_WEIGHT = {'approach': 1.5, 'confirm': 1.5, 'hold': 1.2,
                'delegate': 1.0, 'coordinate': 0.6, 'support': 1.0}


def load(path):
    with open(path, encoding='utf-8') as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    return [row for row in rows if row['label']]


def signature(row):
    return (row['verb'], row['task'], row['planStage'], row['object'], row['target'],
            row['location'], tuple(sorted(name for name, value in row['flags'].items() if value)))


def feature_matrix(rows, identity=True):
    tasks = Counter(row['task'] for row in rows if row['task'])
    locations = Counter(row['location'] for row in rows if row['location'])
    targets = Counter(row['target'] for row in rows if row['target'])
    tasks = {name for name, count in tasks.items() if count >= 20} if identity else set()
    locations = {name for name, count in locations.items() if count >= 15} if identity else set()
    targets = {name for name, count in targets.items() if count >= 15} if identity else set()
    names, index = [], {}

    def column(name):
        if name not in index:
            index[name] = len(names)
            names.append(name)
        return index[name]

    for row in rows:
        column(f'verb={row["verb"]}')
        column(f'stage={row["planStage"] or "none"}')
        for name in ('object', 'target', 'location'):
            if row[name]:
                column(f'has_{name}')
        if row['task'] and identity:
            column(f'task={row["task"] if row["task"] in tasks else "other"}')
        if row['location'] and identity:
            column(f'loc={row["location"] if row["location"] in locations else "other"}')
        if row['target'] and identity:
            column(f'tgt={row["target"] if row["target"] in targets else "other"}')
        for flag, value in row['flags'].items():
            if value:
                column(f'flag={flag}')
    matrix = np.zeros((len(rows), len(names)), dtype=np.float64)
    for i, row in enumerate(rows):
        keys = [f'verb={row["verb"]}', f'stage={row["planStage"] or "none"}']
        keys += [f'has_{name}' for name in ('object', 'target', 'location') if row[name]]
        if row['task'] and identity:
            keys.append(f'task={row["task"] if row["task"] in tasks else "other"}')
        if row['location'] and identity:
            keys.append(f'loc={row["location"] if row["location"] in locations else "other"}')
        if row['target'] and identity:
            keys.append(f'tgt={row["target"] if row["target"] in targets else "other"}')
        keys += [f'flag={flag}' for flag, value in row['flags'].items() if value]
        for key in keys:
            matrix[i, index[key]] = 1.0
    return matrix, names


def align_proba(model, proba):
    out = np.zeros((len(proba), len(LABELS)))
    classes = list(model.classes_)
    for j, label in enumerate(LABELS):
        if label in classes:
            out[:, j] = proba[:, classes.index(label)]
    return out


def expected_value(proba):
    return proba @ np.array([UTILITY[label] for label in LABELS])


def pr_point(score, truth, labels, min_precision=0.7):
    target = np.array([1 if value in labels else 0 for value in truth])
    if target.sum() == 0:
        return {'recall': 0.0, 'precision': None, 'threshold': None, 'best_precision': None}
    precision, recall, thresholds = precision_recall_curve(target, score)
    valid = precision[:-1] >= min_precision
    if not valid.any():
        best = precision[np.argmax(recall[:-1])] if len(recall) > 1 else 0.0
        return {'recall': 0.0, 'precision': None, 'threshold': None,
                'best_precision': round(float(best), 4)}
    keep = np.where(valid)[0]
    pick = keep[np.argmax(recall[keep])]
    return {'recall': round(float(recall[pick]), 4), 'precision': round(float(precision[pick]), 4),
            'threshold': round(float(thresholds[pick]), 4),
            'flagged': int((score >= thresholds[pick]).sum()), 'best_precision': None}


def grouped_pairs(rows, score):
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[(row['file'], row['turn'])].append(i)
    wins = ties = total = 0
    ndcg, ndcg_groups = 0.0, 0
    for members in groups.values():
        for a in range(len(members)):
            for b in range(a + 1, len(members)):
                left, right = members[a], members[b]
                ua, ub = UTILITY[rows[left]['label']], UTILITY[rows[right]['label']]
                if ua == ub:
                    continue
                total += 1
                delta = score[left] - score[right]
                if (delta > 0) == (ua > ub) and delta != 0:
                    wins += 1
                elif delta == 0:
                    ties += 1
        relevance = sorted((RELEVANCE[rows[i]['label']] for i in members), reverse=True)
        if len(members) >= 2 and sum(relevance):
            order = sorted(members, key=lambda i: -score[i])[:5]
            dcg = sum(RELEVANCE[rows[i]['label']] / np.log2(rank + 2) for rank, i in enumerate(order))
            ideal = sum(value / np.log2(rank + 2) for rank, value in enumerate(relevance[:5]))
            ndcg += dcg / ideal
            ndcg_groups += 1
    return {'pairwise': round((wins + 0.5 * ties) / total, 4) if total else None,
            'pairs': total, 'ndcg5': round(ndcg / ndcg_groups, 4) if ndcg_groups else None}


def actor_pairs(rows, score):
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[(row['file'], row['turn'], row['actor'])].append(i)
    wins = total = 0
    for members in groups.values():
        for a in range(len(members)):
            for b in range(a + 1, len(members)):
                left, right = members[a], members[b]
                ua, ub = UTILITY[rows[left]['label']], UTILITY[rows[right]['label']]
                if ua == ub:
                    continue
                total += 1
                delta = score[left] - score[right]
                wins += 1 if (delta > 0) == (ua > ub) and delta != 0 else 0
                wins += 0.5 if delta == 0 else 0
    return {'pairwise': round(wins / total, 4) if total else None, 'pairs': total}


def heuristic_score(row):
    flags = row['flags']
    score = 0.0
    if flags['task']:
        score += 2
    if flags['goal_names_entity']:
        score += 1
    if flags['urgent_goal']:
        score += 2
    if row['planStage']:
        score += STAGE_WEIGHT.get(row['planStage'], 0)
    if flags['benefit']:
        score += 1.0  # magnitude is not logged; midpoint of 0.5-2
    if flags['delegated']:
        score += 3 if flags['delegated_own_urgent'] else 6
    if flags['stage_done']:
        score -= 1.5
    if flags['personality']:
        score += 1
    if flags['scene_danger']:
        score += 1
    if flags['critical_task']:
        score += 1.5
    if flags['follow_up_after_move']:
        score += 1.5
    if flags['wander_after_move']:
        score -= 1.5
    if flags['recent_signature']:
        score -= 3 if flags['recent_failed'] else 2
    if flags['new_verb']:
        score += 1
    return score


def per_class(truth, pred):
    out = {}
    for label in LABELS:
        tp = sum(1 for t, p in zip(truth, pred) if t == label and p == label)
        fp = sum(1 for t, p in zip(truth, pred) if t != label and p == label)
        fn = sum(1 for t, p in zip(truth, pred) if t == label and p != label)
        out[label] = {
            'precision': round(tp / (tp + fp), 4) if tp + fp else None,
            'recall': round(tp / (tp + fn), 4) if tp + fn else None,
            'support': tp + fn,
        }
    return out


def evaluate(rows, truth, proba, pred):
    score = expected_value(proba)
    failed = proba[:, LABELS.index('failed')]
    blocked = proba[:, LABELS.index('blocked')]
    bad = failed + blocked
    result = {
        'accuracy': round(float(accuracy_score(truth, pred)), 4),
        'macro_f1': round(float(f1_score(truth, pred, labels=LABELS, average='macro')), 4),
        'per_class': per_class(truth, pred),
        'failed_at_p70': pr_point(failed, truth, ('failed',)),
        'blocked_at_p70': pr_point(blocked, truth, ('blocked',)),
        'bad_at_p70': pr_point(bad, truth, ('failed', 'blocked')),
        'ranking': grouped_pairs(rows, score),
        'actor_ranking': actor_pairs(rows, score),
    }
    return result


def fold_models(rows, matrix, truth, splits, factories):
    out = {}
    for name, factory in factories.items():
        oof = np.zeros((len(rows), len(LABELS)))
        seen = np.zeros(len(rows), dtype=bool)
        fold_accuracy = []
        for train_idx, test_idx in splits:
            model = factory()
            model.fit(matrix[train_idx], [truth[i] for i in train_idx])
            proba = align_proba(model, model.predict_proba(matrix[test_idx]))
            oof[test_idx] = proba
            train_sigs = {signature(rows[i]) for i in train_idx}
            for i in test_idx:
                seen[i] = signature(rows[i]) in train_sigs
            fold_accuracy.append(float(accuracy_score(
                [truth[i] for i in test_idx], [LABELS[i] for i in proba.argmax(axis=1)])))
        pred = [LABELS[i] for i in oof.argmax(axis=1)]
        assert np.isfinite(oof).all(), 'out-of-fold probabilities must be complete'
        result = evaluate(rows, truth, oof, pred)
        result['fold_accuracy_mean'] = round(float(np.mean(fold_accuracy)), 4)
        result['fold_accuracy_std'] = round(float(np.std(fold_accuracy)), 4)
        correct = np.array([p == t for p, t in zip(pred, truth)])
        result['signature_breakdown'] = {
            'seen_rows': int(seen.sum()),
            'seen_accuracy': round(float(correct[seen].mean()), 4) if seen.any() else None,
            'unseen_rows': int((~seen).sum()),
            'unseen_accuracy': round(float(correct[~seen].mean()), 4) if (~seen).any() else None,
        }
        result['oof'] = oof
        out[name] = result
    return out


def verb_baselines(rows, truth, splits):
    prior = np.zeros((len(rows), len(LABELS)))
    veto = np.zeros(len(rows))
    for train_idx, test_idx in splits:
        counts = defaultdict(Counter)
        for i in train_idx:
            counts[rows[i]['verb']][truth[i]] += 1
        rates = {verb: counter for verb, counter in counts.items()}
        for i in test_idx:
            counter = rates.get(rows[i]['verb'], Counter())
            total = sum(counter.values()) + len(LABELS)
            prior[i] = [(counter[label] + 1) / total for label in LABELS]
        flagged = {verb for verb, counter in counts.items()
                   if sum(counter.values()) >= 10 and counter['failed'] / sum(counter.values()) >= 0.5}
        for i in test_idx:
            veto[i] = 1.0 if rows[i]['verb'] in flagged else 0.0
    pred = [LABELS[i] for i in prior.argmax(axis=1)]
    result = evaluate(rows, truth, prior, pred)
    target = np.array([1 if label == 'failed' else 0 for label in truth])
    tp = int(((veto == 1) & (target == 1)).sum())
    fp = int(((veto == 1) & (target == 0)).sum())
    result['veto_rule'] = {
        'precision': round(tp / (tp + fp), 4) if tp + fp else None,
        'recall': round(tp / target.sum(), 4) if target.sum() else None,
        'flagged_rows': int(veto.sum()),
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', default='artifacts/goal/action-value-v1/action-value-v1.jsonl')
    parser.add_argument('--out', default='artifacts/goal/action-value-v1/metrics.json')
    args = parser.parse_args()
    rows = load(args.dataset)
    matrix, names = feature_matrix(rows, identity=True)
    matrix_no, names_no = feature_matrix(rows, identity=False)
    truth = [row['label'] for row in rows]
    factories = {
        'logreg': lambda: LogisticRegression(max_iter=5000, C=1.0),
        'hgb': lambda: HistGradientBoostingClassifier(
            max_iter=300, learning_rate=0.06, max_leaf_nodes=15,
            min_samples_leaf=20, l2_regularization=1.0, random_state=0),
    }
    counts = Counter(truth)
    majority = max(counts.values()) / len(truth)
    turn_groups = [f'{row["file"]}|{row["turn"]}' for row in rows]
    file_groups = [row['file'] for row in rows]
    sig_groups = ['|'.join(str(part) for part in signature(row)) for row in rows]
    schemes = {
        'turn_grouped_6fold': list(GroupKFold(n_splits=6, shuffle=True, random_state=0)
                                   .split(matrix, groups=turn_groups)),
        'run_leave_one_out': list(LeaveOneGroupOut().split(matrix, groups=file_groups)),
        'signature_grouped_5fold': list(GroupKFold(n_splits=5, shuffle=True, random_state=1)
                                        .split(matrix, groups=sig_groups)),
    }
    results = {
        'dataset': {'rows': len(rows), 'features_identity': len(names),
                    'features_no_identity': len(names_no), 'labels': dict(counts),
                    'majority_baseline': round(majority, 4)},
        'schemes': {},
        'heuristic_baseline': {
            'ranking': grouped_pairs(rows, np.array([heuristic_score(row) for row in rows])),
            'actor_ranking': actor_pairs(rows, np.array([heuristic_score(row) for row in rows])),
        },
    }
    for scheme, splits in schemes.items():
        block = {'models': {}, 'verb_prior': verb_baselines(rows, truth, splits)}
        models = fold_models(rows, matrix, truth, splits, factories)
        for name, result in models.items():
            result.pop('oof')
            block['models'][name] = result
        models_no = fold_models(rows, matrix_no, truth, splits, factories)
        for name, result in models_no.items():
            result.pop('oof')
            block['models'][f'{name}_no_identity'] = result
        results['schemes'][scheme] = block
    # Interpretability: full-data logistic coefficients per class.
    model = LogisticRegression(max_iter=5000, C=1.0).fit(matrix, truth)
    results['logreg_coefficients'] = {
        label: sorted(((name, round(float(value), 3)) for name, value in zip(names, row)),
                      key=lambda pair: -abs(pair[1]))[:10]
        for label, row in zip(model.classes_, model.coef_)}
    with open(args.out, 'w', encoding='utf-8') as handle:
        json.dump(results, handle, ensure_ascii=False, indent=1)
    for scheme, block in results['schemes'].items():
        print(f'== {scheme}')
        for name, result in block['models'].items():
            print(f'  {name}: acc {result["accuracy"]} macroF1 {result["macro_f1"]} '
                  f'fold {result["fold_accuracy_mean"]}+-{result["fold_accuracy_std"]} '
                  f'failed_recall@P70 {result["failed_at_p70"]["recall"]} '
                  f'(P {result["failed_at_p70"]["precision"]}) '
                  f'bad_recall@P70 {result["bad_at_p70"]["recall"]} '
                  f'rank {result["ranking"]["pairwise"]} ndcg5 {result["ranking"]["ndcg5"]}')
        print(f'  verb_prior: acc {block["verb_prior"]["accuracy"]} '
              f'failed_recall@P70 {block["verb_prior"]["failed_at_p70"]["recall"]} '
              f'rank {block["verb_prior"]["ranking"]["pairwise"]} '
              f'ndcg5 {block["verb_prior"]["ranking"]["ndcg5"]} '
              f'veto_rule {block["verb_prior"]["veto_rule"]}')
    print('heuristic ranking', results['heuristic_baseline']['ranking'])


if __name__ == '__main__':
    main()
