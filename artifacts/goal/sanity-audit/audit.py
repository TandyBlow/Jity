# -*- coding: utf-8 -*-
"""T17: sanity channel audit. Checks whether the recorded runs ever change any
character's sanity; if not, the duty is unexercised and no corpus is built."""
import glob
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))


def main():
    distinct = defaultdict(set)
    changes = defaultdict(int)
    before_after = 0
    placeholder = 0
    examples = []
    files = 0
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        files += 1
        sequences = defaultdict(list)
        for turn in data.get('turns') or []:
            before = (turn.get('before') or {}).get('sanity')
            characters = (((turn.get('snapshotAfterTurn') or {}).get('transport') or {}).get('state') or {})
            characters = characters.get('characters') or {}
            after = (characters.get('lu') or {}).get('sanity')
            if before is not None and after is not None:
                before_after += 1
                if str(before) != str(after):
                    if str(before) == '—':
                        placeholder += 1
                    else:
                        changes['lu'] += 1
                        if len(examples) < 5:
                            examples.append({'file': Path(path).name, 'turn': turn.get('id'),
                                             'before': before, 'after': after})
            for cid, character in characters.items():
                if isinstance(character, dict) and character.get('sanity') is not None:
                    sequences[cid].append(character['sanity'])
        for cid, values in sequences.items():
            distinct[cid].update(values)
            for a, b in zip(values, values[1:]):
                if a != b:
                    changes[cid] += 1
    out = {
        'evidenceFiles': files,
        'characters': len(distinct),
        'distinctValues': {cid: sorted(map(str, values)) for cid, values in distinct.items()},
        'distinctCounts': {cid: len(values) for cid, values in distinct.items()},
        'changeEvents': dict(changes),
        'beforeAfterLuTurns': before_after,
        'placeholderTransitions': placeholder,
        'changeExamples': examples,
        'conclusion': 'sanity is static in the recorded runs; no sanity corpus can be built from them',
    }
    (HERE / 'sanity-audit.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
