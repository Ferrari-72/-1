from fractions import Fraction as Rat
from functools import lru_cache
from math import comb, lcm


def require(ok, message):
    if not ok:
        raise ValueError(message)


def simplex(inequalities):
    width = len(inequalities[0]) - 1
    outside = list(range(width))
    inside = list(range(width, width + len(inequalities)))
    scales = [lcm(*(entry.denominator for entry in row)) for row in inequalities]
    table = [[int(entry * scale) for entry in row] for row, scale in zip(inequalities, scales)]
    table.append([-1] + [0] * width)
    divisor = 1
    while min(table[-1][:-1]) < 0:
        column = min((pos for pos in range(width) if table[-1][pos] < 0), key=outside.__getitem__)
        choices = [(Rat(row[-1], row[column]), inside[pos], pos)
                   for pos, row in enumerate(table[:-1]) if row[column] > 0]
        require(choices, 'unbounded master: check discovery floor and initial support')
        leaving = min(choices)[2]
        pivot_row = table[leaving]
        pivot = pivot_row[column]
        for pos, row in enumerate(table):
            if pos != leaving:
                factor = row[column]
                table[pos] = [(pivot * old - factor * new) // divisor
                              for old, new in zip(row, pivot_row)]
                table[pos][column] = -factor
        pivot_row[column], divisor = divisor, pivot
        inside[leaving], outside[column] = outside[column], inside[leaving]
    point = [Rat(0)] * width
    weights = [Rat(0)] * len(inequalities)
    for label, row in zip(inside, table):
        if label < width:
            point[label] = Rat(row[-1], divisor)
    for label, value in zip(outside, table[-1]):
        if label >= width:
            weights[label - width] = Rat(value * scales[label - width], divisor)
    return point, weights


def master(rows, floor):
    inequalities = []
    for costs, hits in rows.values():
        bonuses = [] if floor is None else [hit - floor for hit in hits]
        inequalities.append([1, *(costs[-1] - cost for cost in costs[:-1]), *bonuses, costs[-1]])
    inequalities.append([0] + [1] * (len(costs) - 1) + [0] * len(bonuses) + [1])
    point, weights = simplex(inequalities)
    prior = point[1:len(costs)]
    prior.append(1 - sum(prior))
    mix = {row: weight for row, weight in zip(rows, weights) if weight}
    return point[0], mix, prior, point[len(costs):]


@lru_cache(None)
def cuts(groups, budget, width, limit):
    slopes = set(map(Rat, range(limit + 1)))
    slopes.update(Rat(width, size * (size + 1)) for size in range(1, groups))
    result = []
    for slope in sorted(slopes):
        if slope > limit:
            continue
        top, base = slope.as_integer_ratio()
        cap = min(size * top - (budget + 1) * base + width * base // size
                  for size in range(1, groups + 1))
        if cap >= 0:
            result.append((top, base, cap))
    return result


@lru_cache(None)
def local(size, budget, reads):
    hit = 1 - Rat(comb(size - reads, budget), comb(size, budget))
    extra = Rat((budget + 1 - reads) * comb(budget, reads), comb(size, reads)) if reads else Rat(0)
    return hit, extra


class Network:
    def __init__(self, sizes, budget, width, domain):
        self.sizes = tuple(sizes)
        self.groups = len(sizes)
        self.budget = budget
        self.width = width
        self.domain = domain
        require(domain in ('E', 'X') and budget >= 1 and width >= 1 and self.groups
                and min(sizes) > budget, 'invalid model')
        self.wide_x = domain == 'X' and width >= self.groups
        self.limit = min(width, budget + 1) if self.wide_x else width
        self.layers = []
        gaps = (0,) if self.wide_x else range(max(0, self.groups - width),
                                              min(self.groups, width // (budget + 1)) + 1)
        tests = cuts(self.groups, budget, width, self.limit) if domain == 'X' else [(0, 1, 0)]
        for zeros in gaps:
            for top, base, cap in tests:
                if zeros * top <= cap:
                    graph = self.build(zeros, top, base, cap)
                    if graph:
                        self.layers.append((zeros, graph))

    def build(self, zeros, top, base, cap):
        live = {(0, 0, 0)}
        graph = []
        for index, size in enumerate(self.sizes):
            arcs = []
            remaining = self.groups - index - 1
            for state in sorted(live):
                used, empty, debt = state
                start = max(1, self.budget + 1 - self.width) if zeros == 0 else 0
                for reads in range(start, min(size, self.limit, self.width - used) + 1):
                    gaps = empty + (reads == 0)
                    total = used + reads
                    load = debt + max(0, top - base * reads)
                    if not gaps <= zeros <= gaps + remaining or load > cap:
                        continue
                    if total + remaining - (zeros - gaps) <= self.width:
                        arcs.append((state, (total, gaps, load), reads))
            if not arcs:
                return None
            graph.append(arcs)
            live = {target for _, target, _ in arcs}
        return graph

    def features(self, row, discovery):
        zeros = row.count(0)
        common = sum(row) + zeros * (self.budget + 1)
        costs, hits = [], []
        for size, reads in zip(self.sizes, row):
            hit, extra = local(size, self.budget, reads)
            saving = hit if self.domain == 'E' else Rat(reads, size)
            costs.append(1 - hit if discovery else common + extra - zeros * self.budget * saving)
            hits.append(hit)
        if self.domain == 'X':
            costs.append(common)
        return costs, hits

    def shortest(self, prior, prices, discovery):
        best = None
        cache = {}
        for zeros, graph in self.layers:
            paths = {(0, 0, 0): (0, ())}
            for index, arcs in enumerate(graph):
                updated = {}
                size = self.sizes[index]
                for source, target, reads in arcs:
                    label = zeros, index, reads
                    if label not in cache:
                        hit, extra = local(size, self.budget, reads)
                        saving = hit if self.domain == 'E' else Rat(reads, size)
                        cost = 1 - hit if discovery else extra - zeros * self.budget * saving
                        cache[label] = prior[index] * cost - (prices[index] * hit if prices else 0)
                    distance, prefix = paths[source]
                    candidate = distance + cache[label], prefix + (reads,)
                    if target not in updated or candidate < updated[target]:
                        updated[target] = candidate
                paths = updated
            for (used, _, _), (distance, row) in paths.items():
                end = 0 if discovery else used + zeros * (self.budget + 1)
                candidate = distance + end, row
                if best is None or candidate < best:
                    best = candidate
        return best

    def solve(self, discovery=False, floor=None):
        require(not discovery or (self.domain == 'E' and floor is None), 'invalid discovery game')
        require(floor is None or self.domain == 'E', 'floor only supported for E')
        if not self.layers:
            return None
        if floor is not None:
            require(isinstance(floor, (int, Rat)), 'use an exact discovery floor')
            miss, seed, _, _ = self.solve(discovery=True)
            require(0 <= floor <= 1 - miss, 'infeasible discovery floor')
        else:
            seed = [self.shortest([Rat(1, self.groups)] * self.groups, [], discovery)[1]]
        rows = {row: self.features(row, discovery) for row in seed}
        while True:
            value, mix, prior, prices = master(rows, floor)
            distance, row = self.shortest(prior, prices, discovery)
            bound = distance + (floor * sum(prices) if prices else 0)
            if bound == value:
                return value, mix, prior, prices
            require(bound < value and row not in rows, 'inconsistent pricing')
            rows[row] = self.features(row, discovery)
