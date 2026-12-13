import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { auditAction } from './website/audit.mjs';

let actions = 0, mismatches = 0;
for (const capacity of [10, 40]) for (const buffer of [5, 40]) for (const variant of ['original', 'candidate']) {
  const inputs = JSON.parse(readFileSync(`probe-results/first/c${capacity}-b${buffer}-${variant}/inputs.json`, 'utf8'));
  for (const [index, input] of inputs.entries()) {
    const result = auditAction(JSON.stringify(input));
    const expectedMismatch = variant === 'original' && index === 3;
    assert.equal(result.balanced, !expectedMismatch);
    if (expectedMismatch) {
      assert.equal(result.unaccountedUnits, capacity === 10 ? 2 : 4);
      mismatches++;
    }
    actions++;
  }
}
assert.equal(mismatches, 4);
assert.throws(() => auditAction('null'), /action.ABR/);
assert.throws(() => auditAction('{'), /not valid JSON/);
assert.throws(() => auditAction(JSON.stringify({ action: { ABR: { cca_action: { rate: -1 }, frames_sent: [] } } })), /nonnegative/);
console.log(`${actions} actual native pre-commit actions checked; exactly 4 source-matched accounting mismatches.`);
