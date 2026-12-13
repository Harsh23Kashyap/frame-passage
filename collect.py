import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('collection', choices=['first', 'fresh'])
    args = parser.parse_args()
    freeze = json.loads((ROOT / 'FREEZE.json').read_text())
    for name, expected in freeze['files'].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise SystemExit(f'Frozen file changed: {name}')
    binary = ROOT / 'author-code-traced/minimax/target/release/abr'
    if hashlib.sha256(binary.read_bytes()).hexdigest() != freeze['binary_sha256']:
        raise SystemExit('Native binary changed')
    destination = ROOT / 'results' / args.collection
    destination.mkdir(parents=True, exist_ok=False)
    cohort = json.loads((ROOT / 'cohort.json').read_text())
    for cell in cohort:
        folder = destination / cell['id']
        folder.mkdir()
        command = [str(binary), '--csv', '--out', str(folder / 'native'),
                   '--sim-c', str(cell['capacity']), '--sim-b', str(cell['buffer'])]
        if cell['policy'] == 'rate':
            command.append('--sim-max-rate')
        start = time.monotonic()
        with (folder / 'stdout.log').open('w') as out, (folder / 'stderr.log').open('w') as err:
            process = subprocess.Popen(command, stdout=out, stderr=err,
                                       env={**os.environ, 'RUST_LOG': 'info'})
            try:
                code = process.wait(timeout=900)
                status = 'complete' if code == 0 else 'failed'
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    code = process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    code = process.wait()
                status = 'timeout'
        trace = []
        for line in (folder / 'stderr.log').read_text().splitlines():
            if line.startswith('REVIEW_TRACE:'):
                trace.append(json.loads(line.removeprefix('REVIEW_TRACE:')))
        (folder / 'trace.json').write_text(json.dumps(trace, sort_keys=True, separators=(',', ':')) + '\n')
        execution = {'cell': cell, 'status': status, 'exit_code': code,
                     'elapsed_seconds': time.monotonic()-start, 'command': command,
                     'trace_steps': len(trace)}
        (folder / 'execution.json').write_text(json.dumps(execution, indent=2) + '\n')
        print(cell['id'], status, len(trace), flush=True)
    print('Collection terminal; no aggregate result computed by runner.', flush=True)


if __name__ == '__main__':
    main()
