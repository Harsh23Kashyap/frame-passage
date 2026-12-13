import copy

from check_probe import witness
from test_checker import fixture


def main():
    trace = fixture()[:1]
    action = {'ABR':{'cca_action':{'rate':5},'frames_sent':[{'length':1}]}}
    inputs = [{'step':0},{'step':1,'before':copy.deepcopy(trace[-1]['observation']),'action':action}]
    assert witness(inputs,trace)['mismatch'] == 4
    for mutation in ['before','rate','prefix']:
        altered_inputs,altered_trace=copy.deepcopy(inputs),copy.deepcopy(trace)
        if mutation == 'before':altered_inputs[-1]['before']['frames_received']=9
        if mutation == 'rate':altered_inputs[-1]['action']['ABR']['cca_action']['rate']=1
        if mutation == 'prefix':altered_trace[0]['observation']['cca_observation']['a']=9
        try:witness(altered_inputs,altered_trace)
        except AssertionError:continue
        raise AssertionError(f'Witness corruption escaped: {mutation}')
    print('Known four-unit witness and three witness-corruption checks passed.')


if __name__=='__main__':
    main()
