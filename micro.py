"""Small local intent classifier. No network, tools, prompt interpreter or dependencies."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent


def fingerprint(text):
    return hashlib.sha256(' '.join(text.casefold().split()).encode()).hexdigest()


def features(text):
    words = re.findall('[a-z]+', text.lower())
    words = [w for w in words if w not in
             'a an the that this to for at i can could would you please we my our it is in of on and'.split()]
    counts = Counter(words)
    for w in words:
        if len(w) > 3:
            for j in range(len(w)-2):
                counts['#'+w[j:j+3]] += .22
    return counts


def unit(vector):
    norm = math.sqrt(sum(x*x for x in vector.values())) or 1
    return {k:v/norm for k,v in vector.items()}


def train():
    from switchproof import load_cases, LABELS
    rows, digest = load_cases(ROOT/'train.jsonl')
    df = Counter()
    for r in rows:
        df.update(features(r['text']).keys())
    idf = {w:math.log((len(rows)+1)/(n+1))+1 for w,n in df.items()}
    vectors = {k: Counter() for k in LABELS}
    for r in rows:
        vectors[r['expected']].update(unit({w:v*idf[w] for w,v in features(r['text']).items()}))
    if any(not v for v in vectors.values()):
        raise ValueError('missing training class')
    data = dict(version=1, training_sha256=digest, training_ids=[fingerprint(r['text']) for r in rows],
                idf=idf, weights={k:unit(v) for k,v in vectors.items()})
    with (ROOT/'micro.json').open('x') as f:
        json.dump(data, f, sort_keys=True, separators=(',', ':'))


class Micro:
    def __init__(self, path):
        self.data = json.loads(path.read_text())
        if self.data['version'] != 1:
            raise ValueError('unknown model format')

    def require_unseen(self, rows):
        if any(fingerprint(r['text']) in self.data['training_ids'] for r in rows):
            raise ValueError('training and evaluation requests overlap')

    def predict(self, text):
        x = unit({w:v*self.data['idf'].get(w, 0) for w,v in features(text).items()})
        scores = sorted([(sum(v*weights.get(w,0) for w,v in x.items()), label)
                         for label,weights in self.data['weights'].items()], reverse=True)
        best,label = scores[0]
        if best < .12 or best-scores[1][0] < .04:
            return 'review'
        return label


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--train', action='store_true')
    args = parser.parse_args()
    if args.train:
        train()
    else:
        model = Micro(ROOT/'micro.json')
        for line in sys.stdin:
            if line.strip():
                print(json.dumps({'intent':model.predict(line), 'human_review_required':True}), flush=True)
