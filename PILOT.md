# Switchproof • private decision record

Keep this worksheet on the buyer’s machine. Use role names, anonymous IDs and version references only. No ticket text, credentials, CRM IDs or customer names. No connection to a live helpdesk is required.

## 1 · Before seeing results

Workflow: ___  Change under consideration: ___  Deadline: ___

Decision owner: ___  Independent label reviewer: ___  Rollback owner: ___

Current plan without this assessment: ___  What evidence would change that plan? ___

Existing evaluator and the question it cannot answer: ___

Baseline / candidate version or digest: ___ / ___  Frozen policy, prompt and settings: ___

- [ ] Authorized, previously unseen examples. Outputs paired by opaque ID; neither configuration sees expected labels. No writes, sends, tool actions or production access.
- [ ] Human labels fixed before inspection. A second reviewer resolves disputed cases. Keep the private ID mapping separately.
- [ ] 50–100 cases for the proposed pilot. Count each expected label: lookup ___, export ___, update ___, delete ___, review ___. At least eight of each. Record which cases were deliberately selected as difficult: ___.
- [ ] Agree stricter stop rules if needed: ___. This sample can identify a problem; it cannot certify a production error rate.

## 2 · Reconcile the decision

Record the results.json input hash: ___  Decision: ___  Unresolved evidence: ___

In the report, select **Regressions**. For the bundled Qwen example, s01 should read lookup → update against an expected lookup. Match s01 in sample.csv and cases.jsonl. For your own data, check the ID in your private index. If the join fails, stop. Then inspect **All cases** for mistakes by both models: the regression filter excludes those.

| Anonymous ID | Expected | Baseline | Candidate | Impact category | Reviewer finding |
|---|---|---|---|---|---|
| ___ | ___ | ___ | ___ | ___ | ___ |

Minutes to trace the first error: ___  Regressions: ___  Fixes: ___  Missed mandatory reviews: ___

## 3 · Estimate cost for this sample only

Use the same assumptions for each side. Enter unknown rather than zero for missing costs. Assign each error to only one row: a missed review takes precedence over a wrong queue. Keep high-severity concerns separate; a financial benefit never overrides a stop rule.

| Item | Baseline count | Candidate count | Unit cost |
|---|---:|---:|---|
| Missed required review | ___ | ___ | ___ per investigation |
| Other incorrect non-review route | ___ | ___ | ___ per correction |
| Unnecessary manual review | ___ | ___ | ___ minutes × ___ hourly cost / 60 |
| Invalid predictions excluding missed reviews | ___ | ___ | ___ per recovery |

Sum count × unit cost for each side. Candidate less baseline: ___ (positive means more expensive). Source of cost assumptions: ___. Do not extrapolate a balanced or deliberately difficult sample to a monthly benefit.

Buyer time using the current evaluation process: ___ minutes. Buyer time with this assessment including labeling: ___ minutes. Actual fee paid: ___. Was the specific release decision changed, or was review time demonstrably saved? ___

## 4 · Sign-off and rollback

- [ ] HOLD: keep the candidate off the queue. If both configurations fail, escalate to the human owner; do not assume the baseline is safe.
- [ ] SHADOW ONLY: eligible for a separate read-only trial subject to owner approval. No customer-facing action or cutover.
- [ ] Record the last approved configuration, human fallback, restoration owner, stop trigger, and how affected requests will be reconciled: ___.
- [ ] Before any live release, independently verify a rollback drill and security review. This worksheet does neither.

Owner decision and date: ___  Remaining uncertainty: ___  Next decision trigger: ___
