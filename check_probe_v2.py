import csv
import hashlib
import json
from pathlib import Path

from check_results_v2 import validate, near, numeric_tree

ROOT = Path(__file__).resolve().parent


def check_prefix(trace):
    previous = previous_service = previous_loss = previous_decoded = 0
    for index,step in enumerate(trace):
        assert step['step'] == index
        numeric_tree(step)
        action, observation = step['action']['ABR'], step['observation']
        network = observation['cca_observation']
        a,s,loss = network['a'],network['s'],network['lo'][-1]['l']
        near(a-previous,action['cca_action']['rate'])
        near(sum(frame['length'] for frame in action['frames_sent']),action['cca_action']['rate'])
        near(sum(frame['length'] for frame in observation['frames_receiving']),s)
        near(sum(frame['length'] for frame in observation['frames_in_flight']),a-s-loss)
        assert s >= previous_service and loss >= previous_loss
        groups = observation['frames_receiving']
        assert len({group['index'] for group in groups}) == len(groups)
        decoded = [group for group in groups if group['length'] >= group['message_length']]
        count = sum(len(group['encoded_frames']) for group in decoded)
        assert count == observation['frames_received'] and count >= previous_decoded
        assert sum(group['message_length'] for group in decoded) <= s+1e-7
        assert all(group['length'] >= 0 and group['message_length'] >= 0 for group in groups + observation['frames_in_flight'])
        previous_service, previous_loss, previous_decoded = s, loss, count
        previous = a


def witness(inputs, trace):
    assert inputs and len(inputs) == len(trace)+1
    check_prefix(trace)
    last = inputs[-1]
    assert last['step'] == len(trace)
    assert last['before'] == trace[-1]['observation']
    action = last['action']['ABR']
    rate = action['cca_action']['rate']
    fragments = sum(frame['length'] for frame in action['frames_sent'])
    assert rate > fragments and fragments == 1
    return {'step':last['step'],'rate':rate,'fragment_units':fragments,'mismatch':rate-fragments}


def main():
    records = []
    replay = {}
    for capacity in [10,40]:
        for buffer in [5,40]:
            for variant in ['original','candidate']:
                identifier = f'c{capacity}-b{buffer}-{variant}'
                pair = []
                for collection in ['first','fresh']:
                    folder = ROOT/'probe-results'/collection/identifier
                    execution = json.loads((folder/'execution.json').read_text())
                    trace = json.loads((folder/'trace.json').read_text())
                    if execution['status'] == 'complete':
                        checked = validate(folder)
                        assert checked['complete']
                        pair.append({'id':identifier,'collection':collection,'complete':True,'checked':checked})
                    else:
                        assert execution['status'] == 'failed'
                        error_text = (folder/'stderr.log').read_text()
                        inputs = json.loads((folder/'inputs.json').read_text())
                        if variant == 'original':
                            assert 'assertion failed: cca_observation.get_a()' in error_text
                            baseline = ROOT/'results/first'/f'c{capacity}-b{buffer}-rate'/'trace.json'
                            assert (folder/'trace.json').read_bytes() == baseline.read_bytes()
                            pair.append({'id':identifier,'collection':collection,'complete':False,'witness':witness(inputs,trace)})
                        else:
                            check_prefix(trace)
                            panic = [line for line in error_text.splitlines() if 'panicked at' in line or line.strip() == 'denominator == 0']
                            assert panic, 'Failed candidate has no captured native panic'
                            pair.append({'id':identifier,'collection':collection,'complete':False,'committed_steps':len(trace),'captured_panic':panic,'witness':None})
                folders = [ROOT/'probe-results'/collection/identifier for collection in ['first','fresh']]
                equal = {name:(folders[0]/name).read_bytes()==(folders[1]/name).read_bytes() for name in ['trace.json','inputs.json','network.json']}
                csv_values = []
                for folder in folders:
                    paths=list((folder/'native').rglob('*.csv'));assert len(paths)==1
                    with paths[0].open() as handle:
                        csv_values.append([{key:value for key,value in row.items() if key!='time'} for row in csv.DictReader(handle)])
                equal['nontiming_csv']=csv_values[0]==csv_values[1]
                replay[identifier]=equal
                records.extend(pair)
    original_freeze=json.loads((ROOT/'FREEZE.json').read_text())
    original_unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected for name,expected in original_freeze['files'].items())
    binary_unchanged=hashlib.sha256((ROOT/'author-code-traced/minimax/target/release/abr').read_bytes()).hexdigest()==original_freeze['binary_sha256']
    proof={'records':records,'replay':replay,'all_replay_equal':all(all(value.values()) for value in replay.values()),'original_frozen_files_unchanged':original_unchanged,'original_binary_unchanged':binary_unchanged,
           'original_complete_cells':sum(record['complete'] for record in records if record['collection']=='first' and record['id'].endswith('-original')),
           'candidate_complete_cells':sum(record['complete'] for record in records if record['collection']=='first' and record['id'].endswith('-candidate')),
           'original_primary':None,'scope':'Registered bookkeeping diagnostic on four authored settings, not a new synthesis algorithm or original video benchmark.'}
    (ROOT/'PROBE_CHECKED_V2.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({key:value for key,value in proof.items() if key not in ['records','replay']}))


if __name__ == '__main__':
    main()
