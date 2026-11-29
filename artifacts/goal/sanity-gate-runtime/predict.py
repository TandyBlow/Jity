# -*- coding: utf-8 -*-
"""Score one runtime context with the packaged sanity gate."""
import argparse
import json
from pathlib import Path

import joblib

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--text', required=True)
    args = ap.parse_args()
    model = joblib.load(HERE / 'gate.joblib')
    x = model['vectorizer'].transform([args.text])
    p = float(model['clf'].predict_proba(x)[0, 1])
    print(json.dumps({'pUpdate': round(p, 3), 'label': 'yes' if p >= 0.5 else 'no'},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
