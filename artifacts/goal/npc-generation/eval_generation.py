# -*- coding: utf-8 -*-
"""Score NPC generation pilot predictions and apply the pre-registered bars.

Usage: python eval_generation.py  (expects .local/npc-gen/preds-{eval,train}-<fold>.json)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_seed import build_rows, proposal_issues, world_goals, world_names  # noqa: E402
from eval_proposals import repeated  # noqa: E402

FOLDS = ('nb2', 'nb3', 'uk')
LOCAL = HERE.parents[2] / '.local' / 'npc-gen'
if '--dir' in sys.argv:
    LOCAL = Path(sys.argv[sys.argv.index('--dir') + 1])
OUT_DIR = HERE if '--out-dir' not in sys.argv else Path(sys.argv[sys.argv.index('--out-dir') + 1])


def parse_proposals(text):
    raw = (text or '').strip()
    raw = re.sub(r'^```(?:json)?|```$', '', raw, flags=re.M).strip()
    start, end = raw.find('['), raw.rfind(']')
    if start < 0 or end <= start:
        return None
    try:
        value = json.loads(raw[start:end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(value, list) or not all(isinstance(p, dict) and isinstance(p.get('text'), str) for p in value):
        return None
    return value


def score(rows_by_id, preds, world, goals, names):
    totals = {'rows': 0, 'parsed': 0, 'proposals': 0, 'legal': 0, 'firstLegal': 0,
              'purposeful': 0, 'repeated': 0}
    failures = []
    for item in preds:
        row = rows_by_id.get(item['id'])
        if row is None:
            continue
        totals['rows'] += 1
        proposals = parse_proposals(item['pred'])
        if proposals is None or not (2 <= len(proposals) <= 3):
            failures.append({'id': item['id'], 'kind': 'parse', 'raw': item['pred'][:80]})
            continue
        totals['parsed'] += 1
        totals['proposals'] += len(proposals)
        issues = [proposal_issues(world, row, p, goals, names) for p in proposals]
        legal = [p for p, bad in zip(proposals, issues) if not bad]
        totals['legal'] += len(legal)
        totals['firstLegal'] += int(not issues[0])
        totals['purposeful'] += sum(1 for p in legal if p.get('targetId') or p.get('objectId') or p.get('locationId'))
        totals['repeated'] += sum(1 for p in proposals if repeated(row, p))
        for p, bad in zip(proposals, issues):
            if bad:
                failures.append({'id': item['id'], 'kind': 'illegal', 'issues': bad, 'text': p['text'][:60]})
    n = totals
    return {
        'rows': n['rows'],
        'parseRate': round(n['parsed'] / n['rows'], 3) if n['rows'] else None,
        'proposals': n['proposals'],
        'legalityRate': round(n['legal'] / n['proposals'], 3) if n['proposals'] else None,
        'firstProposalLegalRate': round(n['firstLegal'] / n['parsed'], 3) if n['parsed'] else None,
        'purposefulRate': round(n['purposeful'] / n['legal'], 3) if n['legal'] else None,
        'repetitionRate': round(n['repeated'] / n['proposals'], 3) if n['proposals'] else None,
        'failures': failures[:10],
    }


def main():
    world = build_rows()[0]
    goals = world_goals(world)
    names = world_names(world)
    rows = [json.loads(line) for line in
            (HERE / 'runtime-proposals.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    rows_by_id = {row['id']: row for row in rows}
    report = {'protocol': 'generation-protocol.md', 'folds': {}}
    for split in ('eval', 'train'):
        scores = []
        for fold in FOLDS:
            path = LOCAL / f'preds-{split}-{fold}.json'
            if not path.exists():
                print('MISSING', path)
                continue
            preds = json.loads(path.read_text(encoding='utf-8'))['rows']
            fold_score = score(rows_by_id, preds, world, goals, names)
            fold_score['fold'] = fold
            scores.append(fold_score)
            print(split, fold, {k: fold_score[k] for k in ('parseRate', 'legalityRate',
                                                            'firstProposalLegalRate', 'repetitionRate')})
        if scores:
            report['folds'][split] = scores
    if report['folds'].get('eval'):
        evals = report['folds']['eval']
        report['means'] = {key: round(sum(s[key] for s in evals if s[key] is not None) / len(evals), 3)
                           for key in ('parseRate', 'legalityRate', 'firstProposalLegalRate', 'repetitionRate')}
    (OUT_DIR / 'generation-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print('WROTE', OUT_DIR / 'generation-report.json')


if __name__ == '__main__':
    main()
