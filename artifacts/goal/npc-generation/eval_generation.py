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


def resolve_names(row, proposal, character_ids):
    """Map targetName/objectName to ids via this row's input lists (exact match)."""
    lookup = {}
    for lst in ('visible', 'held', 'items'):
        for entry in row['input'].get(lst) or []:
            lookup.setdefault(entry.get('name'), entry['id'])
    resolved = {k: v for k, v in proposal.items() if not k.endswith('Name')}
    unresolved = []
    if proposal.get('targetName'):
        if proposal['targetName'] in lookup and lookup[proposal['targetName']] in character_ids:
            resolved['targetId'] = lookup[proposal['targetName']]
        else:
            unresolved.append(proposal['targetName'])
    if proposal.get('objectName'):
        if proposal['objectName'] in lookup:
            resolved['objectId'] = lookup[proposal['objectName']]
        else:
            unresolved.append(proposal['objectName'])
    return resolved, unresolved


def score(rows_by_id, preds, world, goals, names, use_names=False):
    character_ids = set(world['characters'])
    totals = {'rows': 0, 'parsed': 0, 'proposals': 0, 'legal': 0, 'firstLegal': 0,
              'purposeful': 0, 'repeated': 0, 'proposalsWithNames': 0, 'unresolvedProposals': 0}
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
        issues = []
        for p in proposals:
            if use_names:
                resolved, unresolved = resolve_names(row, p, character_ids)
                totals['proposalsWithNames'] += int(bool(p.get('targetName') or p.get('objectName')))
                totals['unresolvedProposals'] += int(bool(unresolved))
                issues.append([f'unresolved name {u}' for u in unresolved] +
                              proposal_issues(world, row, resolved, goals, names))
            else:
                issues.append(proposal_issues(world, row, p, goals, names))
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
        'unresolvedNameRate': round(n['unresolvedProposals'] / n['proposals'], 3) if n['proposals'] else None,
        'failures': failures[:10],
    }


def main():
    use_names = '--names' in sys.argv
    world = build_rows()[0]
    goals = world_goals(world)
    names = world_names(world)
    rows = [json.loads(line) for line in
            (HERE / 'runtime-proposals.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    rows_by_id = {row['id']: row for row in rows}
    report = {'protocol': 'generation-names-protocol.md' if use_names else 'generation-protocol.md',
              'representation': 'names' if use_names else 'ids', 'folds': {}}
    for split in ('eval', 'train'):
        scores = []
        for fold in FOLDS:
            path = LOCAL / f'preds-{split}-{fold}.json'
            if not path.exists():
                print('MISSING', path)
                continue
            preds = json.loads(path.read_text(encoding='utf-8'))['rows']
            fold_score = score(rows_by_id, preds, world, goals, names, use_names=use_names)
            fold_score['fold'] = fold
            scores.append(fold_score)
            print(split, fold, {k: fold_score[k] for k in ('parseRate', 'legalityRate',
                                                            'firstProposalLegalRate', 'repetitionRate',
                                                            'unresolvedNameRate')})
        if scores:
            report['folds'][split] = scores
    if report['folds'].get('eval'):
        evals = report['folds']['eval']
        report['means'] = {key: round(sum(s[key] for s in evals if s[key] is not None) / len(evals), 3)
                           for key in ('parseRate', 'legalityRate', 'firstProposalLegalRate',
                                       'repetitionRate', 'unresolvedNameRate')}
    filename = 'generation-names-report.json' if use_names else 'generation-report.json'
    (OUT_DIR / filename).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print('WROTE', OUT_DIR / filename)


if __name__ == '__main__':
    main()
