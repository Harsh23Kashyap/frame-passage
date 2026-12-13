import csv
from pathlib import Path
import tempfile

import test_checker
from check_results_v2 import validate


def main():
    test_checker.validate = validate
    test_checker.main()
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        trace = test_checker.fixture()
        for step in trace:
            step['belief'].pop('min_q', None)
            step['belief'].pop('max_q', None)
        test_checker.write(folder, trace)
        assert validate(folder)['final']['decoded_payload'] == 800
        path = folder / 'native/output.csv'
        with path.open() as handle:
            reader = csv.DictReader(handle)
            fields, rows = reader.fieldnames, list(reader)
        rows[4]['min_q'], rows[4]['max_q'] = '2', '1'
        with path.open('w') as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        try:
            validate(folder)
        except AssertionError:
            pass
        else:
            raise AssertionError('Reversed queue bounds escaped')
    print('Native omitted-field schema accepted; reversed CSV queue bounds rejected.')


if __name__ == '__main__':
    main()
