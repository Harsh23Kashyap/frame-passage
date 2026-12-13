import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent


def main():
    source = ROOT/'author-code-traced/minimax'
    target = ROOT/'author-code-diagnostic/minimax'
    if target.exists():
        raise SystemExit('Refusing to replace diagnostic workspace')
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('target','outputs','qa'))
    original = (source/'minimax/src/adaptive_bitrate.rs').read_text()
    anchor = '        ccs.make_move(best_cc_move.as_ref().unwrap());\n'
    assert original.count(anchor) == 1
    diagnostic = original.replace(anchor, '''        eprintln!("PROBE_INPUT:{}", serde_json::json!({
            "step": t, "action": best_cc_move,
            "before": ccs.history.back().unwrap()
        }));
''' + anchor)
    anchor = '        ccs.make_move(network_move.as_ref().unwrap());\n'
    assert diagnostic.count(anchor) == 1
    diagnostic = diagnostic.replace(anchor, '''        eprintln!("PROBE_NETWORK:{}", serde_json::json!({
            "step": t, "network_action": network_move
        }));
''' + anchor)
    rate = 'std::cmp::max(bb.min_c - bb.max_q, 1.into())'
    assert diagnostic.count(rate) == 1
    repaired = diagnostic.replace('        if self.sim_state == 0 {\n',
        '        if self.sim_state == 0 {\n            let probe_rate = '+rate+';\n')
    repaired = repaired.replace('rate: '+rate, 'rate: probe_rate')
    old = 'frames_sent: vec![FragmentedFrame {index, message_length: bb.min_c, length: 1.into(), encoded_frames: vec![index]}],'
    new = 'frames_sent: vec![FragmentedFrame {index, message_length: bb.min_c, length: probe_rate, encoded_frames: vec![index]}],'
    assert repaired.count(old) == 1
    repaired = repaired.replace(old, new)
    old = 'frames_in_backlog: vec![FragmentedFrame {index, message_length: bb.min_c, length: bb.min_c - 1, encoded_frames: vec![index]}]}))'
    new = 'frames_in_backlog: vec![FragmentedFrame {index, message_length: bb.min_c, length: bb.min_c - probe_rate, encoded_frames: vec![index]}]}))'
    assert repaired.count(old) == 1
    repaired = repaired.replace(old, new)
    package = target/'minimax'
    for name, content in [('probe_original',diagnostic),('probe_candidate',repaired)]:
        (package/'src'/f'{name}.rs').write_text(content)
        with (package/'Cargo.toml').open('a') as handle:
            handle.write(f'\n[[bin]]\nname = "{name}"\npath = "src/{name}.rs"\n')
    for name, before, after in [('diagnostic-logging',original,diagnostic),('candidate-probe',diagnostic,repaired)]:
        (ROOT/'qa'/f'{name}.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='before',tofile='after')))
    with (ROOT/'qa/probe-diagnostic-build.log').open('w') as log:
        subprocess.run(['cargo','build','--release','--locked','-p','minimax','--bin','probe_original','--bin','probe_candidate'],cwd=target,stdout=log,stderr=subprocess.STDOUT,check=True)
    proof = {'binaries':{name:hashlib.sha256((target/'target/release'/name).read_bytes()).hexdigest() for name in ['probe_original','probe_candidate']},
             'original_traced_binary_unchanged':hashlib.sha256((source/'target/release/abr').read_bytes()).hexdigest()==json.loads((ROOT/'FREEZE.json').read_text())['binary_sha256'],
             'source_patch_hashes':{name:hashlib.sha256((ROOT/'qa'/name).read_bytes()).hexdigest() for name in ['diagnostic-logging.patch','candidate-probe.patch']}}
    (ROOT/'qa/probe-diagnostic-build-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof))


if __name__ == '__main__':
    main()
