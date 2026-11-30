"""S61: first generative action-structure model (char seq2seq with attention).

Input: player text. Output: the compact JSON target built by build_data.py.
Trained on 135 assistant-labeled rows; evaluated on the 12 real T63 rows and
23 authored open-action rows. The program parse is a baseline, never a target.
"""
import json
import math
import random
from collections import Counter
from pathlib import Path

import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MAXIN = 64
MAXOUT = 800
EMB = 96
HID = 160
EPOCHS = 40
BATCH = 16
SEED = 20261130
PAD, BOS, EOS, UNK = 0, 1, 2, 3


def load(name):
    return [json.loads(line) for line in (HERE / name).read_text(encoding='utf-8').splitlines() if line.strip()]


class Encoder(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.emb = nn.Embedding(vocab, EMB, padding_idx=PAD)
        self.gru = nn.GRU(EMB, HID, batch_first=True, bidirectional=True)

    def forward(self, ids):
        return self.gru(self.emb(ids))[0]


class Decoder(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.emb = nn.Embedding(vocab, EMB, padding_idx=PAD)
        self.bridge = nn.Linear(2 * HID, HID)
        self.gru = nn.GRU(EMB + 2 * HID, HID, batch_first=True)
        self.attn = nn.Linear(3 * HID, HID)
        self.v = nn.Linear(HID, 1, bias=False)
        self.out = nn.Linear(3 * HID, vocab)

    def initial(self, enc):
        return torch.tanh(self.bridge(enc.mean(1))).unsqueeze(0)

    def step(self, token, hidden, enc):
        emb = self.emb(token)
        expanded = hidden.transpose(0, 1).expand(-1, enc.size(1), -1)
        weights = torch.softmax(self.v(torch.tanh(self.attn(torch.cat([enc, expanded], dim=2)))).squeeze(-1), dim=1)
        context = torch.bmm(weights.unsqueeze(1), enc)
        output, hidden = self.gru(torch.cat([emb, context], dim=2), hidden)
        logits = self.out(torch.cat([output, context], dim=2))
        return logits, hidden


def encode(text, vocab):
    ids = [vocab.get(ch, UNK) for ch in text[:MAXIN]]
    return ids + [PAD] * (MAXIN - len(ids))


def pad_batch(rows, key, vocab):
    matrix = [encode(row[key], vocab) for row in rows]
    return torch.tensor(matrix, dtype=torch.long)


def target_ids(text, vocab):
    ids = [BOS] + [vocab.get(ch, UNK) for ch in text[:MAXOUT - 2]] + [EOS]
    return ids


def decode(model, encoder, text, vocab, inverse):
    enc = encoder(torch.tensor([encode(text, vocab)]))
    hidden = model.initial(enc)
    token = torch.tensor([[BOS]])
    output = []
    for _ in range(MAXOUT):
        logits, hidden = model.step(token, hidden, enc)
        nxt = int(logits[0, 0].argmax())
        if nxt == EOS:
            break
        output.append(nxt)
        token = torch.tensor([[nxt]])
    return ''.join(inverse.get(i, '') for i in output)


def char_f1(pred, gold):
    p, g = Counter(pred), Counter(gold)
    overlap = sum((p & g).values())
    if not overlap:
        return 0.0
    precision, recall = overlap / max(1, sum(p.values())), overlap / max(1, sum(g.values()))
    return 2 * precision * recall / (precision + recall)


def evaluate(model, encoder, rows, vocab, inverse, program=None):
    model.eval()
    valid = count_ok = field_ok = field_total = 0
    char_scores = []
    for row in rows:
        text = decode(model, encoder, row['input'], vocab, inverse)
        char_scores.append(char_f1(text, row['target']))
        try:
            parsed = json.loads(text)
        except Exception:
            continue
        valid += 1
        gold = json.loads(row['target'])
        if bool(parsed.get('compound')) == bool(gold.get('compound')):
            count_ok += 1
        pred_actions, gold_actions = parsed.get('actions') or [], gold.get('actions') or []
        for left, right in zip(pred_actions, gold_actions):
            for key in right:
                field_total += 1
                field_ok += int(left.get(key) == right.get(key))
    report = {
        'rows': len(rows), 'validJson': round(valid / len(rows), 3),
        'compoundMatch': round(count_ok / len(rows), 3),
        'fieldExact': round(field_ok / field_total, 3) if field_total else 0.0,
        'charF1': round(sum(char_scores) / len(char_scores), 3),
    }
    if program:
        report['programBaseline'] = program
    return report


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    train, test_real, test_authored = load('train.jsonl'), load('test-real.jsonl'), load('test-authored.jsonl')
    chars = Counter()
    for row in train:
        chars.update(row['input'])
        chars.update(row['target'])
    specials = ['<pad>', '<bos>', '<eos>', '<unk>']
    inverse = {i: ch for i, ch in enumerate(specials)}
    vocab = {ch: i for i, ch in enumerate(specials)}
    for ch, _ in chars.most_common():
        if ch not in vocab:
            inverse[len(vocab)] = ch
            vocab[ch] = len(vocab)
    encoder, decoder = Encoder(len(vocab)), Decoder(len(vocab))
    params = list(encoder.parameters()) + list(decoder.parameters())
    opt = torch.optim.Adam(params, lr=2e-3)
    lossfn = nn.CrossEntropyLoss(ignore_index=PAD)
    history = []
    for epoch in range(EPOCHS):
        random.shuffle(train)
        encoder.train(); decoder.train()
        total = 0.0
        for start in range(0, len(train), BATCH):
            chunk = train[start:start + BATCH]
            enc = encoder(pad_batch(chunk, 'input', vocab))
            hidden = decoder.initial(enc)
            targets = [target_ids(row['target'], vocab) for row in chunk]
            maxlen = max(len(ids) for ids in targets)
            targets = [ids + [PAD] * (maxlen - len(ids)) for ids in targets]
            target_tensor = torch.tensor(targets, dtype=torch.long)
            token = torch.full((len(chunk), 1), BOS, dtype=torch.long)
            loss = torch.tensor(0.0)
            for step in range(maxlen):
                logits, hidden = decoder.step(token, hidden, enc)
                loss = loss + lossfn(logits[:, 0, :], target_tensor[:, step])
                token = target_tensor[:, step:step + 1]
            opt.zero_grad()
            (loss / maxlen).backward()
            opt.step()
            total += float(loss) / maxlen
        history.append(round(total, 3))
        print('epoch', epoch + 1, 'loss', history[-1], flush=True)
    model_path = ROOT / '.local/action-gen/seq2seq.pt'
    model_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({'encoder': encoder.state_dict(), 'decoder': decoder.state_dict(),
                'vocab': vocab, 'inverse': inverse}, model_path)
    program = {'source': 'T63 program baseline', 'compoundMissed': 22, 'compoundAuthored': 22,
               'programActions': 47, 'authoredActions': 81}
    report = {
        'train': len(train), 'vocab': len(vocab), 'params': sum(p.numel() for p in params),
        'history': history,
        'testReal': evaluate(decoder, encoder, test_real, vocab, inverse, program),
        'testAuthored': evaluate(decoder, encoder, test_authored, vocab, inverse),
        'model': '.local/action-gen/seq2seq.pt',
    }
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
