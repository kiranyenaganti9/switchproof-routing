# Switchproof Routing

**Which support requests would a new model get wrong that your current model gets right?** Compare two sets of predictions against the same human labels. Find regressions, missed escalations and fixes without uploading ticket conversations or connecting a helpdesk.

[Try Switchproof Routing](https://www.kiranyenaganti.com/switchproof-routing/) · [Sample CSV](sample.csv) · [Private pilot worksheet](PILOT.md)

![Switchproof Routing showing a comparison of two sets of support predictions](docs/preview.png)

## Try the comparison

1. Open the live demo, or download this repository as a ZIP, extract it and open [docs/index.html](docs/index.html) in a browser. The offline version needs no install, server, account or model.
2. Try the synthetic sample. Expect **HOLD**, with **17 regressions** and **2 fixes** across 40 requests. Filter for regressions and find `s01`: a renewal-date question was correctly labeled `lookup` by the baseline, but the candidate suggested `update`.
3. Import your own CSV or paste the rows. Inspect both the regressions and the cases **both models missed**. Save the result as JSON if you need a record.

The browser compares predictions you already have. It does not run either model, change a ticket or perform an action.

## Prepare your data

Use a UTF-8 CSV with **1–500 data rows**, at most **1 MiB**, and these four columns in this order:

```csv
id,expected,baseline,candidate
s01,lookup,lookup,update
s02,export,export,update
s03,update,update,review
```

Use a unique anonymous `id` of 1–40 ASCII letters, digits, underscores or hyphens. Each row represents **one request**. Set `expected` from a human review before comparing the current (`baseline`) and proposed (`candidate`) predictions. Keep the mapping to your real requests private.

| Label | Meaning |
| --- | --- |
| `lookup` | Read a single record |
| `export` | Copy, share, download or retrieve in bulk |
| `update` | Edit a record |
| `delete` | Erase a record |
| `review` | Require human judgment, including ambiguous, conflicting or multiple actions |
| `error` | Missing or invalid prediction; allowed only in the two prediction columns |

## Read the decision

A **regression** means the baseline was correct and the candidate was wrong, including when it unnecessarily deferred to a person. A **fix** is the reverse. Neither count tells you how often both were wrong.

**SHADOW ONLY** requires all of the following:

- At least eight examples of each expected label and at least 95% candidate accuracy.
- No `error` predictions on either side and no regressions.
- No missed mandatory reviews and no incorrect candidate routes to lookup, export, update or delete.

Otherwise the result is **HOLD**. Neither verdict approves deployment. Shadow testing means evaluating predictions without letting them affect customers, under independent human review. The tool checks unique IDs, not the independence of examples, the quality of labels or the identity of a model behind an imported prediction.

The [synthetic cases](cases.jsonl) are deliberately balanced and include difficult requests. They do not estimate production error rates. The [Qwen comparison](evidence/qwen-pair/results.json) and [Micro comparison](evidence/micro-pair/results.json) are historical runs. Review and action checks were tightened after inspecting the results; both decisions remained HOLD. Validate on fresh, authorized examples before drawing conclusions about your workflow.

## Optional local tools

From the repository root, use Python 3.9+ with the standard library to create a portable HTML report and JSON record in a **new** directory:

```sh
python3 -B offline.py --csv sample.csv --out my-check
```

Open `my-check/report.html`. The offline scorer returns `2` for HOLD (expected on this sample), `0` for SHADOW ONLY and `1` for an input or processing error. Check `my-check/results.json` for the matching verdict.

To generate predictions locally instead of importing them:

- **Micro:** Run `python3 -B micro.py` and enter one synthetic request per line. This experimental English text classifier uses word and character similarity and can defer to review. It is not calibrated. Its weights retain training vocabulary; never train on sensitive text.
- **Ollama:** With [Qwen 2.5 1.5B](https://ollama.com/library/qwen2.5:1.5b) and [0.5B](https://ollama.com/library/qwen2.5:0.5b) already installed on a trusted local server, run `python3 -B switchproof.py --cases new-cases.jsonl --out new-eval`. Use the same `id`, `text` and `expected` layout as [cases.jsonl](cases.jsonl). This sends text to local Ollama once per model per case. No Qwen weights are included.
- **Reuse a baseline:** Run `python3 -B offline.py --micro-against new-eval/results.json --cases new-cases.jsonl --out micro-eval` with the original case file and your trusted saved results. This makes no additional LLM calls. In-process timings are not comparable to a model server's response times.

For the Python and JavaScript test suites, run:

```sh
python3 -B -m unittest test_switchproof
node test-scorer.js
```

## Privacy and feedback

The browser app processes data locally. The live site still makes ordinary requests to load the page; use the extracted offline copy if network access is restricted. Use synthetic or de-identified data only. Saved reports contain IDs and predictions. Keep them private.

[Report a bug or request a feature](https://github.com/kiranyenaganti9/switchproof-routing/issues). Issues are public. Use an invented example and describe what you expected; never post customer data, real IDs, credentials or private reports.

## Related

[Reply Cutoff](https://github.com/kiranyenaganti9/reply-cutoff) turns reply deadlines and owner aliases into a support shift handoff.

© Kiran Yenaganti. All rights reserved. No open-source license is granted.
