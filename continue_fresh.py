import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    amendment = json.loads((ROOT / 'AMENDMENT_01_FREEZE.json').read_text())
    for name, expected in amendment.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
    subprocess.run([sys.executable, 'check_results_v2.py', 'first'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, 'collect.py', 'fresh'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, 'check_results_v2.py', 'fresh'], cwd=ROOT, check=True)
    agreement = {}
    for cell in json.loads((ROOT / 'cohort.json').read_text()):
        folders = [ROOT / 'results' / name / cell['id'] for name in ['first', 'fresh']]
        executions = [json.loads((folder / 'execution.json').read_text()) for folder in folders]
        execution_equal = all(executions[0][key] == executions[1][key] for key in ['status', 'exit_code', 'trace_steps'])
        traces_equal = (folders[0]/'trace.json').read_bytes() == (folders[1]/'trace.json').read_bytes()
        csvs = []
        for folder in folders:
            paths = list((folder/'native').rglob('*.csv'))
            assert len(paths) == 1
            with paths[0].open() as handle:
                csvs.append([{key: value for key, value in row.items() if key != 'time'} for row in csv.DictReader(handle)])
        agreement[cell['id']] = {'execution_equal': execution_equal, 'trace_equal': traces_equal, 'nontiming_csv_equal': csvs[0] == csvs[1]}
    frozen = json.loads((ROOT/'FREEZE.json').read_text())['files']
    frozen_unchanged = all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected for name, expected in frozen.items())
    sealed_first = json.loads((ROOT/'qa/first-collection-seal.json').read_text())
    first_unchanged = all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected for name, expected in sealed_first.items())
    reports = [json.loads((ROOT/'results'/name/'CHECKED_V2.json').read_text()) for name in ['first', 'fresh']]
    replay = all(all(checks.values()) for checks in agreement.values())
    proof = {'cells': agreement, 'frozen_files_unchanged': frozen_unchanged,
             'first_collection_unchanged': first_unchanged, 'execution_replay_complete': replay,
             'all_cells_complete_both_runs': all(report['all_complete'] for report in reports),
             'complete_reproduction': replay and frozen_unchanged and first_unchanged and all(report['all_complete'] for report in reports),
             'primary': None if not all(report['all_complete'] for report in reports) else reports[0]['primary'],
             'qualification': 'Matching native failures are execution replay, not completion of the registered comparison. Queue CSV bounds are not independently cross-validated against JSON.'}
    (ROOT/'REPRODUCTION_V2.json').write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    main()
