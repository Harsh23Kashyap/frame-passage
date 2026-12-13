"""Build a private, trace-only copy of the pinned upstream workspace."""
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent


def main():
    source = ROOT / 'author-code/minimax'
    target = ROOT / 'author-code-traced/minimax'
    if target.exists():
        raise SystemExit('Refusing to replace an existing traced workspace')
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('target', 'outputs', 'qa'))
    relative = Path('minimax/src/adaptive_bitrate.rs')
    original = (source / relative).read_text()
    anchor = '        let last_obs = ccs.history.back().unwrap();\n'
    if original.count(anchor) != 1:
        raise SystemExit('Unexpected upstream trace anchor')
    trace = '''        eprintln!("REVIEW_TRACE:{}", serde_json::json!({
            "step": t, "action": best_cc_move, "network_action": network_move,
            "observation": last_obs, "belief": bb
        }));
'''
    amended = original.replace(anchor, anchor + trace)
    (target / relative).write_text(amended)
    qa = ROOT / 'qa'
    (qa / 'trace-only.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), amended.splitlines(True),
        fromfile='upstream/adaptive_bitrate.rs', tofile='private/adaptive_bitrate.rs')))
    manifest = {}
    for path in sorted(source.rglob('*')):
        if not path.is_file() or any(part in {'target', 'outputs', 'qa'} for part in path.relative_to(source).parts):
            continue
        rel = path.relative_to(source)
        copied = target / rel
        if rel != relative and path.read_bytes() != copied.read_bytes():
            raise SystemExit(f'Unexpected source change: {rel}')
        manifest[str(rel)] = hashlib.sha256(path.read_bytes()).hexdigest()
    (qa / 'trace-source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    with (qa / 'traced-build.log').open('w') as log:
        subprocess.run(['cargo', 'build', '--release', '--locked', '-p', 'minimax', '--bin', 'abr'],
                       cwd=target, stdout=log, stderr=subprocess.STDOUT, check=True)
    binary = target / 'target/release/abr'
    proof = {'trace_patch': 'qa/trace-only.patch', 'unchanged_workspace_files': len(manifest)-1,
             'binary_sha256': hashlib.sha256(binary.read_bytes()).hexdigest(),
             'scope': 'One serialization statement added after the committed step; no control, model, horizon or policy changes.'}
    (qa / 'traced-build-proof.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(proof))


if __name__ == '__main__':
    main()
