"""Score local labels or compare Micro against an existing baseline. No Ollama needed."""
import argparse
import csv
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import time
from micro import Micro
from report import render
from switchproof import HERE, LABELS, LOCAL, gate, load_cases, sha, strict


def imported(data):
    if len(data) > 1024*1024:
        raise ValueError('maximum CSV size is 1 MiB')
    reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig')), strict=True)
    if reader.fieldnames != ['id','expected','baseline','candidate']:
        raise ValueError('expected CSV header: id,expected,baseline,candidate')
    rows, ids = [], set()
    for i,r in enumerate(reader,2):
        if (None in r or not re.fullmatch('[a-zA-Z0-9_-]{1,40}', r['id'] or '')
                or r['id'] in ids or r['expected'] not in LABELS
                or any(r[k] not in LABELS+['error'] for k in ('baseline','candidate'))):
            raise ValueError(f'invalid or duplicated record at row {i}')
        ids.add(r['id'])
        rows.append(dict(r, baseline_ms=None, candidate_ms=None))
    if not 1 <= len(rows) <= 500:
        raise ValueError('supply 1–500 paired rows')
    report = gate(rows)
    for side in ('baseline','candidate'):
        report[side].update(model='Imported '+side, digest=None)
    report.update(dataset='synthetic' if sha(data) == '24abf92a29327fe074007fac67aa6cc28f6f3211ab5ae9f695a9a9cb8f467d55' else 'user-supplied',
                  dataset_sha256=sha(data), runtime='Offline CSV · unverified model identities', rows=rows)
    return report


def compare_micro(source, path):
    cases, digest = load_cases(path)
    blob = source.read_bytes()
    saved = json.loads(blob, object_pairs_hook=strict)
    if (digest != saved['dataset_sha256'] or len(cases) != len(saved['rows'])
            or saved['baseline']['model'] == LOCAL):
        raise ValueError('incompatible baseline or case file')
    model = Micro(HERE/'micro.json')
    model.require_unseen(cases)
    rows = []
    for r, prior in zip(cases, saved['rows']):
        elapsed = prior['baseline_ms']
        if (r['id'] != prior['id'] or r['expected'] != prior['expected']
                or prior['baseline'] not in LABELS+['error']
                or type(elapsed) not in (float,int) or not math.isfinite(elapsed) or elapsed < 0):
            raise ValueError('invalid baseline labels or timing')
        start = time.monotonic()
        pred = model.predict(r['text'])
        rows.append(dict(id=r['id'], expected=r['expected'], baseline=prior['baseline'],
                         baseline_ms=elapsed, candidate=pred,
                         candidate_ms=round(1000*(time.monotonic()-start),3)))
    report = gate(rows)
    report['baseline'].update({k:saved['baseline'][k] for k in ('model','digest')})
    report['candidate'].update(model=LOCAL, digest=sha((HERE/'micro.json').read_bytes()))
    report.update(rows=rows, dataset='synthetic' if digest == load_cases(HERE/'cases.jsonl')[1] else 'user-supplied',
                  dataset_sha256=digest, baseline_report_sha256=sha(blob),
                  runtime='Recorded baseline ('+saved['runtime']+') vs in-process Python Micro',
                  micro_code_sha256=sha((HERE/'micro.py').read_bytes()))
    return report


class ScoreArguments(argparse.ArgumentParser):
    def error(self, message):
        # Reserve exit 2 for a completed HOLD, including when invoked in CI.
        raise ValueError(message)


def main():
    parser = ScoreArguments(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--csv', type=Path)
    mode.add_argument('--micro-against', type=Path)
    parser.add_argument('--cases', type=Path, default=HERE/'cases.jsonl')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    if args.out.exists():
        raise ValueError('choose a new directory')
    if args.csv:
        with args.csv.open('rb') as f:
            r = imported(f.read(1024*1024+1))
    else:
        r = compare_micro(args.micro_against, args.cases)
    r.update(created_at=datetime.now(timezone.utc).isoformat(), code_sha256=sha(Path(__file__).read_bytes()),
             scorer_sha256=sha((HERE/'switchproof.py').read_bytes()))
    html = render(r)
    args.out.mkdir(parents=True, mode=0o700)
    (args.out/'results.json').write_text(json.dumps(r,indent=2)+'\n')
    (args.out/'report.html').write_text(html)
    print(r['decision'], r['candidate'], r['reasons'])
    return 2 if r['decision']=='HOLD' else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, csv.Error) as e:
        sys.exit(f'No decision: {e}')
