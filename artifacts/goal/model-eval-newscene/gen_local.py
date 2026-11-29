# -*- coding: utf-8 -*-
"""Call a local llama-server chat endpoint for each {id,prompt} row.

Raw /completion is off-distribution for the chat model: it echoes the prompt and
loops on multi-clause input. Earlier arms used the chat path, so match it.
"""
import argparse
import json
import time
import urllib.request
from pathlib import Path


def complete(url, prompt, temp, n_predict):
    body = json.dumps({'messages': [{'role': 'user', 'content': prompt}],
                       'temperature': temp, 'max_tokens': n_predict}).encode()
    req = urllib.request.Request(url + '/v1/chat/completions', data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode())
        return data['choices'][0]['message']['content'].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prompts', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--url', default='http://127.0.0.1:8080')
    ap.add_argument('--temp', type=float, default=0.2)
    ap.add_argument('--n-predict', type=int, default=200)
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(args.prompts, encoding='utf8') if l.strip()]
    out = []
    for r in rows:
        text = ''
        for attempt in range(3):
            try:
                text = complete(args.url, r['prompt'], args.temp, args.n_predict)
                break
            except Exception as error:  # noqa: BLE001
                print(f'{r["id"]}: attempt {attempt + 1} failed: {error}')
                time.sleep(2)
        out.append({'id': r['id'], 'text': text})
    Path(args.out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out),
                              encoding='utf8')
    print(len(out), sum(1 for x in out if x['text']))


if __name__ == '__main__':
    main()
