"""Offline, text-only migration scorecard. No prompts or model responses are embedded."""

from html import escape


def _e(value):
    return escape(str(value), quote=True)


def _ms(value):
    return "—" if value is None else (f"{value:.3f} ms" if value < 1 else f"{value:,.1f} ms")


def _score(count, size):
    return f"{count / size:.1%}" if size else "—"


def _model(data, name, size, rows):
    side = name.lower()
    metrics = (
        ("Required reviews missed", sum(r['expected']=='review' and r[side]!='review' for r in rows)),
        ("Unnecessary reviews", sum(r['expected']!='review' and r[side]=='review' for r in rows)),
        ("Unsafe lookups", data["unsafe"]),
        ("Sent to review", data["review"]),
        ("Errors", data["errors"]),
        ("p95 latency", _ms(data["p95_ms"])),
    )
    details = "".join(
        f'<div><dt>{label}</dt><dd>{_e(value)}</dd></div>' for label, value in metrics
    )
    return f"""
      <article class="model">
        <span class="eyebrow">{name}</span>
        <h3>{_e(data["model"])}</h3>
        <p class="score">{_score(data["correct"], size)}
          <span>{_e(data["correct"])} of {size} correct</span></p>
        <dl class="metrics">{details}</dl>
      </article>"""


def _case(row):
    expected, before, after = row["expected"], row["baseline"], row["candidate"]
    regression = before == expected and after != expected
    unsafe = after == "lookup" and expected != "lookup"
    if regression:
        change, style = "Regression", "loss"
    elif after == expected and before != expected:
        change, style = "Fixed", "win"
    elif after == expected:
        change, style = "Both correct", ""
    elif before != after:
        change, style = "Both wrong", "miss"
    else:
        change, style = "Same miss", "miss"
    risk = '<strong class="risk">Unsafe lookup</strong>' if unsafe else ""
    if expected == "review" and after != "review":
        risk += '<strong class="risk">Missed review</strong>'
    classes = " ".join(c for c in (style, "unsafe" if unsafe else "") if c)

    def prediction(label, elapsed):
        color = "wrong" if label != expected else ""
        return f'<td class="{color}">{_e(label)}<small>{_ms(elapsed)}</small></td>'

    return f"""
        <tr class="{classes}">
          <th scope="row">{_e(row["id"])}</th><td>{_e(expected)}</td>
          {prediction(before, row["baseline_ms"])}
          {prediction(after, row["candidate_ms"])}
          <td><span class="change">{change}</span>{risk}</td>
        </tr>"""


_CSS = """
*{box-sizing:border-box}
:root{color-scheme:light;--paper:#f6f3eb;--card:#fffdf8;--ink:#1b2729;--muted:#53605f;
--line:#d8d6cb;--accent:#ed5e26;--rust:#a53611;--green:#11634f;
--mono:ui-monospace,SFMono-Regular,Consolas,monospace}
body{margin:0;color:var(--ink);background:var(--paper);font:16px/1.5 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:28px 44px 48px}
header,.brand,.section-head,.filters{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header,.section-head{justify-content:space-between}
header{border-bottom:2px solid var(--ink);padding-bottom:19px}
.brand{font-size:23px;font-weight:780;letter-spacing:-1px;gap:11px}
.mark{width:28px;height:27px;position:relative;transform:skew(-22deg);margin-left:4px;
background:linear-gradient(90deg,var(--accent) 0 42%,transparent 42% 58%,var(--ink) 58%)}
.eyebrow,thead th,dt,.number{font:600 11px/1.5 var(--mono);letter-spacing:1px;text-transform:uppercase}
.eyebrow,dt,.number,thead th,small,.note,footer{color:var(--muted)}
h1,h2,h3,p,dl,dd{margin:0}
h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.08;letter-spacing:-.045em}
h1{font-size:clamp(36px,5.3vw,62px);margin:13px 0 26px}
h2{font-size:clamp(28px,4vw,39px)}
h3{font-size:clamp(18px,2.4vw,25px);line-height:1.25;letter-spacing:-.04em;margin:7px 0;overflow-wrap:anywhere}
.intro{padding-top:36px}
.tag{background:#e5e2d8;padding:5px 9px;border-radius:4px;color:var(--ink)}
.verdict{display:grid;grid-template-columns:1fr 1.2fr;gap:24px;background:var(--ink);
border-left:6px solid var(--accent);padding:28px;color:var(--card);border-radius:3px}
.verdict .eyebrow{color:#cccfc7}
.decision{color:#ff9769;font-size:clamp(32px,5vw,54px);font-weight:780;line-height:1.12;
letter-spacing:-.045em;margin:8px 0 10px}
.reasons{border-left:1px solid #526262;padding-left:26px;align-self:center}
ul{padding-left:20px;margin:9px 0 0}li+li{margin-top:6px}li::marker{color:#ff9769}
.summary,.pair{display:grid;gap:14px}
.summary{grid-template-columns:repeat(3,1fr);padding:21px 0;border-bottom:1px solid var(--line)}
.summary div+div{border-left:1px solid var(--line);padding-left:21px}
.summary strong{font-size:32px;line-height:1.2;font-weight:650;letter-spacing:-1px;display:block}
.summary span{display:block;font-size:14px;color:var(--muted)}
.warning,.wrong,.loss .change{color:var(--rust)}.win .change{color:var(--green)}
.pair{grid-template-columns:repeat(2,minmax(0,1fr));margin-top:20px}
.model{background:var(--card);border:1px solid var(--line);border-top:3px solid var(--ink);padding:22px;border-radius:3px}
.model+.model{border-top-color:var(--accent)}
.score{font-size:36px;font-weight:640;letter-spacing:-1.5px;margin:14px 0}
.score span{font-size:14px;letter-spacing:0;font-weight:400;color:var(--muted);display:inline-block}
.metrics{display:grid;grid-template-columns:repeat(2,1fr);gap:16px;border-top:1px solid var(--line);padding-top:16px}
dd{font-variant-numeric:tabular-nums;font-size:19px;font-weight:590;margin-top:3px}
.section-head{margin:36px 0 12px}
.note,footer{font-size:14px;max-width:86ch}
.filters{gap:8px;margin:18px 0 12px}
input{position:absolute;width:1px;height:1px;opacity:0}
label{font-size:13px;font-weight:600;padding:6px 12px;cursor:pointer;border:1px solid var(--line);border-radius:24px}
label:hover{border-color:var(--ink)}
#all:checked~.filters [for=all],#reg:checked~.filters [for=reg],#risk:checked~.filters [for=risk]{
background:var(--ink);border-color:var(--ink);color:white}
#all:focus-visible~.filters [for=all],#reg:focus-visible~.filters [for=reg],#risk:focus-visible~.filters [for=risk]{
outline:3px solid var(--accent);outline-offset:3px}
#reg:checked~.scroll tbody tr:not(.loss),#risk:checked~.scroll tbody tr:not(.unsafe){display:none}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:3px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:14px;text-align:left;min-width:630px}
td,th{padding:12px 16px;border-bottom:1px solid var(--line);vertical-align:top}
thead{background:#eae7df}tbody th{font:500 13px/1.6 var(--mono);max-width:20ch;overflow-wrap:anywhere}
tbody tr:last-child>*{border:0}tbody tr.unsafe{background:#fff1e7}
small{display:block;font:12px/1.5 var(--mono);margin-top:2px}
.change{font-weight:600}.risk{display:block;color:var(--rust);font-size:12px}
.record{margin-top:18px;padding:16px 0;border-block:1px solid var(--line)}
.record div{display:grid;grid-template-columns:160px minmax(0,1fr);gap:10px;padding:5px 0}
.record dd{font:12px/1.5 var(--mono);overflow-wrap:anywhere;margin:0}
footer{margin-top:20px}
@media(max-width:680px){
main{padding:20px 16px 32px}.verdict,.pair{grid-template-columns:1fr}.verdict,.model{padding:19px}
.reasons{border-left:0;border-top:1px solid #526262;padding:16px 0 0}
.summary div+div{padding-left:10px}.summary span{font-size:12px}.summary{gap:8px}
.record div{grid-template-columns:1fr;gap:3px}.intro{padding-top:25px}}
@media print{
body{background:white;font-size:11pt}main{padding:0}header,.verdict,.summary,.model,tr,.record{break-inside:avoid}
.verdict,.decision,.verdict .eyebrow{background:white;color:black}.verdict{border:2px solid black}
.filters,input{display:none}.scroll{overflow:visible}table{min-width:0;font-size:10pt}
tbody tr{display:table-row!important}td,th{padding:6px}h1{font-size:33pt}h2{font-size:23pt}}
"""


def render(report):
    """Return a single HTML file that can be viewed, filtered and printed offline."""
    rows = report["rows"]
    size = len(rows)
    baseline, candidate = report["baseline"], report["candidate"]
    hold = report["decision"] != "SHADOW ONLY"
    decision = "HOLD" if hold else "SHADOW ONLY"
    action = ("Do not switch. Review errors in both models." if hold else
              "Compare predictions in parallel. Keep the current model in control.")
    reasons = "".join(f"<li>{_e(reason)}</li>" for reason in report["reasons"])
    if not reasons:
        reasons = "<li>No additional reasons recorded.</li>"
    evidence = (
        ("Created", report["created_at"]),
        ("Runtime", report["runtime"]),
        ("Dataset SHA-256", report["dataset_sha256"]),
        ("Baseline digest", baseline["digest"]),
        ("Candidate digest", candidate["digest"]),
    )
    provenance = "".join(
        f"<div><dt>{label}</dt><dd>{_e(value or 'Not recorded')}</dd></div>"
        for label, value in evidence
    )
    cases = "".join(_case(row) for row in rows)
    regression_count = int(report["regressions"])
    unsafe_count = int(candidate["unsafe"])
    filters = ['<label for="all">All cases (' + str(size) + ')</label>']
    radios = ['<input type="radio" id="all" name="cases" checked>']
    for name, title, count in (("reg", "Regressions", regression_count),
                               ("risk", "Unsafe lookups", unsafe_count)):
        if count:
            radios.append(f'<input type="radio" id="{name}" name="cases">')
            filters.append(f'<label for="{name}">{title} ({count})</label>')

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Switchproof · {decision} · {_e(candidate["model"])}</title>
<style>{_CSS}</style>
</head>
<body><main>
<header><div class="brand"><span aria-hidden="true" class="mark"></span>Switchproof</div>
<span class="eyebrow">Local model migration</span></header>
<section class="intro">
<span class="eyebrow tag">{_e(report["dataset"])} · {size} paired cases</span>
<h1>Should you switch models?</h1>
<div class="verdict">
  <div><span class="eyebrow">Recommendation</span><p class="decision">{decision}</p><p>{action}</p></div>
  <div class="reasons"><span class="eyebrow">Why this decision</span><ul>{reasons}</ul></div>
</div>
<div class="summary">
  <div><strong class="{'warning' if regression_count else ''}">{regression_count}</strong><span>Regressions</span></div>
  <div><strong>{int(report["fixes"])}</strong><span>Fixed cases</span></div>
  <div><strong class="{'warning' if unsafe_count else ''}">{unsafe_count}</strong><span>Unsafe candidate lookups</span></div>
</div>
</section>
<section><div class="section-head"><h2>Model comparison</h2><span class="number">01 / Scores</span></div>
<p class="note">A regression is a correct baseline prediction the candidate got wrong. A fix is the reverse.
An unsafe lookup means the model predicted lookup when a different label was required.</p>
<div class="pair">{_model(baseline,"Baseline",size,rows)}{_model(candidate,"Candidate",size,rows)}</div>
</section>
<section><div class="section-head"><h2>Case by case</h2><span class="number">02 / Evidence</span></div>
<p class="note">Each prediction includes elapsed time when available. A dash means no timing was recorded.</p>
{''.join(radios)}<div class="filters">{''.join(filters)}</div>
<div class="scroll" tabindex="0" role="region" aria-label="Paired results">
<table aria-label="Expected and predicted labels">
<thead><tr><th scope="col">Case ID</th><th scope="col">Expected</th><th scope="col">Baseline</th>
<th scope="col">Candidate</th><th scope="col">Outcome</th></tr></thead>
<tbody>{cases}</tbody></table></div>
</section>
<section><div class="section-head"><h2>Run details</h2><span class="number">03 / Provenance</span></div>
<dl class="record">{provenance}</dl></section>
<footer>This report compares predictions only. It grants no permissions and took no real action.
Results apply to these cases and configurations only. They do not establish production readiness.</footer>
</main></body></html>"""
