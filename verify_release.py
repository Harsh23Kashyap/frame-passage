"""Verify the failure-investigation publication against its native sources."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    original=json.loads((ROOT/'REPRODUCTION_V2.json').read_text())
    assert original['execution_replay_complete'] and not original['complete_reproduction'] and original['primary'] is None
    assert original['frozen_files_unchanged'] and original['first_collection_unchanged']
    probe=json.loads((ROOT/'PROBE_CHECKED_V2.json').read_text())
    assert probe['all_replay_equal'] and probe['original_complete_cells']==0 and probe['candidate_complete_cells']==2
    for manifest in ['FREEZE.json','AMENDMENT_01_FREEZE.json','AMENDMENT_02_FREEZE.json','qa/probe-scientific-seal.json']:
        data=json.loads((ROOT/manifest).read_text())
        hashes=data.get('files',data)
        for name,expected in hashes.items():
            assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,(manifest,name)
    study=json.loads((ROOT/'website/study.json').read_text())
    assert study['mode']=='probe-diagnostic' and study['original_primary'] is None
    assert len(study['cells'])==12 and len({cell['id'] for cell in study['cells']})==12
    total=0
    for cell in study['cells']:
        policy=cell['cell']['policy']
        assert cell['id']==f"c{cell['cell']['capacity']}-b{cell['cell']['buffer']}-{policy}"
        source=ROOT/('probe-results/first' if policy=='candidate' else 'results/first')/cell['id']/'trace.json'
        served=ROOT/'website'/cell['trace_url']
        assert source.read_bytes()==served.read_bytes()
        assert hashlib.sha256(served.read_bytes()).hexdigest()==cell['trace_sha256']
        trace=json.loads(source.read_text())
        assert len(trace)==cell['committed_steps']==len(cell['steps'])
        assert cell['complete']==(len(trace)==100)
        for index,(raw,step) in enumerate(zip(trace,cell['steps'])):
            observation=raw['observation'];network=observation['cca_observation']
            decoded=[group for group in observation['frames_receiving'] if group['length']>=group['message_length']]
            expected={'step':index,'decoded_payload':sum(group['message_length'] for group in decoded),
                      'decoded_frames':sum(len(group['encoded_frames']) for group in decoded),'sent':network['a'],'served':network['s'],
                      'observed_loss':network['lo'][-1]['l'],'unresolved':network['a']-network['s']-network['lo'][-1]['l'],'belief':raw['belief']}
            assert step==expected,(cell['id'],index)
        if cell['witness']:
            witness=cell['witness'];action=cell['failed_input']['action']['ABR']
            assert witness['rate']==action['cca_action']['rate']
            assert witness['fragment_units']==sum(frame['length'] for frame in action['frames_sent'])
            assert witness['mismatch']==witness['rate']-witness['fragment_units']
        total+=len(trace)
    assert total==754==study['total_saved_steps']
    print('All12nativecasefiles/754step projections and four action witnesses match; original primary remains undefined; seals unchanged.')


if __name__=='__main__':
    main()
