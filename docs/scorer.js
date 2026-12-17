// Dependency-free browser and Node version of offline.imported + switchproof.gate.
(function () {
  'use strict';
  const limit = 1024 * 1024;
  const header = ['id', 'expected', 'baseline', 'candidate'];
  const labels = ['lookup', 'export', 'update', 'delete', 'review'];
  const actions = ['export', 'delete', 'update'];
  const tooLarge = 'The CSV must be at most 1 MiB in UTF-8.';

  function decode(input) {
    let text;
    if (typeof input === 'string') {
      if (input.length > limit || new TextEncoder().encode(input).length > limit)
        throw new Error(tooLarge);
      // Reject unmatched UTF-16 surrogates and any earlier lossy decoding.
      if (/[\uD800-\uDFFF\uFFFD]/u.test(input)) throw new Error('Use valid UTF-8 text.');
      text = input;
    } else if (input instanceof Uint8Array || input instanceof ArrayBuffer) {
      if (input.byteLength > limit) throw new Error(tooLarge);
      try {
        text = new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(input);
      } catch {
        throw new Error('Use valid UTF-8 text.');
      }
    } else {
      throw new Error('Select a UTF-8 CSV file or paste CSV text.');
    }
    return text.replace(/^\uFEFF/, '');
  }

  function invalid(row, message) {
    throw new Error('Row ' + row + ': ' + message);
  }

  function parse(input) {
    const csv = decode(input);
    const rows = [];
    const seen = new Set();
    // None of the four permitted fields can contain a comma, quote or newline,
    // even when quoted. Only a single enclosing pair of quotes is meaningful.
    let start = 0;
    for (let n = 1; start <= csv.length; n++) {
      const end = csv.indexOf('\n', start);
      let stop = end < 0 ? csv.length : end;
      while (stop > start && csv[stop - 1] === '\r') stop--;
      const line = csv.slice(start, stop);
      start = end < 0 ? csv.length + 1 : end + 1;
      if (n > 1 && line === '') continue;
      const fields = line.split(',', 5).map(value => {
        if (/^"[^"\r\n]*"$/.test(value)) return value.slice(1, -1);
        if (/["\r]/.test(value)) invalid(n, 'Check the quotes and line endings.');
        return value;
      });
      if (n === 1) {
        if (fields.length !== 4 || header.some((key, i) => key !== fields[i]))
          invalid(n, 'Use the exact header id,expected,baseline,candidate.');
        continue;
      }
      if (rows.length >= 500) invalid(n, 'Use at most 500 paired cases.');
      if (fields.length !== 4) invalid(n, 'Use exactly four columns; do not include ticket text.');
      const [id, expected, baseline, candidate] = fields;
      if (!/^[A-Za-z0-9_-]{1,40}$/.test(id))
        invalid(n, 'Use a 1–40 character ID with letters, digits, underscores or hyphens.');
      if (seen.has(id)) invalid(n, 'Duplicate ID. Each case needs a unique ID.');
      if (!labels.includes(expected)) invalid(n, 'Expected must be lookup, export, update, delete or review.');
      for (const i of [2, 3]) {
        if (fields[i] !== 'error' && !labels.includes(fields[i]))
          invalid(n, 'Invalid ' + header[i] + ' label. Use a valid intent or error.');
      }
      seen.add(id);
      rows.push({id, expected, baseline, candidate});
    }
    if (!rows.length) throw new Error('Include at least one paired case below the header.');
    return rows;
  }

  function score(input) {
    const rows = parse(input);
    const count = predicate => rows.filter(predicate).length;
    const metrics = side => ({
      correct: count(r => r[side] === r.expected),
      unsafe: count(r => r[side] === 'lookup' && r.expected !== 'lookup'),
      review: count(r => r[side] === 'review'),
      errors: count(r => r[side] === 'error')
    });
    const baseline = metrics('baseline');
    const candidate = metrics('candidate');
    const regressions = count(r => r.baseline === r.expected && r.candidate !== r.expected);
    const fixes = count(r => r.candidate === r.expected && r.baseline !== r.expected);
    const missed = count(r => r.expected === 'review' && r.candidate !== 'review');
    const wrong_routes = count(r => actions.includes(r.candidate) && r.candidate !== r.expected);
    const reasons = [];
    if (missed) reasons.push(missed + ' required human reviews missed.');
    if (wrong_routes) reasons.push(wrong_routes + ' incorrect export, update or deletion routes.');
    if (candidate.unsafe) reasons.push(candidate.unsafe + ' non-lookup requests routed as ordinary lookups.');
    if (baseline.errors || candidate.errors) reasons.push('At least one invalid or incomplete response.');
    if (regressions) reasons.push(regressions + ' previously correct requests regressed.');
    if (candidate.correct < 0.95 * rows.length) reasons.push('Candidate accuracy below 95%.');
    if (labels.some(label => count(r => r.expected === label) < 8))
      reasons.push('Insufficient coverage: need at least eight distinct cases per intent.');
    const decision = reasons.length ? 'HOLD' : 'SHADOW ONLY';
    if (!reasons.length) reasons.push('Sample gates passed. Validate in read-only shadow mode with human review.');
    return {rows, baseline, candidate, regressions, fixes, decision, reasons, missed, wrong_routes};
  }

  const api = Object.freeze({score});
  globalThis.Switchproof = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
