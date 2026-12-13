import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent


def main():
    freeze = json.loads((ROOT/'AMENDMENT_02_FREEZE.json').read_text())
    for name, expected in freeze['files'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected
    for collection in ['first','fresh']:
        destination = ROOT/'probe-results'/collection
        destination.mkdir(parents=True,exist_ok=False)
        for capacity in [10,40]:
            for buffer in [5,40]:
                for variant in ['original','candidate']:
                    identifier = f'c{capacity}-b{buffer}-{variant}'
                    folder = destination/identifier
                    folder.mkdir()
                    binary = ROOT/'author-code-diagnostic/minimax/target/release'/f'probe_{variant}'
                    assert hashlib.sha256(binary.read_bytes()).hexdigest() == freeze['binaries'][f'probe_{variant}']
                    command = [str(binary),'--csv','--out',str(folder/'native'),'--sim-c',str(capacity),'--sim-b',str(buffer),'--sim-max-rate']
                    start = time.monotonic()
                    with (folder/'stdout.log').open('w') as out,(folder/'stderr.log').open('w') as err:
                        process = subprocess.Popen(command,stdout=out,stderr=err,env={**os.environ,'RUST_LOG':'info'})
                        try:
                            code = process.wait(timeout=60)
                            status = 'complete' if code == 0 else 'failed'
                        except subprocess.TimeoutExpired:
                            process.terminate()
                            try: code = process.wait(timeout=5)
                            except subprocess.TimeoutExpired: process.kill();code=process.wait()
                            status = 'timeout'
                    streams = {'trace':'REVIEW_TRACE:','inputs':'PROBE_INPUT:','network':'PROBE_NETWORK:'}
                    for name,prefix in streams.items():
                        values = [json.loads(line[len(prefix):]) for line in (folder/'stderr.log').read_text().splitlines() if line.startswith(prefix)]
                        (folder/f'{name}.json').write_text(json.dumps(values,sort_keys=True,separators=(',',':'))+'\n')
                    execution = {'id':identifier,'cell':{'capacity':capacity,'buffer':buffer,'policy':variant},'status':status,'exit_code':code,'elapsed_seconds':time.monotonic()-start,'command':command}
                    (folder/'execution.json').write_text(json.dumps(execution,indent=2)+'\n')
                    print(collection,identifier,status,flush=True)
    print('Diagnostic collections terminal. No aggregate outcome computed by collector.',flush=True)


if __name__ == '__main__':
    main()
