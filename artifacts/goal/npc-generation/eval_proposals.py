# -*- coding: utf-8 -*-
"""Score NPC proposal files against the seed rows (no model call).

predictions.jsonl: {"id": <row id>, "proposals": [{text, verb?, category?,
targetId?, objectId?, locationId?, taskId?, planStage?}, ...]} in model order.
The engine keeps the first proposal that passes the runtime checks; this
script reports legality, engine acceptance, task linkage and repetition.
Without --preds it scores the seed's own proposals (self-check, not a model).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_seed import (build_rows, longest_common, proposal_issues,  # noqa: E402
                        skeleton, world_goals, world_names)


def repeated(row, proposal):
    for event in row['input']['recentEvents'] + row['input']['history']:
        if longest_common(skeleton(proposal['text']), skeleton(event)) >= 8:
            return True
    return False


def main():
    world, built = build_rows()
    rows = built
    if (HERE / 'rows.jsonl').exists():
        rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    preds_path = None
    if '--preds' in sys.argv:
        preds_path = Path(sys.argv[sys.argv.index('--preds') + 1])
    predictions = {row['id']: row['proposals'] for row in rows} if preds_path is None else {
        item['id']: item['proposals'] for item in
        (json.loads(line) for line in preds_path.read_text(encoding='utf-8').splitlines() if line.strip())}
    goals = world_goals(world)
    names = world_names(world)
    totals = {'rows': 0, 'proposals': 0, 'legal': 0, 'engineAccepted': 0, 'firstLegal': 0,
              'taskLinked': 0, 'purposeful': 0, 'repeated': 0}
    per_row = []
    for row in rows:
        proposals = predictions.get(row['id'])
        if not proposals:
            per_row.append({'id': row['id'], 'missing': True})
            continue
        pending = {task['id'] for task in row['input']['tasks'] if task['status'] == 'pending'}
        issues = [proposal_issues(world, row, proposal, goals, names) for proposal in proposals]
        legal = [proposal for proposal, row_issues in zip(proposals, issues) if not row_issues]
        totals['rows'] += 1
        totals['proposals'] += len(proposals)
        totals['legal'] += len(legal)
        totals['engineAccepted'] += int(bool(legal))
        totals['firstLegal'] += int(not issues[0])
        totals['taskLinked'] += sum(1 for proposal in legal if proposal.get('taskId') in pending)
        totals['purposeful'] += sum(1 for proposal in legal
                                    if proposal.get('targetId') or proposal.get('objectId') or proposal.get('locationId'))
        totals['repeated'] += sum(1 for proposal in proposals if repeated(row, proposal))
        per_row.append({'id': row['id'], 'proposals': len(proposals), 'legal': len(legal),
                        'firstLegal': not issues[0], 'issues': [issue for row_issues in issues for issue in row_issues]})
    report = {
        'source': str(preds_path) if preds_path else 'seed (self-check, not a model)',
        'rows': totals['rows'],
        'proposals': totals['proposals'],
        'legalityRate': round(totals['legal'] / totals['proposals'], 3) if totals['proposals'] else None,
        'engineAcceptRate': round(totals['engineAccepted'] / totals['rows'], 3) if totals['rows'] else None,
        'firstProposalLegalRate': round(totals['firstLegal'] / totals['rows'], 3) if totals['rows'] else None,
        'taskLinkRate': round(totals['taskLinked'] / totals['legal'], 3) if totals['legal'] else None,
        'purposefulRate': round(totals['purposeful'] / totals['legal'], 3) if totals['legal'] else None,
        'repetitionRate': round(totals['repeated'] / totals['proposals'], 3) if totals['proposals'] else None,
        'perRow': per_row,
    }
    (HERE / 'eval-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({key: value for key, value in report.items() if key != 'perRow'}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
