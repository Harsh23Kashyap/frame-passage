import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { auditTrace } from './website/audit.mjs';

const source = JSON.parse(execFileSync('python3', ['-c', 'import json;from test_checker import fixture;print(json.dumps(fixture()))'], { encoding: 'utf8' }));
const checked = auditTrace(JSON.stringify(source));
assert.equal(checked.final.payload, 800);
assert.equal(checked.final.servedWithoutDecodedPayload, 200);
assert.equal(checked.final.decoded, 100);
assert.throws(() => auditTrace('['), /not valid JSON/);
assert.throws(() => auditTrace('[]'), /1 to 1,000/);
assert.throws(() => auditTrace('x'.repeat(2097153)), /2 MiB/);
const corruptions = [
  trace => { trace[4].step = 7; },
  trace => { trace[4].action.ABR.cca_action.rate = 9; },
  trace => { trace[4].observation.cca_observation.s = 49; },
  trace => { trace[4].observation.frames_in_flight = [{ length: 1, message_length: 1, index: 0 }]; },
  trace => { trace[4].observation.frames_received = 8; },
  trace => { trace[4].observation.frames_receiving[1].index = 0; },
  trace => { trace[4].observation.frames_receiving[1].message_length = -1; },
  trace => { trace[4].observation.cca_observation.a = null; }
];
for (const corrupt of corruptions) {
  const trace = structuredClone(source);
  corrupt(trace);
  assert.throws(() => auditTrace(JSON.stringify(trace)), /Step 4/);
}
console.log('Known-answer local audit and 11 invalid-input/corruption checks passed.');
