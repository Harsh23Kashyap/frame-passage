import { auditTrace, auditAction } from './audit.mjs';

const $ = selector => document.querySelector(selector);
const format = value => Number(value).toLocaleString(undefined, { maximumFractionDigits: 3 });
let study, policy = 'minimax', capacity = 10, buffer = 5, tick = 99, timer, localCheck, localInput;
let selectionRequest = 0;
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const cell = () => study?.cells.find(item => item.id === `c${capacity}-b${buffer}-${policy}`);
const noteKey = () => `frame-passage-note-${cell()?.id}`;
const labels = { minimax: 'Native minimax', rate: 'Original rate heuristic', candidate: 'Probe correction' };
const lastStep = () => Math.max(0, (cell()?.steps.length || 1)-1);

function stop() {
  clearInterval(timer);
  timer = undefined;
  $('#replay').textContent = 'Replay up to 10 steps';
}

function download(name, value) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2) + '\n'], { type: 'application/json' }));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function numbers(node, entries) {
  const list = document.createElement('dl');
  for (const [label, value] of entries) {
    const row = document.createElement('div'), term = document.createElement('dt'), definition = document.createElement('dd');
    term.textContent = label;
    definition.textContent = format(value);
    row.append(term, definition);
    list.append(row);
  }
  node.replaceChildren(...(node.tagName === 'DL' ? [...list.children] : [list]));
}

function drawCurve() {
  const selected = cell();
  const max = Math.max(1, ...selected.steps.map(step => step.decoded_payload));
  const x = index => 52 + index / 99 * 640, y = value => 228 - value / max * 196;
  let content = '';
  for (let index = 0; index <= 4; index++) {
    const value = max * index / 4;
    content += `<line class="chart-grid" x1="52" x2="692" y1="${y(value)}" y2="${y(value)}"/><text x="42" y="${y(value)+4}" text-anchor="end">${format(value)}</text>`;
  }
  const points = selected.steps.map(step => `${x(step.step)},${y(step.decoded_payload)}`).join(' ');
  const end = selected.steps.at(-1);
  content += `<polyline class="minimax-line" points="${points}"/><circle cx="${x(end.step)}" cy="${y(end.decoded_payload)}" r="5" class="flow-decoded"/>`;
  if (!selected.complete) content += `<text x="${Math.min(690,x(end.step)+12)}" y="${Math.max(18,y(end.decoded_payload)-14)}">Stopped after ${selected.steps.length} records</text>`;
  content += `<line class="cursor" x1="${x(tick)}" x2="${x(tick)}" y1="26" y2="234"/><text x="52" y="260">Step 1</text><text x="692" y="260" text-anchor="end">Step 100</text>`;
  $('#curve').innerHTML = `<svg viewBox="0 0 720 280" role="img" aria-label="Recorded decoded payload for the selected policy only. No values are extrapolated after a stop.">${content}</svg>`;
  $('#curve-caption').textContent = `${labels[policy]}, capacity ${capacity}, buffer ${buffer}. ${selected.steps.length} recorded steps of 100 planned. This trace has its own vertical scale; curve heights across selections are not a performance comparison.`;
}

function drawWitness() {
  const original = study.cells.find(item => item.id === `c${capacity}-b${buffer}-rate`);
  const witness = original.witness;
  if (!witness) return;
  const width = value => value / 5 * 300;
  $('#hero-witness').innerHTML = `<svg viewBox="0 0 430 238" role="img" aria-label="Original heuristic action at step ${witness.step+1}: declared rate ${witness.rate}, described fragment units ${witness.fragment_units}, mismatch ${witness.mismatch}."><text x="0" y="25">Declared rate</text><rect x="0" y="40" width="${width(witness.rate)}" height="28" rx="3" class="flow-sent"/><text x="${width(witness.rate)+10}" y="60">${format(witness.rate)}</text><text x="0" y="103">Described fragments</text><rect x="0" y="118" width="${width(witness.fragment_units)}" height="28" rx="3" class="flow-served"/><text x="${width(witness.fragment_units)+10}" y="138">${format(witness.fragment_units)}</text><path d="M${width(witness.fragment_units)} 160v14H${width(witness.rate)}v-14" class="witness-bracket"/><text x="0" y="214">Gap: ${format(witness.mismatch)} units</text></svg>`;
  $('#witness-caption').textContent = `Original heuristic, capacity ${capacity}, buffer ${buffer}, attempted step ${witness.step+1}. Normalized units; this is an action-description mismatch, not a measured network loss.`;
}

function drawFlow(step) {
  const values = [['Sent', step.sent, 'sent'], ['Served', step.served, 'served'], ['Decoded', step.decoded_payload, 'decoded']];
  const max = Math.max(1, step.sent, step.served);
  let marks = '';
  values.forEach(([label, value, className], index) => {
    const y = 34 + index * 56;
    marks += `<text x="0" y="${y+5}">${label}</text><rect x="86" y="${y-14}" width="${value/max*480}" height="24" rx="3" class="flow-${className}"/><text x="${Math.max(100, 94+value/max*480)}" y="${y+4}">${format(value)}</text>`;
  });
  $('#flow').innerHTML = `<svg viewBox="0 0 720 186" role="img" aria-label="Sent, served and decoded quantities at the selected step">${marks}</svg>`;
  $('#flow-caption').textContent = `${format(step.served-step.decoded_payload)} served units are not represented by decoded message payload at this step. This gap combines redundancy and incomplete groups; it is not a pure parity measurement.`;
}

function render() {
  if (!study) return;
  tick = Math.min(tick,lastStep());
  const selected = cell(), step = selected.steps[tick], trace = selected.trace?.[tick];
  $('#step').max = lastStep();
  $('#step').value = tick;
  $('#step-value').textContent = `${tick+1} / ${selected.steps.length} saved`;
  $('#previous').disabled = tick === 0;
  $('#next').disabled = tick === lastStep();
  $('#cell-status').textContent = selected.complete ? `${labels[policy]}: completed all 100 planned steps.` : `${labels[policy]}: stopped after ${selected.steps.length} committed steps. ${selected.failure}. No later values are available.`;
  $('#use-failed-action').disabled = !selected.failed_input;
  document.querySelectorAll('[data-policy]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.policy === policy)));
  document.querySelectorAll('[data-network]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.network === `${capacity}-${buffer}`)));
  numbers($('#numbers'), [['Decoded payload', step.decoded_payload], ['Decoded frames', step.decoded_frames], ['Sent units', step.sent], ['Served units', step.served], ['Observed loss', step.observed_loss], ['Unresolved units', step.unresolved]]);
  drawCurve();
  drawFlow(step);
  drawWitness();
  const body = $('#inventory');
  body.replaceChildren();
  for (const group of trace?.observation.frames_receiving || []) {
    const row = document.createElement('tr');
    for (const value of [group.index, group.encoded_frames.join(', '), format(group.length), format(group.message_length), group.length >= group.message_length ? 'Decoded' : 'Incomplete']) {
      const column = document.createElement('td');
      column.textContent = value;
      row.append(column);
    }
    body.append(row);
  }
  if (!body.children.length) {
    const row = document.createElement('tr'), column = document.createElement('td');
    column.colSpan = 5;
    column.textContent = trace ? 'No group has received data at this step.' : 'Native group details are unavailable until the selected trace loads.';
    row.append(column);
    body.append(row);
  }
  $('#inventory-caption').textContent = `${labels[policy]}, step ${tick+1}: cumulative receiving groups.`;
  $('#export-status').textContent = '';
}

async function selectTrace() {
  stop();
  const selected = cell(), request = ++selectionRequest;
  for (const id of ['export-review','use-selected','note-open']) $(`#${id}`).disabled = true;
  $('#trace-status').textContent = 'Loading the selected native record…';
  render();
  try {
    if (!selected.trace) {
      const response = await fetch(selected.trace_url);
      if (!response.ok) throw new Error(`Native trace request returned ${response.status}.`);
      const body = await response.text();
      const digest = await crypto.subtle.digest('SHA-256',new TextEncoder().encode(body));
      const sha256 = [...new Uint8Array(digest)].map(byte => byte.toString(16).padStart(2,'0')).join('');
      if (sha256 !== selected.trace_sha256) throw new Error('The native trace does not match its published source hash.');
      const trace = JSON.parse(body);
      if (!Array.isArray(trace) || trace.length !== selected.committed_steps) throw new Error('The native trace length is inconsistent.');
      selected.trace = trace;
    }
    if (request !== selectionRequest || selected !== cell()) return;
    $('#trace-status').textContent = 'Selected native trace loaded; its source hash matches.';
    for (const id of ['export-review','use-selected','note-open']) $(`#${id}`).disabled = false;
    render();
  } catch (error) {
    if (request !== selectionRequest || selected !== cell()) return;
    $('#trace-status').textContent = `${error.message} Group details and this trace's export remain unavailable. Retry the trace below.`;
  }
}

async function load() {
  stop();
  selectionRequest++;
  $('#load-status').textContent = 'Loading checked evidence…';
  $('#retry').disabled = true;
  $('#desk').hidden = true;
  $('#use-selected').disabled = true;
  study = undefined;
  try {
    const response = await fetch('study.json', { cache: 'no-store' });
    if (!response.ok) throw new Error(`Evidence request returned ${response.status}.`);
    const value = await response.json();
    if (value.mode !== 'probe-diagnostic' || value.original_primary !== null || !Array.isArray(value.cells) || value.cells.length !== 12 || value.cells.some(item => !item.steps?.length || item.steps.length !== item.committed_steps || item.steps.length > 100)) throw new Error('The checked diagnostic record is unavailable.');
    study = value;
    $('#finding').textContent = `The original heuristic stopped in all four settings. A probe-accounting correction completed ${study.diagnostic.candidate_complete_cells} of ${study.diagnostic.settings}; two settings still hit arithmetic errors. The original payload comparison remains unavailable.`;
    $('#load-status').textContent = `${study.total_saved_steps} saved committed steps across 12 traces. Native execution records were checked and replayed; stopped runs are retained.`;
    $('#reproduction').textContent = `Original execution outcomes, including failures, replayed with identical scientific traces and non-timing CSV fields. The separate diagnostic also replayed exactly. This does not complete the original comparison. The checker correction and two queue-bound CSV fields lacking independent JSON cross-validation are documented in the repository. Author artifact: ${study.upstream_head}.`;
    $('#networks').replaceChildren();
    for (const c of [10, 40]) for (const b of [5, 40]) {
      const button = document.createElement('button');
      button.dataset.network = `${c}-${b}`;
      button.textContent = `${c} capacity / ${b} buffer`;
      button.addEventListener('click', () => { capacity = c; buffer = b; selectTrace(); });
      $('#networks').append(button);
    }
    const table = document.createElement('table');
    table.innerHTML = '<caption>Execution completion only. The original payload primary is undefined.</caption><thead><tr><th>Capacity / buffer</th><th>Minimax</th><th>Original heuristic</th><th>Probe correction</th></tr></thead><tbody></tbody>';
    for (const c of [10,40]) for (const b of [5,40]) {
      const row = document.createElement('tr');
      const heading = document.createElement('th'); heading.scope = 'row'; heading.textContent = `${c} / ${b}`; row.append(heading);
      for (const name of ['minimax','rate','candidate']) {
        const item = study.cells.find(record => record.id === `c${c}-b${b}-${name}`);
        const column = document.createElement('td'); column.textContent = item.complete ? 'Completed 100' : `Stopped after ${item.committed_steps}`; row.append(column);
      }
      table.querySelector('tbody').append(row);
    }
    $('#paired').replaceChildren(table);
    $('#desk').hidden = false;
    await selectTrace();
  } catch (error) {
    $('#load-status').textContent = `${error.message} The study review and export are unavailable. You can still check a compatible trace below, or retry.`;
  } finally { $('#retry').disabled = false; }
}

$('#retry').addEventListener('click', load);
$('#previous').addEventListener('click', () => { stop(); tick = Math.max(0, tick-1); render(); });
$('#next').addEventListener('click', () => { stop(); tick = Math.min(lastStep(), tick+1); render(); });
$('#step').addEventListener('input', event => { stop(); tick = Number(event.target.value); render(); });
document.querySelectorAll('[data-policy]').forEach(button => button.addEventListener('click', () => { policy = button.dataset.policy; selectTrace(); }));
$('#retry-trace').addEventListener('click', selectTrace);
$('#replay').addEventListener('click', () => {
  if (timer) return stop();
  if (motion.matches) { tick = Math.min(lastStep(), tick+1); render(); return; }
  let count = 0;
  if (tick >= lastStep()-10) tick = 0;
  $('#replay').textContent = 'Stop replay';
  timer = setInterval(() => { tick++; count++; render(); if (count === 10 || tick === lastStep()) stop(); }, 450);
});
document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
motion.addEventListener('change', stop);
$('#theme').addEventListener('click', () => { const on = document.body.classList.toggle('dark'); $('#theme').setAttribute('aria-pressed', String(on)); });
$('#text-size').addEventListener('click', () => { const on = $('#text-size').getAttribute('aria-pressed') !== 'true'; document.documentElement.style.setProperty('--scale', on ? '1.25' : '1'); $('#text-size').setAttribute('aria-pressed', String(on)); });
$('#note-open').addEventListener('click', () => {
  $('#note-status').textContent = '';
  try { $('#note').value = localStorage.getItem(noteKey()) || ''; } catch { $('#note').value = ''; $('#note-status').textContent = 'Local storage is unavailable.'; }
  $('#note-dialog').showModal();
});
$('#save-note').addEventListener('click', event => {
  try { localStorage.setItem(noteKey(), $('#note').value); }
  catch { event.preventDefault(); $('#note-status').textContent = 'The note could not be saved locally. Copy it before closing.'; }
});
$('#export-review').addEventListener('click', () => {
  if (!cell()?.trace) return;
  let note = '';
  try { note = localStorage.getItem(noteKey()) || ''; } catch { /* Export remains usable without storage. */ }
  download(`frame-passage-${cell().id}-step-${tick+1}.json`, { cell: cell().cell, step: tick, counters: cell().steps[tick], trace_sha256: cell().trace_sha256, completion: { complete: cell().complete, committed_steps: cell().committed_steps, failure: cell().failure }, original_primary: null, note, scope: study.scope });
  $('#export-status').textContent = 'Review JSON prepared for download.';
});

function invalidateCheck() {
  localCheck = undefined;
  localInput = undefined;
  $('#check-status').textContent = 'Input changed. Run the check before exporting.';
  $('#check-numbers').replaceChildren();
  $('#export-check').disabled = true;
}
$('#trace-input').addEventListener('input', invalidateCheck);
$('#use-selected').addEventListener('click', () => { $('#trace-input').value = JSON.stringify(cell().trace, null, 2); invalidateCheck(); });
$('#use-failed-action').addEventListener('click', () => {
  if (!cell()?.failed_input) return;
  $('#trace-input').value = JSON.stringify(cell().failed_input,null,2);
  invalidateCheck();
  $('#check-status').textContent = 'The captured original failed action is loaded. Run the check to inspect its rate and fragments.';
  $('#check').scrollIntoView({ behavior: motion.matches ? 'instant' : 'smooth' });
});
$('#use-example').addEventListener('click', () => {
  const example = [];
  for (let step = 0; step < 2; step++) {
    const group = index => ({ index, length: 10, message_length: 8, encoded_frames: [index] });
    example.push({ step, action: { ABR: { cca_action: { rate: 10 }, frames_sent: [group(step)] } }, observation: { cca_observation: { a: 10*(step+1), s: 10*(step+1), lo: [{ t: 0, l: 0 }] }, frames_receiving: Array.from({ length: step+1 }, (_, index) => group(index)), frames_in_flight: [], frames_received: step+1 } });
  }
  $('#trace-input').value = JSON.stringify(example, null, 2);
  invalidateCheck();
  $('#check-status').textContent = 'Authored two-step accounting example loaded. This is a checker illustration, not a research outcome.';
});
$('#run-check').addEventListener('click', () => {
  invalidateCheck();
  try {
    localInput = $('#trace-input').value;
    if (localInput.trim().startsWith('{')) {
      localCheck = auditAction(localInput);
      $('#check-status').textContent = localCheck.balanced ? 'The declared rate matches the described fragments. Other feasibility and delivery checks remain outside this check.' : 'Accounting mismatch: the declared rate does not match the described fragments. This record is not cleared by this check.';
      numbers($('#check-numbers'), [['Declared rate',localCheck.rate],['Described fragment units',localCheck.fragmentUnits],['Rate minus fragments',localCheck.unaccountedUnits]]);
    } else {
      localCheck = auditTrace(localInput);
      $('#check-status').textContent = `${localCheck.steps} steps passed these accounting checks. This is not a synthesis, deadline or network-safety certificate.`;
      numbers($('#check-numbers'), [['Final decoded payload', localCheck.final.payload], ['Final decoded frames', localCheck.final.decoded], ['Final unresolved units', localCheck.final.unresolved]]);
    }
    $('#export-check').disabled = false;
  } catch (error) { localCheck = undefined; localInput = undefined; $('#check-status').textContent = error.message; }
});
$('#trace-file').addEventListener('change', async event => {
  invalidateCheck();
  const file = event.target.files?.[0];
  if (!file) return;
  if (file.size > 2097152) { $('#check-status').textContent = 'Use a JSON file of at most 2 MiB.'; return; }
  try { const text = await file.text(); if ($('#trace-file').files?.[0] !== file) return; $('#trace-input').value = text; invalidateCheck(); $('#check-status').textContent = 'File loaded locally. Run the check to inspect it.'; }
  catch { $('#check-status').textContent = 'The selected file could not be read.'; }
});
$('#export-check').addEventListener('click', async () => {
  if (!localCheck || localInput !== $('#trace-input').value) return;
  const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(localInput));
  const sha256 = [...new Uint8Array(hash)].map(byte => byte.toString(16).padStart(2, '0')).join('');
  download('frame-passage-local-check.json', { input_sha256: sha256, ...localCheck });
});
load();
