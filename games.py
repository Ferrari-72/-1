import csv
from collections import Counter
from fractions import Fraction as Rat
from pathlib import Path

from verification.recheck import certify, labeled
from verification.solver import Network


ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'verification'


def run():
    counts = Counter()
    seen = set()
    with (DATA / 'games.csv').open() as stream:
        for record in csv.DictReader(stream):
            sizes = tuple(map(int, record['sizes'].split(':')))
            budget, width = int(record['B']), int(record['W'])
            seen.add((sizes, budget, width))
            light, full, _ = labeled(sizes, budget, width)
            assert len(light) == int(record['E_rows']) and len(full) == int(record['X_rows'])
            level = Rat(record['P'])
            counts['narrow'] += width < len(sizes)
            counts['premium'] += Rat(record['CP']) > Rat(record['EE'])
            counts['half_premium'] += Rat(record['half']) > Rat(record['EE'])
            for domain, rows in (('E', light), ('X', full)):
                graph = Network(sizes, budget, width, domain)
                if not rows:
                    assert domain == 'X' and record['XX'] == 'inf' and graph.solve() is None
                    counts['infeasible'] += 1
                    continue
                tasks = [('miss', None), ('EE', None), ('half', level / 2), ('CP', level)]
                for key, floor in tasks if domain == 'E' else [('XX', None)]:
                    value, mix, prior, prices = graph.solve(discovery=key == 'miss', floor=floor)
                    expected = 1 - level if key == 'miss' else Rat(record[key])
                    certify(rows, (value, mix.items(), prior, prices), expected, floor, key == 'miss')
                    counts['finite'] += 1
                    counts['dual_rows'] += len(rows)
    assert len(seen) == 192 and counts == dict(narrow=112, premium=112, half_premium=30,
                                             infeasible=24, finite=936, dual_rows=87755)
    print('instances', len(seen), dict(counts))


if __name__ == '__main__':
    assert __debug__
    run()
