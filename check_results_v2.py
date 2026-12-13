"""Check native accounting without importing the author implementation or collector."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def near(left, right, tolerance=1e-7):
    if not math.isfinite(left) or not math.isfinite(right) or abs(left-right) > tolerance:
        raise AssertionError(f'Accounting mismatch: {left} != {right}')


def numeric_tree(value):
    if isinstance(value, dict):
        for child in value.values():
            numeric_tree(child)
    elif isinstance(value, list):
        for child in value:
            numeric_tree(child)
    elif isinstance(value, (float, int)) and not math.isfinite(value):
        raise AssertionError('Nonfinite native trace')


def validate(folder):
    execution = json.loads((folder / 'execution.json').read_text())
    if execution['status'] != 'complete' or execution['exit_code'] != 0:
        return {'id': folder.name, 'complete': False, 'execution_status': execution['status']}
    trace = json.loads((folder / 'trace.json').read_text())
    assert len(trace) == 100
    csv_paths = list((folder / 'native').rglob('*.csv'))
    assert len(csv_paths) == 1
    with csv_paths[0].open() as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 100
    previous_a = previous_s = previous_l = previous_decoded = 0
    steps = []
    for index, (step, row) in enumerate(zip(trace, rows)):
        assert step['step'] == index
        numeric_tree(step)
        action = step['action']['ABR']
        observation = step['observation']
        network = observation['cca_observation']
        a, s, loss = network['a'], network['s'], network['lo'][-1]['l']
        assert a >= previous_a-1e-7 and s >= previous_s-1e-7 and loss >= previous_l-1e-7
        rate = action['cca_action']['rate']
        near(a-previous_a, rate)
        near(sum(frame['length'] for frame in action['frames_sent']), rate)
        assert observation['frames_sent'] == action['frames_sent']
        received = observation['frames_receiving']
        assert a-s-loss >= -1e-7
        for frame in received + observation['frames_in_flight'] + action['frames_sent']:
            assert frame['length'] >= 0 and frame['message_length'] >= 0
        near(sum(frame['length'] for frame in received), s)
        near(sum(frame['length'] for frame in observation['frames_in_flight']), a-s-loss)
        assert len({frame['index'] for frame in received}) == len(received)
        decoded = [frame for frame in received if frame['length'] >= frame['message_length']]
        count = sum(len(frame['encoded_frames']) for frame in decoded)
        assert observation['frames_received'] == count and count >= previous_decoded
        payload = sum(frame['message_length'] for frame in decoded)
        assert payload <= s+1e-7
        for key, value in {'r': rate, 'a': a, 's': s, 'ld': loss}.items():
            near(float(row[key]), value, .00501)
        for key in ['min_c', 'max_c', 'min_b', 'max_b', 'min_if', 'max_if']:
            near(float(row[key]), step['belief'][key], .00501)
        assert math.isfinite(float(row['min_q'])) and math.isfinite(float(row['max_q']))
        assert float(row['min_q']) <= float(row['max_q'])
        steps.append({'step': index, 'decoded_payload': payload, 'decoded_frames': count,
                      'sent': a, 'served': s, 'observed_loss': loss, 'unresolved': a-s-loss,
                      'served_without_decoded_payload': s-payload, 'rate': rate,
                      'belief': step['belief']})
        previous_a, previous_s, previous_l, previous_decoded = a, s, loss, count
    return {'id': folder.name, 'complete': True, 'cell': execution['cell'],
            'trace_sha256': hashlib.sha256((folder / 'trace.json').read_bytes()).hexdigest(),
            'final': steps[-1], 'steps': steps}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('collection', choices=['first', 'fresh'])
    args = parser.parse_args()
    cohort = json.loads((ROOT / 'cohort.json').read_text())
    checked = [validate(ROOT / 'results' / args.collection / cell['id']) for cell in cohort]
    complete = all(cell['complete'] for cell in checked)
    report = {'collection': args.collection, 'all_complete': complete, 'cells': checked,
              'primary': None, 'scope': 'Four deterministic authored network settings; native normalized decoded payload, not video quality.'}
    if complete:
        by_id = {cell['id']: cell for cell in checked}
        differences = []
        for capacity in [10, 40]:
            for buffer in [5, 40]:
                prefix = f'c{capacity}-b{buffer}'
                difference = by_id[prefix+'-minimax']['final']['decoded_payload']-by_id[prefix+'-rate']['final']['decoded_payload']
                differences.append({'capacity': capacity, 'buffer': buffer, 'minimax_minus_rate_payload': difference})
        report['primary'] = {'paired_cells': differences, 'mean_difference': sum(cell['minimax_minus_rate_payload'] for cell in differences)/4}
    path = ROOT / 'results' / args.collection / 'CHECKED_V2.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'all_complete': complete, 'cells': len(checked), 'primary': report['primary']}))


if __name__ == '__main__':
    main()
