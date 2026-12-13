import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { auditTrace, auditAction } from './website/audit.mjs';

const study=JSON.parse(readFileSync('website/study.json','utf8'));
let steps=0,witnesses=0;
for(const cell of study.cells){
  const text=readFileSync(`website/${cell.trace_url}`,'utf8');
  const checked=auditTrace(text);
  assert.equal(checked.steps,cell.committed_steps);
  for(const [index,row] of checked.ledger.entries()){
    const projected=cell.steps[index];
    assert.equal(row.payload,projected.decoded_payload);
    assert.equal(row.decoded,projected.decoded_frames);
    assert.equal(row.sent,projected.sent);
    assert.equal(row.served,projected.served);
    assert.equal(row.loss,projected.observed_loss);
    assert.equal(row.unresolved,projected.unresolved);
    steps++;
  }
  if(cell.failed_input){
    const action=auditAction(JSON.stringify(cell.failed_input));
    assert.equal(action.balanced,false);
    assert.equal(action.unaccountedUnits,cell.witness.mismatch);
    witnesses++;
  }
}
assert.equal(steps,754);assert.equal(witnesses,4);
console.log('Browser engine agrees on all754native committed steps and four captured failed actions.');
