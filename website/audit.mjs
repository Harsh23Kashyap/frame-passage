const LIMIT = 2 * 1024 * 1024;

function number(value, label) {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw new Error(`${label} must be a finite number.`);
  return value;
}

function close(left, right, label) {
  if (Math.abs(left - right) > 1e-7) throw new Error(`${label}: ${left} does not match ${right}.`);
}

function frames(value, label) {
  if (!Array.isArray(value)) throw new Error(`${label} must be a list.`);
  for (const frame of value) {
    if (number(frame.length, `${label} length`) < 0 || number(frame.message_length, `${label} payload`) < 0) {
      throw new Error(`${label} contains a negative length.`);
    }
    if (!Number.isInteger(frame.index)) throw new Error(`${label} requires integer group indices.`);
  }
  return value;
}

export function auditTrace(text) {
  if (new TextEncoder().encode(text).length > LIMIT) throw new Error('Use a trace of at most 2 MiB.');
  let trace;
  try { trace = JSON.parse(text); } catch { throw new Error('The input is not valid JSON. Paste the trace array, without log prefixes.'); }
  if (!Array.isArray(trace) || trace.length < 1 || trace.length > 1000) throw new Error('Use an array containing 1 to 1,000 steps.');
  const ledger = [];
  let previous = { sent: 0, served: 0, loss: 0, decoded: 0 };
  for (let index = 0; index < trace.length; index++) {
    try {
      const step = trace[index];
      if (step.step !== index) throw new Error(`Expected step index ${index}.`);
      const action = step.action?.ABR;
      const observation = step.observation;
      if (!action || !observation?.cca_observation) throw new Error('Missing ABR action or native observation.');
      const network = observation.cca_observation;
      const sent = number(network.a, 'Sent units');
      const served = number(network.s, 'Served units');
      if (!Array.isArray(network.lo) || !network.lo.length) throw new Error('Missing loss observation.');
      const loss = number(network.lo.at(-1).l, 'Observed loss');
      const rate = number(action.cca_action?.rate, 'Action rate');
      if (sent < previous.sent - 1e-7 || served < previous.served - 1e-7 || loss < previous.loss - 1e-7) throw new Error('A cumulative traffic counter decreased.');
      close(sent - previous.sent, rate, 'Sent increment versus action');
      const transmitted = frames(action.frames_sent, 'Sent groups');
      close(transmitted.reduce((sum, frame) => sum + frame.length, 0), rate, 'Sent fragments versus rate');
      const received = frames(observation.frames_receiving, 'Receiving groups');
      const unresolvedGroups = frames(observation.frames_in_flight, 'Unresolved groups');
      if (new Set(received.map(frame => frame.index)).size !== received.length) throw new Error('Receiving group indices are duplicated.');
      close(received.reduce((sum, frame) => sum + frame.length, 0), served, 'Receiving ledger versus service');
      const unresolved = sent - served - loss;
      if (unresolved < -1e-7) throw new Error('Service plus observed loss exceeds sent units.');
      close(unresolvedGroups.reduce((sum, frame) => sum + frame.length, 0), unresolved, 'Unresolved ledger versus traffic counters');
      const decodedGroups = received.filter(frame => frame.length >= frame.message_length);
      let decoded = 0;
      for (const frame of decodedGroups) {
        if (!Array.isArray(frame.encoded_frames) || !frame.encoded_frames.every(Number.isInteger)) throw new Error('Decoded groups require integer frame memberships.');
        decoded += frame.encoded_frames.length;
      }
      if (decoded !== observation.frames_received || decoded < previous.decoded) throw new Error('Decoded frame count disagrees with group memberships.');
      const payload = decodedGroups.reduce((sum, frame) => sum + frame.message_length, 0);
      if (payload > served + 1e-7) throw new Error('Decoded message payload exceeds service.');
      ledger.push({ step: index, sent, served, loss, unresolved, decoded, payload, servedWithoutDecodedPayload: served - payload });
      previous = { sent, served, loss, decoded };
    } catch (error) {
      throw new Error(`Step ${index}: ${error.message}`);
    }
  }
  return { steps: trace.length, final: ledger.at(-1), ledger,
    scope: 'Compatible native ledger consistency only. This does not certify synthesis, deadlines, video quality or the physical network.' };
}

export function auditAction(text) {
  if (new TextEncoder().encode(text).length > LIMIT) throw new Error('Use an action record of at most 2 MiB.');
  let record;
  try { record = JSON.parse(text); } catch { throw new Error('The action record is not valid JSON.'); }
  const action = record?.action?.ABR;
  if (!action) throw new Error('Use a pre-commit record containing action.ABR.');
  const rate = number(action.cca_action?.rate, 'Action rate');
  if (rate < 0) throw new Error('The action rate must be nonnegative.');
  const sent = frames(action.frames_sent, 'Sent groups');
  const fragmentUnits = sent.reduce((sum, frame) => sum + frame.length, 0);
  const unaccountedUnits = rate - fragmentUnits;
  return { kind: 'pre-commit-action', balanced: Math.abs(unaccountedUnits) <= 1e-7,
    rate, fragmentUnits, unaccountedUnits,
    scope: 'Declared action rate versus described transmitted fragments only. This does not certify feasibility, deadlines, codec behavior or delivery.' };
}
