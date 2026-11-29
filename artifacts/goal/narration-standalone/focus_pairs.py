# -*- coding: utf-8 -*-
"""Export focus-conditioned training pairs: action + new facts -> prose."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    data = json.load(open(HERE / 'focus-annotation.json', encoding='utf8'))
    rows = []
    for session in data['sessions']:
        for turn in session['turns']:
            parts = []
            if turn['action']:
                parts.append(turn['action'].rstrip('。'))
            parts.append('；'.join(turn['new']).rstrip('。'))
            rows.append({'point': turn['id'], 'session': session['session'],
                         'action': turn['action'], 'action_len': len(turn['action']),
                         'src': '。'.join(parts) + '。', 'tgt': turn['prose']})
    out = HERE / 'focus-pairs.jsonl'
    out.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n', encoding='utf8')
    print(out, len(rows), 'mean src', sum(len(row['src']) for row in rows) // len(rows),
          'mean tgt', sum(len(row['tgt']) for row in rows) // len(rows))


if __name__ == '__main__':
    main()
