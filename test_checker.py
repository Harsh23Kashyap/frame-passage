import copy
import csv
import json
from pathlib import Path
import tempfile

from check_results import validate


def fixture():
    trace = []
    received = []
    belief = {key: 0 for key in ['min_c', 'max_c', 'min_b', 'max_b', 'min_q', 'max_q', 'min_if', 'max_if']}
    for index in range(100):
        frame = {'index': index, 'length': 10, 'message_length': 8, 'encoded_frames': [index]}
        received.append(frame)
        trace.append({'step': index, 'action': {'ABR': {'cca_action': {'rate': 10}, 'frames_sent': [frame]}},
                      'observation': {'cca_observation': {'a': 10*(index+1), 's': 10*(index+1), 'lo': [{'t': 0, 'l': 0}]},
                                      'frames_sent': [frame], 'frames_receiving': copy.deepcopy(received),
                                      'frames_in_flight': [], 'frames_received': index+1}, 'belief': belief})
    return trace


def write(folder, trace):
    (folder / 'native').mkdir(exist_ok=True)
    (folder / 'execution.json').write_text(json.dumps({'status': 'complete', 'exit_code': 0, 'cell': {}}))
    (folder / 'trace.json').write_text(json.dumps(trace))
    fields = ['r', 'a', 's', 'ld', 'min_c', 'max_c', 'min_b', 'max_b', 'min_q', 'max_q', 'min_if', 'max_if']
    with (folder / 'native/output.csv').open('w') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for index in range(100):
            writer.writerow({**dict.fromkeys(fields, 0), 'r': 10, 'a': 10*(index+1), 's': 10*(index+1)})


def main():
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        original = fixture()
        write(folder, original)
        result = validate(folder)
        assert result['final']['decoded_payload'] == 800
        assert result['final']['served_without_decoded_payload'] == 200
        faults = ['step', 'nonfinite', 'rate', 'service', 'unresolved', 'decoded', 'duplicate', 'csv', 'negative', 'partial']
        for fault in faults:
            trace = copy.deepcopy(original)
            if fault == 'step': trace[4]['step'] = 9
            if fault == 'nonfinite': trace[4]['belief']['min_c'] = float('nan')
            if fault == 'rate': trace[4]['action']['ABR']['cca_action']['rate'] = 9
            if fault == 'service': trace[4]['observation']['cca_observation']['s'] = 49
            if fault == 'unresolved': trace[4]['observation']['frames_in_flight'] = [{'length': 1, 'message_length': 1}]
            if fault == 'decoded': trace[4]['observation']['frames_received'] = 8
            if fault == 'duplicate': trace[4]['observation']['frames_receiving'][1]['index'] = 0
            if fault == 'negative': trace[4]['observation']['frames_receiving'][1]['message_length'] = -1
            if fault == 'partial': trace.pop()
            write(folder, trace)
            if fault == 'csv':
                path = folder / 'native/output.csv'
                path.write_text(path.read_text().replace('10,10,10,0', '11,10,10,0', 1))
            try:
                validate(folder)
            except (AssertionError, KeyError):
                continue
            raise AssertionError(f'Fault escaped: {fault}')
    print('Known payload/overhead fixture and 10 independent corruption checks passed.')


if __name__ == '__main__':
    main()
