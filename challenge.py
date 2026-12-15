from collections import Counter, defaultdict
from fractions import Fraction as Rat
from functools import cache
from itertools import combinations, product
from math import comb


def masks(locations, count):
    return [sum(1 << slot for slot in chosen) for chosen in combinations(locations, count)]


def completion(pieces, reads, reply, possible):
    total = 0
    for piece in pieces:
        if piece & reads & ~reply:
            continue
        fresh = [slot for slot in range(piece.bit_length()) if (1 << slot) & piece & ~reads]
        total += next(amount for amount in range(1, len(fresh) + 1)
                      if any(all(request & ~world for world in possible)
                             for request in masks(fresh, amount)))
    return total


def histories():
    stats = Counter()
    for budget, groups in product((1, 2), range(1, 4)):
        need = budget + 1
        for sizes in product((need, need + 1), repeat=groups):
            slots = [range(sum(sizes[:index]), sum(sizes[:index + 1])) for index in range(groups)]
            pieces = [sum(1 << slot for slot in block) for block in slots]
            attacks = [masks(block, budget) for block in slots]
            full = [world for count in range(need) for world in masks(range(sum(sizes)), count)]
            for row in product(*(range(size + 1) for size in sizes)):
                stats['plans'] += 1
                reads = sum(((1 << count) - 1) << block.start for block, count in zip(slots, row))
                skips = row.count(0)
                base = sum(row) + skips * need
                costs = []
                for concentrated, worlds in [(False, full), (True, sum(attacks, []))]:
                    buckets = defaultdict(list)
                    for world in worlds:
                        buckets[world & reads].append(world)
                    extra = {reply: completion(pieces, reads, reply, possible)
                             for reply, possible in buckets.items()}
                    stats['histories'] += len(extra)
                    if concentrated:
                        limit = max([skips * need] + [skips + need - count for count in row if 0 < count <= budget])
                    else:
                        limit = max([0] + [rank * (need - sum(sorted(row)[:rank]))
                                           for rank in range(1, groups + 1)])
                    assert max(extra.values()) == limit
                    columns = []
                    for size, count, targets in zip(sizes, row, attacks):
                        observed = Rat(sum(extra[world & reads] for world in targets), len(targets)) + sum(row)
                        detection = 1 - Rat(comb(size - count, budget), comb(size, budget))
                        surcharge = (need - count) * Rat(comb(budget, count), comb(size, count)) if count else 0
                        expected = base + surcharge - skips * budget * (detection if concentrated else Rat(count, size))
                        assert observed == expected
                        columns.append(observed)
                        stats['columns'] += 1
                    costs.append(columns)
                    if not concentrated:
                        grouped = defaultdict(list)
                        for world in worlds:
                            grouped[tuple((world & piece).bit_count() for piece in pieces)].append(extra[world & reads])
                        for failures, charges in grouped.items():
                            upper = base + sum(Rat(amount, budget) * (cost - base)
                                               for amount, cost in zip(failures, columns))
                            assert sum(row) + Rat(sum(charges), len(charges)) <= upper
                            stats['profile_bounds'] += 1
                    if budget == 1 and not concentrated:
                        single_limit = limit
                if budget == 1:
                    assert costs[0] == costs[1] and single_limit == limit
                stats['wrong_domain_detected'] += costs[0] != costs[1]
    assert stats == dict(plans=1218, histories=26308, columns=6984,
                         profile_bounds=9336, wrong_domain_detected=350)
    return stats


def capacities():
    stats = Counter()
    for budget in range(3, 65):
        half = (budget + 3) // 2
        target = Rat(half, 2) if budget in (3, 7) else Rat((3 * half + 1) // 2, 3)
        best = Rat(0)
        for groups in range(2, 13):
            for width in range(groups, max(groups, 2 * budget + 2) + 1):
                required = [max(rank, budget + 1 - width // rank) for rank in range(1, groups + 1)]
                minimum = max(bound + (groups - rank) * ((bound + rank - 1) // rank)
                              for rank, bound in enumerate(required, 1))
                def valid(total):
                    floor, rest = divmod(total, groups)
                    return all(rank * floor + max(0, rank + rest - groups) >= bound
                               for rank, bound in enumerate(required, 1))
                assert valid(minimum) and not valid(minimum - 1)
                stats['widths'] += 1
                predicted = (groups <= 3 and budget <= width <= budget + 1 - budget % 2
                             and (groups * half + 1) // 2 == groups * target <= width)
                if minimum > width:
                    assert not predicted
                    continue
                stats['feasible'] += 1
                ratio = Rat(minimum, groups * max(1, budget + 1 - width))
                assert ratio <= target and (ratio == target) == predicted
                best = max(best, ratio)
                stats['equalities'] += predicted
        assert best == target
        stats['wrong_rounding_detected'] += best != Rat((3 * half + 1) // 2, 3)
    assert stats == dict(widths=42979, feasible=16863, equalities=136, wrong_rounding_detected=2)
    return stats


@cache
def by_pair(size, count, skips):
    replies = [sum(slot < count for slot in pair) for pair in combinations(range(size), 2)]
    charges = [skips * (1 if bad else 3) + (3 - bad if bad == count > 0 else 0) for bad in replies]
    return Rat(sum(charges), len(charges)), Rat(len(replies) - replies.count(0), len(replies))


def histograms(positive, copies, remaining):
    if copies == 1:
        yield (positive,)
        return
    for amount in range(min(positive, remaining // (copies - 1)) + 1):
        for lower in histograms(positive - amount, copies - 1, remaining - amount * (copies - 1)):
            yield lower + (amount,)


def average(histogram, skips):
    totals = [by_pair(len(histogram) - 1, count, skips) for count in range(len(histogram))]
    return tuple(sum(amount * value for amount, value in zip(histogram, values)) / sum(histogram)
                 for values in zip(*totals))


def frontier():
    stats = Counter()
    for scale in range(1, 5):
        end = 7 * scale // 3
        boundary = 11 * scale - end - 1
        for offset in (2, boundary - 1, boundary, boundary + 2):
            normal, rare, width = 4 * (offset + scale), 3 * scale, 3 * offset + 7 * scale
            def standard(index):
                blanks = offset + index
                return (width + average((blanks, normal - blanks, 0, 0), blanks)[0],
                        width + average((0, rare - index, index, 0, 0, 0), blanks)[0])
            first, last = standard(0), standard(end)
            slope = (last[1] - first[1]) / end
            rise = (last[0] - first[0]) / end
            theta = Rat(5 * scale, 3 * offset + 8 * scale)
            middle = 2 - Rat(13, 6 * (3 * offset + 8 * scale))
            final = Rat(7, 3) - Rat(2, 3 * (offset + scale))
            assert (slope < 0) == (offset >= boundary) and slope != 0
            mix = rise / (rise - slope)
            early = (1 - mix) * first[0] + mix * first[1]
            anchor = (1 - theta) * first[0] + theta * first[1]
            right = standard(scale)[0] - final * scale
            tight = set()
            for index in range(end + 1):
                skips = offset + index
                for missing in range(min(rare, skips) + 1):
                    for counts in histograms(normal - skips + missing, 3, index):
                        normal_reads = sum(number * amount for number, amount in enumerate(counts, 1))
                        spare = width - normal_reads - rare + missing
                        ordinary = average((skips - missing,) + counts, skips)[0]
                        for other in histograms(rare - missing, 5, spare):
                            used = normal_reads + sum(number * amount for number, amount in enumerate(other, 1))
                            special, hit = average((missing,) + other, skips)
                            ordinary_cost, special_cost = used + ordinary, used + special
                            shifted = 10 * scale * (hit - Rat(2, 5))
                            if slope < 0:
                                assert (1 - mix) * ordinary_cost + mix * special_cost >= early
                            else:
                                assert special_cost >= first[1] + max(0, slope * shifted)
                            assert (1 - theta) * ordinary_cost + theta * special_cost >= anchor + middle * shifted
                            gap = ordinary_cost - final * shifted - right
                            assert gap >= 0
                            if not gap:
                                assert used == width and not missing and not any(counts[1:] + other[2:])
                                tight.add(index)
                                stats['tight'] += 1
                            stats['histograms'] += 1
                            stats['unused_width'] += used < width
                            stats['skipped_special'] += missing > 0
                            stats['ordinary_repeat'] += any(counts[1:])
                            stats['wrong_slope_detected'] += ordinary_cost < right + (final + Rat(1, 100)) * shifted
            assert tight == {scale - 1, scale}
            stats['families'] += 1
    assert stats == dict(families=16, histograms=59089, unused_width=36876, skipped_special=52917,
                         ordinary_repeat=46329, tight=32, wrong_slope_detected=40)
    return stats


def paired_examples():
    stats = Counter()
    for budget, groups, copies, width, expected in [(1, 6, 2, 4, (8, Rat(23, 3), Rat(23, 3))),
                                                   (2, 8, 6, 6, (12, 12, Rat(23, 2)))]:
        plans = list(combinations(range(groups), width))
        targets = list(combinations(range(copies), budget))
        values = []
        for piece in range(groups):
            for failed in targets:
                full = light = 0
                for plan, position in product(plans, range(copies)):
                    seen = int(piece in plan and position in failed)
                    skipped = groups - len(plan)
                    full_extra = (skipped + seen) * (budget + 1 - seen)
                    light_extra = skipped + budget if seen else skipped * (budget + 1)
                    assert max(full_extra, light_extra) <= width
                    full += width + full_extra
                    light += width + light_extra
                    stats['draws'] += 1
                values.append((Rat(full, len(plans) * copies), Rat(light, len(plans) * copies)))
                stats['fixed_attacks'] += 1
        assert len(set(values)) == 1
        assert (width + (groups - width) * (budget + 1), *values[0]) == expected
        assert Rat(expected[0], expected[2]) == Rat(24, 23)
    assert stats == dict(draws=20520, fixed_attacks=132)
    return stats


def split():
    stats = Counter()
    for budget in range(1, 9):
        for skipped in range(budget, budget + 5):
            width = skipped * (budget + 1)
            groups = width + skipped
            base = width + skipped * (budget + 1)
            for large in (budget + 1, budget + 2, 5 * groups):
                for number in sorted({1, groups // 2, groups - 1}):
                    small = budget + 1
                    cap = min(Rat(1, large), Rat(width, large * number + small * (groups - number)))
                    low, high = max(0, number - skipped), min(width, number)
                    intersection = Rat(width * large * number, large * number + small * (groups - number))
                    choices = [low, high] + ([intersection] if low <= intersection <= high else [])
                    values = []
                    for continuation in ((skipped + 1) * budget, skipped + budget):
                        def charge(taken, population, copies):
                            fraction = Rat(taken, population) * Rat(budget, copies)
                            return base * (1 - fraction) + (width + continuation) * fraction
                        values.append(min(max(charge(taken, number, large),
                                              charge(width - taken, groups - number, small)) for taken in choices))
                    full, light = values
                    assert base - full == budget * (skipped - budget) * cap
                    assert full - light == budget * skipped * (budget - 1) * cap
                    stats['cases'] += 1
                    stats['cap_binding'] += cap < Rat(width, large * number + small * (groups - number))
                    stats['score_only'] += base > full == light
                    stats['correctness_only'] += base == full > light
    assert stats == dict(cases=357, cap_binding=79, score_only=36, correctness_only=63)
    return stats


if __name__ == '__main__':
    assert __debug__
    for trial in (histories, capacities, frontier, split, paired_examples):
        print(trial.__name__, dict(trial()))
