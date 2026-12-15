from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
from math import comb


def demand(condition, context):
    if not condition:
        raise ValueError(context)


@lru_cache(None)
def response(size, failures, reads):
    if size in (3, 5) and failures == 2:
        subsets = list(combinations(range(size), failures))
        counts = [sum(slot < reads for slot in bad) for bad in subsets]
        return tuple(Q(counts.count(number), len(subsets)) for number in range(min(reads, failures) + 1))
    return tuple(Q(comb(reads, number) * comb(size - reads, failures - number), comb(size, failures))
                 for number in range(min(reads, failures) + 1))


@lru_cache(None)
def column(size, budget, reads, empty, full):
    distribution = response(size, budget, reads)
    extra = Q(0)
    for failed, chance in enumerate(distribution):
        left = budget + 1 - failed
        extra += chance * (empty * (left if full or not failed else 1) + (reads == failed > 0) * left)
    return extra, 1 - distribution[0]


def feasible_x(row, budget, width):
    owed = {0: 0}
    for reads in row:
        for spent, missing in list(owed.items()):
            if spent + reads <= budget:
                owed[spent + reads] = max(missing + 1, owed.get(spent + reads, 0))
    return all(missing * (budget + 1 - spent) <= width for spent, missing in owed.items())


def payoffs(sizes, budget, row, full):
    total, zeros = sum(row), row.count(0)
    results = [column(size, budget, length, zeros, full) for size, length in zip(sizes, row)]
    costs = tuple(total + extra for extra, _ in results)
    if full:
        costs += (total + zeros * (budget + 1),)
    return costs, tuple(hit for _, hit in results)


def shrink(row, budget, width):
    reduced = [max(1, length) for length in row]
    while sum(reduced) > width:
        reduced[reduced.index(max(reduced))] -= 1
    return tuple(min(length, budget + 1) for length in reduced)


def labeled(sizes, budget, width):
    light, full = {}, {}
    changed = 0
    for bars in combinations(range(width + len(sizes)), len(sizes)):
        row = tuple(end - start - 1 for start, end in zip((-1,) + bars, bars))
        if any(length > size for length, size in zip(row, sizes)):
            continue
        empty = row.count(0)
        if empty * (budget + 1) > width:
            continue
        if any(empty + budget + 1 - length > width for length in row if 0 < length <= budget):
            continue
        light[row] = payoffs(sizes, budget, row, False)
        if feasible_x(row, budget, width):
            full[row] = payoffs(sizes, budget, row, True)
            if width >= len(sizes):
                reduced = shrink(row, budget, width)
                changed += reduced != row
                demand(feasible_x(reduced, budget, width), 'shrink legality')
                new_cost = payoffs(sizes, budget, reduced, True)[0]
                demand(all(new <= old for new, old in zip(new_cost, full[row][0])), 'shrink price')
    return light, full, changed


def certify(rows, entry, expected, floor=None, miss=False):
    raw, support, prior, prices = entry
    dual, penalty = list(map(Q, prior)), list(map(Q, prices))
    count = len(next(iter(rows.values()))[0])
    demand(len(dual) == count and min(dual) >= 0 and sum(dual) == 1, 'prior')
    demand(len(penalty) == (count if floor is not None else 0) and all(price >= 0 for price in penalty), 'prices')
    demand(Q(raw) == expected, 'objective')
    mix = [(tuple(row), Q(weight)) for row, weight in support]
    demand(sum(weight for _, weight in mix) == 1 and all(row in rows and weight > 0 for row, weight in mix), 'support')
    for index in range(count):
        if floor is not None or miss:
            hit = sum(weight * rows[row][1][index] for row, weight in mix)
            demand(hit >= (1 - expected if miss else floor), 'hit')
        if not miss:
            demand(sum(weight * rows[row][0][index] for row, weight in mix) <= expected, 'primal')
    for cost, hit in rows.values():
        payment = tuple(1 - value for value in hit) if miss else cost
        lower = sum(weight * value for weight, value in zip(dual, payment))
        lower += sum(price * (floor - value) for price, value in zip(penalty, hit))
        demand(lower >= expected, 'dual')
