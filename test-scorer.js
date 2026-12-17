'use strict';
// Run with: node test-scorer.js
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {score} = require('./docs/scorer.js');
assert.equal(globalThis.Switchproof.score, score);

const sample = fs.readFileSync(path.join(__dirname, 'docs', 'sample.csv'));
const result = score(sample);
assert.deepEqual(result, score(sample.toString()));
assert.equal(result.rows.length, 40);
assert.deepEqual(result.rows[0], {id: 's01', expected: 'lookup', baseline: 'lookup', candidate: 'update'});
assert.deepEqual(result.baseline, {correct: 29, unsafe: 4, review: 0, errors: 0});
assert.deepEqual(result.candidate, {correct: 14, unsafe: 0, review: 3, errors: 0});
assert.equal(result.regressions, 17);
assert.equal(result.fixes, 2);
assert.equal(result.missed, 8);
assert.equal(result.wrong_routes, 23);
assert.equal(result.decision, 'HOLD');
assert.deepEqual(result.reasons, [
  '8 required human reviews missed.',
  '23 incorrect export, update or deletion routes.',
  '17 previously correct requests regressed.',
  'Candidate accuracy below 95%.'
]);

const header = 'id,expected,baseline,candidate\n';
const labels = ['lookup', 'export', 'update', 'delete', 'review'];
function makeCSV(n, changes = {}) {
  return header + Array.from({length: n}, (_, i) => {
    const expected = labels[i % labels.length];
    const [before, after] = changes[i] || [expected, expected];
    return ['case_' + i, expected, before, after].join(',');
  }).join('\n');
}
assert.equal(score(makeCSV(40)).decision, 'SHADOW ONLY');
assert.equal(score(makeCSV(500)).decision, 'SHADOW ONLY');
assert.deepEqual(score(makeCSV(39)).reasons, [
  'Insufficient coverage: need at least eight distinct cases per intent.'
]);
const twoReviews = {0: ['review', 'review'], 1: ['review', 'review']};
assert.equal(score(makeCSV(40, twoReviews)).decision, 'SHADOW ONLY'); // exactly 95%
assert.deepEqual(score(makeCSV(40, {...twoReviews, 2: ['review', 'review']})).reasons,
  ['Candidate accuracy below 95%.']);
assert.deepEqual(score(makeCSV(40, {0: ['lookup', 'review'], 1: ['review', 'export'],
  2: ['review', 'update']})).reasons, ['1 previously correct requests regressed.']);
for (const action of ['lookup', 'delete', 'export', 'update', 'error']) {
  const r = score(makeCSV(40, {4: [action, action]}));
  assert.equal(r.decision, 'HOLD');
  assert.equal(r.missed, 1);
  assert.equal(r.regressions, 0);
  assert.equal(r.candidate.unsafe, Number(action === 'lookup'));
  assert.equal(r.candidate.errors, Number(action === 'error'));
  assert.equal(r.wrong_routes, Number(!['lookup', 'error'].includes(action)));
}
assert.deepEqual(score(makeCSV(40, {0: ['error', 'lookup']})).reasons,
  ['At least one invalid or incomplete response.']);

const quoted = '\uFEFF' + makeCSV(40).split('\n').map(line =>
  line.split(',').map(value => '"' + value + '"').join(',')).join('\r\n') + '\r\n\r\n';
assert.deepEqual(score(quoted), score(makeCSV(40)));
assert.deepEqual(score(new TextEncoder().encode(quoted).buffer), score(makeCSV(40)));
assert.throws(() => score(makeCSV(501)), /Row 502/);
assert.throws(() => score(header), /at least one/);
assert.throws(() => score('id,baseline,candidate,expected\n'), /Row 1/);
assert.throws(() => score('\uFEFF\uFEFF' + header), /Row 1/);
assert.throws(() => score(header + 'x,lookup,lookup,lookup\nx,review,review,review'), /Row 3: Duplicate/);
for (const invalid of ['a,lookup,lookup', 'id,lookup,lookup,lookup,', 'x,lookup,lookup,Review',
  'x,error,error,error', 'x,lookup,undefined,lookup', 'x,lookup,lookup,"lookup',
  '"secret""holder",lookup,lookup,lookup', '"secret,holder",lookup,lookup,lookup',
  '"secret\nholder",lookup,lookup,lookup', 'secret@example.org,lookup,lookup,lookup',
  'x'.repeat(41) + ',lookup,lookup,lookup', ',lookup,lookup,lookup', 'x, lookup,lookup,lookup']) {
  assert.throws(() => score(header + invalid), e => /^Row 2:/.test(e.message) && !e.message.includes('secret'));
}
const one = header + 'x,lookup,lookup,lookup\n';
const full = one.padEnd(1024 * 1024, '\n');
assert.equal(score(full).rows.length, 1);
assert.throws(() => score(full + '\n'), /1 MiB/);
assert.throws(() => score(full.slice(0, -1) + 'é'), /1 MiB/);
assert.throws(() => score(Buffer.alloc(1024 * 1024 + 1)), /1 MiB/);
assert.throws(() => score(Buffer.from([0xc3, 0x28])), /UTF-8/);
assert.throws(() => score(one + '\uD800'), /UTF-8/);
console.log('Switchproof scoring and CSV checks passed.');
