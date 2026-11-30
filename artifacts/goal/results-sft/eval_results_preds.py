# -*- coding: utf-8 -*-
"""Judge results-SFT pilot predictions against the pilot file's expected targets.

Inputs: eval rows of pilot.jsonl and the predictions JSON written by
hpc_narr_lora (eval and train splits). Reports JSON parse rate, blocked
consistency (lu judgment label + fact outcome + negation for blocked), and the
positive-row check. Pre-registered criteria live in pilot-protocol.md.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEG = ('没有', '未', '不在', '没法', '没能')


def parse_pred(text):
    match = re.search(r'\{.*\}', text or '', re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def lu_parts(answer):
    judgments = answer.get('judgments') or []
    facts = answer.get('facts') or []
    lu_judgment = next((j for j in judgments if j.get('memberId') == 'lu'), None)
    lu_fact = next((f for f in facts if f.get('actorId') == 'lu'), None)
    return lu_judgment, lu_fact


def judge_row(expected, answer):
    exp_judgment, exp_fact = lu_parts(expected)
    got_judgment, got_fact = lu_parts(answer) if answer else (None, None)
    detail = {'expectedLabel': exp_judgment.get('label') if exp_judgment else None,
              'expectedOutcome': exp_fact.get('outcome') if exp_fact else None,
              'gotLabel': got_judgment.get('label') if got_judgment else None,
              'gotOutcome': got_fact.get('outcome') if got_fact else None,
              'gotText': got_fact.get('text') if got_fact else None}
    ok = (answer is not None and got_judgment is not None and got_fact is not None
          and got_judgment.get('label') == detail['expectedLabel']
          and got_fact.get('outcome') == detail['expectedOutcome'])
    if ok and detail['expectedOutcome'] == 'blocked':
        ok = any(word in (detail['gotText'] or '') for word in NEG)
    detail['ok'] = ok
    return detail


def load_preds(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding='utf-8'))
    return {row['id']: row['pred'] for row in data.get('rows', [])}


def main():
    pilot = [json.loads(line) for line in (HERE / 'pilot.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    eval_rows = [row for row in pilot if row['split'] == 'eval']
    train_rows = [row for row in pilot if row['split'] == 'train']
    preds_eval = load_preds(HERE / 'preds-pilot.json')
    preds_train = load_preds(HERE / 'preds-train.json')
    report = {'eval': [], 'train': [], 'parseRate': {}}
    for name, rows, preds in (('eval', eval_rows, preds_eval), ('train', train_rows, preds_train)):
        parsed = 0
        for row in rows:
            answer = parse_pred(preds.get(row['id'], ''))
            parsed += int(answer is not None)
            expected = json.loads(row['target'])
            report[name].append({'id': row['id'], **judge_row(expected, answer),
                                 'json': answer is not None})
        report['parseRate'][name] = round(parsed / len(rows), 3) if rows else None
    (HERE / 'preds-judged.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'parseRate': report['parseRate'],
                      'evalOk': sum(1 for row in report['eval'] if row['ok']),
                      'evalRows': len(report['eval']),
                      'trainOk': sum(1 for row in report['train'] if row['ok']),
                      'trainRows': len(report['train'])}, ensure_ascii=False))


if __name__ == '__main__':
    main()
