"""T38 adaptation: train the four open-semantics flags on 60 template rows and
test the transfer on two external sets built in the semantic lane.

Fields: has_negation, has_condition, has_reference, has_compound (>=2 acts).
T38 is template data; the external sets are the honest transfer check.
"""
import json
import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

AGENT = Path('D:/others/Jity/artifacts/goal/open-semantics/rows.jsonl')
HERE = Path(__file__).resolve().parent
V2 = Path('D:/others/Jity-semantic/artifacts/goal/parse-v1/parse-annotations.v2-conditional.jsonl')
V1 = Path('D:/others/Jity-semantic/artifacts/goal/parse-v1/parse-annotations.v1.jsonl')

FIELDS = ['negation', 'condition', 'reference', 'compound']


def flags(parse):
    acts = parse.get('acts') or []
    return {
        'negation': 1 if parse.get('negation') else 0,
        'condition': 1 if parse.get('condition') else 0,
        'reference': 1 if parse.get('reference') else 0,
        'compound': 1 if len(acts) >= 2 else 0,
    }


def load_t38():
    rows = [json.loads(line) for line in AGENT.read_text(encoding='utf-8').splitlines() if line.strip()]
    return [row['surface'] for row in rows], [flags(row['parse']) for row in rows]


def load_v2():
    rows = [json.loads(line) for line in V2.read_text(encoding='utf-8').splitlines() if line.strip()]
    texts, labels = [], []
    for row in rows:
        texts.append(row['text'])
        labels.append({
            'negation': 1 if row.get('negation') else 0,
            'condition': 1 if row.get('condition') else 0,
            'reference': 0,  # no reference field; not scored
            'compound': 1 if len(row.get('sequence') or []) >= 2 else 0,
        })
    return texts, labels


def load_v1():
    rows = [json.loads(line) for line in V1.read_text(encoding='utf-8').splitlines() if line.strip()]
    texts, labels = [], []
    for row in rows:
        texts.append(row['text'])
        neg = row.get('negation')
        labels.append({
            'negation': 1 if isinstance(neg, str) and neg.strip() else 0,
            'condition': 1 if (row.get('condition') or '').strip() else 0,
            'reference': 0,
            'compound': 1 if len(row.get('sequence') or []) >= 2 else 0,
        })
    return texts, labels


PROGRAM = {
    'negation': re.compile(r'不|没|未|无|别|勿|只把|而不是'),
    'condition': re.compile(r'如果|若|要是|的话|万一|假如|一旦|在.+之前|等.+再'),
    'reference': re.compile(r'它|他|她|这个|那个|这些|那些|其'),
    'compound': re.compile(r'先.+再|然后|接着|随后|之后|再去|再把|再拿'),
}


def program_flags(text):
    return {field: 1 if PROGRAM[field].search(text) else 0 for field in FIELDS}


def fit_predict(train_texts, train_labels, test_texts):
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=1)
    matrix = vec.fit_transform(train_texts)
    out = {}
    for field in FIELDS:
        y = np.array([row[field] for row in train_labels])
        if y.min() == y.max():
            out[field] = np.full(len(test_texts), int(y[0]))
            continue
        model = LogisticRegression(max_iter=1000, class_weight='balanced')
        model.fit(matrix, y)
        out[field] = model.predict(vec.transform(test_texts))
    return out


def report(name, texts, labels, pred):
    result = {}
    for field in FIELDS:
        gold = np.array([row[field] for row in labels])
        if field == 'reference' and not gold.any() and not pred[field].any():
            result[field] = {'skipped': True}
            continue
        result[field] = {
            'accuracy': round(float((pred[field] == gold).mean()), 3),
            'positives': int(gold.sum()),
            'predicted': int(pred[field].sum()),
        }
    return result


def main():
    t38_texts, t38_labels = load_t38()
    v2_texts, v2_labels = load_v2()
    v1_texts, v1_labels = load_v1()
    pred_v2 = fit_predict(t38_texts, t38_labels, v2_texts)
    pred_v1 = fit_predict(t38_texts, t38_labels, v1_texts)
    prog_v2 = {field: np.array([program_flags(text)[field] for text in v2_texts]) for field in FIELDS}
    prog_v1 = {field: np.array([program_flags(text)[field] for text in v1_texts]) for field in FIELDS}
    out = {
        'train_rows': len(t38_texts),
        'v2': {'model': report('v2', v2_texts, v2_labels, pred_v2), 'program': report('v2', v2_texts, v2_labels, prog_v2)},
        'v1': {'model': report('v1', v1_texts, v1_labels, pred_v1), 'program': report('v1', v1_texts, v1_labels, prog_v1)},
    }
    (HERE / 'report.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
