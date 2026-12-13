import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    for collection in ['first', 'fresh']:
        subprocess.run([sys.executable, 'collect.py', collection], cwd=ROOT, check=True)
        subprocess.run([sys.executable, 'check_results.py', collection], cwd=ROOT, check=True)
    cohort = json.loads((ROOT / 'cohort.json').read_text())
    agreement = {}
    for cell in cohort:
        paths = [ROOT / 'results' / collection / cell['id'] / 'trace.json' for collection in ['first', 'fresh']]
        agreement[cell['id']] = paths[0].read_bytes() == paths[1].read_bytes()
    reports = [json.loads((ROOT / 'results' / collection / 'CHECKED.json').read_text()) for collection in ['first', 'fresh']]
    frozen = json.loads((ROOT / 'FREEZE.json').read_text())
    unchanged = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
                 for name, expected in frozen['files'].items()}
    proof = {'all_cells_complete_both_runs': all(report['all_complete'] for report in reports),
             'traces_identical': agreement, 'frozen_files_unchanged': unchanged,
             'complete_reproduction': all(report['all_complete'] for report in reports) and all(agreement.values()) and all(unchanged.values())}
    (ROOT / 'REPRODUCTION.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    main()
