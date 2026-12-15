import argparse
import csv
import ctypes
import ctypes.util
import hashlib
import io
from fractions import Fraction as Rat
from itertools import combinations
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load_z3():
    engine = ctypes.CDLL(ctypes.util.find_library('z3') or 'libz3.so.4')
    pointer = ctypes.c_void_p
    for name, inputs, result in [('Z3_mk_config', [], pointer), ('Z3_del_config', [pointer], None),
                                 ('Z3_mk_context', [pointer], pointer), ('Z3_del_context', [pointer], None),
                                 ('Z3_eval_smtlib2_string', [pointer, ctypes.c_char_p], ctypes.c_char_p)]:
        function = getattr(engine, name)
        function.argtypes, function.restype = inputs, result
    return engine


def solve(engine, lines):
    settings = engine.Z3_mk_config()
    context = engine.Z3_mk_context(settings)
    engine.Z3_del_config(settings)
    try:
        return engine.Z3_eval_smtlib2_string(context, '\n'.join(lines).encode()).decode().strip()
    finally:
        engine.Z3_del_context(context)


def query(size, scale, low, normal=True, rare=True):
    positions = range(6)
    width = [size - int(index < low) for index in positions]
    names = [f'prob{index}' for index in positions]
    lines = ['(set-option :timeout 20000)', '(set-logic QF_LIRA)']

    def require(expression):
        lines.append('(assert ' + expression + ')')

    for index, name in enumerate(names):
        lines.append(f'(declare-const {name} Real)')
        require(f'(> {name} 0)')
        if index not in (0, low):
            require(f'(>= {names[index - 1]} {name})')
    require(f"(= (+ {' '.join(names)}) 1)")
    lines.append(f"(define-fun mass () Real (+ {' '.join(names[:low])} 0.0))")
    slope = Rat(16, 30) + Rat(6 * (size - scale) + 1, 30 * scale) - Rat(2, 3 * size)
    bound = Rat(13, 30) / slope
    require(f'(<= (* {bound.denominator} mass) {bound.numerator})')
    if rare and low:
        eligible = names if scale > 1 else names[low:]
        for name in eligible:
            require(f'(<= (* {3 * scale} {name}) (- {scale} mass))')
        require('(or ' + ' '.join(f'(= (* {3 * scale} {name}) (- {scale} mass))'
                                 for name in eligible) + ')')
    counts = {}
    for length in (1, 2):
        for pattern in combinations(positions, length):
            number = 'occ' + ''.join(map(str, pattern))
            counts[pattern] = number
            lines.append(f'(declare-const {number} Int)')
            require(f'(>= {number} 0)')
            weighted = ' '.join(f'(* {width[index] - 1} {names[index]})' for index in pattern)
            require(f'(=> (> {number} 0) (= (* {4 * size} (+ {weighted} 0)) '
                    f'(* {size - 1} (- {size} (* 2 mass)))))')
            if normal:
                total = ' '.join(names[index] for index in pattern)
                require(f'(=> (> {number} 0) (<= (* {20 * scale} (+ {total} 0)) '
                        f'(+ {5 * scale} (* 3 mass))))')
    require(f"(= (+ {' '.join(counts.values())}) {4 * size})")
    for index in positions:
        active = ' '.join(name for pattern, name in counts.items() if index in pattern)
        require(f'(= (+ {active}) {width[index]})')
    return lines + ['(check-sat)']


def witness():
    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['support', 'label', 'failure', 'found', 'fee'])
    for tickets, labels, expected in [([2, 2, 1, 1, 2, 2, 2], [0, 1, 2, 2, -1, -1, -1],
                                       (Rat(9, 20), Rat(341, 18))),
                                      ([3, 1, 2, 2, 1, 3], [0, 1, 1, 2, 2, 3], (Rat(1, 2), Rat(20)))]:
        assert sum(tickets) == 12
        plans = []
        for index, label in enumerate(labels):
            if len(labels) == 7:
                blanks = range(3 * index, 3 * index + 3) if index < 4 else range(2 * index - 2, 2 * index)
                double = label
            else:
                blanks = range(3 * label, 3 * label + 3)
                double = index // 2
            plan = tuple(int(piece not in blanks) + int(double >= 0 and piece == 12 + double)
                         for piece in range(15))
            assert sum(plan) == 13
            plans.append(plan)
        assert len(set(plans)) == len(tickets)
        results = []
        for target in range(15):
            population = 3 if target < 12 else 5
            for pair in combinations(range(population), 2):
                hits = cost = 0
                for plan, amount in zip(plans, tickets):
                    options = list(combinations(range(population), plan[target]))
                    assert 30 % len(options) == 0
                    for tick in range(30):
                        selected = options[tick % len(options)]
                        bad = sum(location in pair for location in selected)
                        extra = plan.count(0) * (1 if bad else 3)
                        if bad and bad == len(selected):
                            extra += 3 - bad
                        assert extra <= 13
                        hits += amount * int(bad > 0)
                        cost += amount * (sum(plan) + extra)
                results.append((Rat(hits, 360), Rat(cost, 360)))
                writer.writerow([len(plans), target, ':'.join(map(str, pair)), *results[-1]])
        assert len(results) == 66
        assert (min(row[0] for row in results), max(row[1] for row in results)) == expected
    folder = ROOT / 'verification'
    assert output.getvalue().encode() == (folder / 'witness.csv').read_bytes()


def main(write):
    engine = load_z3()
    witness()
    for case in (query(3, 1, 0), query(3, 1, 3, normal=False), query(5, 3, 4, rare=False)):
        assert solve(engine, case) == 'sat'
    print('controls 3/3, labelled targets 132/132')
    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['y', 'a', 'low_rows', 'status'])
    for size in range(3, 10):
        for scale in range(1, size - 1):
            for low in range(1, 6):
                status = solve(engine, query(size, scale, low))
                assert status == 'unsat', (size, scale, low, status)
                writer.writerow([size - scale, scale, low, status])
    data = output.getvalue().encode()
    target = ROOT / 'exclusion.csv'
    if write:
        target.write_bytes(data)
    else:
        assert data == target.read_bytes()
    print('unsat 140/140', hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    main(parser.parse_args().write)
