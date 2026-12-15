import io
from fractions import Fraction as Rat
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plot
from matplotlib.patches import Rectangle
from PIL import Image


ROOT = Path(__file__).resolve().parent
BLUE, RUST, INK, GRAY, PALE = '#14657a', '#b04b22', '#142d3e', '#516575', '#e7edf1'
plot.rcParams.update({'font.size': 10, 'text.color': INK, 'axes.labelcolor': INK,
                      'axes.edgecolor': GRAY, 'xtick.color': GRAY, 'ytick.color': GRAY,
                      'axes.spines.top': False, 'axes.spines.right': False,
                      'axes.titleweight': 'bold', 'axes.titlesize': 11, 'axes.titlelocation': 'left'})


def finish(figure, name):
    memory = io.BytesIO()
    figure.savefig(memory, format='png', dpi=240, bbox_inches='tight', pad_inches=0.055)
    Image.open(memory).convert('RGB').save(ROOT / (name + '.png'))
    plot.close(figure)


def history():
    figure, axis = plot.subplots(figsize=(8, 1.95))
    axis.set(xlim=(-0.5, 12), ylim=(-0.4, 3.7))
    axis.axis('off')
    axis.text(0, 3.2, 'Batch 1   /   6 reads', weight='bold')
    axis.text(6.55, 3.2, 'Batch 2   /   minimum new reads', weight='bold')
    for index, letter in enumerate(['F', 'S', 'S', 'S', 'S', 'S', '–', '–']):
        color = RUST if not index else BLUE if index < 6 else GRAY
        position = index * 0.72
        axis.add_patch(Rectangle((position, 1.55), 0.63, 0.9, facecolor=color if index < 6 else PALE))
        axis.text(position + 0.315, 2, letter, ha='center', va='center', weight='bold',
                  color='white' if index < 6 else INK)
        axis.text(position + 0.315, 1.08, str(index + 1), fontsize=8, ha='center')
    axis.text(0, 0, 'Unfinished pieces: 1, 7, 8', color=GRAY)
    axis.plot([6, 6], [0, 3.4], color=PALE, linewidth=2)
    for height, title, formula, color in [(2.1, 'Full domain X', '2 + 2 + 2 = 6', BLUE),
                                           (1.02, 'Concentrated E', '2 + 1 + 1 = 4', RUST)]:
        axis.text(6.55, height, title, color=color, weight='bold', va='center')
        axis.text(11.95, height, formula, ha='right', va='center')
    axis.text(6.55, 0, 'F = failure    S = success    – = not read', color=GRAY, fontsize=9)
    finish(figure, 'history')


def prices():
    figure, axes = plot.subplots(1, 2, figsize=(8.4, 2.85), gridspec_kw={'width_ratios': [1.15, 1]})
    budgets = list(range(1, 17))
    narrow, overall = [], []
    for budget in budgets:
        copies = budget + 1
        limit = Rat(2 * copies * (copies + 1), 2 * copies * (copies + 1) - budget ** 2)
        half = (budget + 3) // 2
        final = limit if budget <= 2 else Rat(half, 2) if budget in (3, 7) else Rat((3 * half + 1) // 2, 3)
        narrow.append(float(limit))
        overall.append(float(final))
    assert overall[:8] == [12/11, 6/5, 3/2, 5/3, 2, 2, 5/2, 8/3]
    axes[0].plot(budgets, overall, 'o-', markersize=5, color=BLUE, label='All feasible instances')
    axes[0].plot(budgets, narrow, 's--', markersize=4, markerfacecolor='white', color=RUST, label='Width below piece count')
    axes[0].set(xlabel='Failure budget B', ylabel='Supremum of XX / EE', xticks=[1, 4, 7, 10, 13, 16])
    axes[0].legend(frameon=False, fontsize=8.7, loc='upper left')
    axes[0].set_title('A    Cost of the restriction')
    for budget, color, marker in [(1, RUST, 's'), (2, BLUE, 'o')]:
        copies = budget + 1
        skips = [2**index for index in range(1, 9)]
        gap = Rat(budget ** 2, 2 * copies * (copies + 1))
        axes[1].plot(skips, [float(1 / (1 - gap * Rat(skip - 1, skip))) for skip in skips],
                     marker + '-', color=color, markersize=4, label=f'B = {budget}')
        axes[1].axhline(float(1 / (1 - gap)), color=color, linestyle=':', linewidth=1.3)
    axes[1].set_xscale('log', base=2)
    axes[1].set_xticks([2, 8, 32, 128], labels=['2', '8', '32', '128'])
    axes[1].set(xlabel='Skipped pieces y', ylabel='XX / EE', ylim=(1.03, 1.215))
    axes[1].set_title('B    Finite instances, W = (B + 1)y')
    axes[1].legend(frameon=False, fontsize=9, loc='center right')
    for axis in axes:
        axis.grid(axis='y', alpha=0.2)
    figure.tight_layout(w_pad=1.5)
    finish(figure, 'prices')


def curve(offset):
    def column(index):
        empty = offset + index
        base = 3 * offset + 7 + 3 * empty
        normal = base - Rat((empty - 1) * (3 * offset + 4 - index), 3 * (offset + 1))
        rare = base - Rat(8 * (empty - 1), 10) - Rat(index * (6 * empty + 7), 30)
        return normal, rare

    points = []
    for start, stop in ((0, 2), (0, 1)):
        left, right = column(start), column(stop)
        diff = left[1] - left[0]
        weight = diff / (diff + right[0] - right[1])
        points.append((Rat(2, 5) + weight * stop / 10, left[0] + weight * (right[0] - left[0])))
    points.append((Rat(1, 2), column(1)[0]))
    if column(0)[1] < column(2)[1]:
        points.insert(0, (Rat(2, 5), column(0)[1]))
    points.insert(0, (Rat(39, 100), points[0][1]))
    return points


def frontiers():
    figure, axes = plot.subplots(1, 2, figsize=(8.4, 2.85))
    for axis, offset, title in zip(axes, (2, 8), ('A    Four segments   /   y = 2', 'B    Three segments   /   y = 8')):
        knots = curve(offset)
        if offset == 2:
            assert knots[2][0] == Rat(204, 475) and knots[3][0] == Rat(148, 335)
        for number, (left, right) in enumerate(zip(knots, knots[1:])):
            color = BLUE if number % 2 == 0 else RUST
            axis.plot([float(left[0]), float(right[0])], [float(left[1]), float(right[1])],
                      'o-', linewidth=2.3, markersize=4.5, color=color)
        axis.set_title(title)
        axis.set(xlabel='Minimum detection probability p', xlim=(0.387, 0.503),
                 xticks=[0.39, 0.42, 0.45, 0.48, 0.50])
        axis.grid(axis='y', alpha=0.22)
        axis.set_ylabel('Worst expected reads')
        axis.ticklabel_format(axis='y', style='plain', useOffset=False)
        axis.margins(y=0.14)
    figure.tight_layout(w_pad=1.5)
    finish(figure, 'frontier')


def assignments():
    figure, axes = plot.subplots(1, 2, figsize=(8.45, 2.4))
    for count, axis in zip((7, 6), axes):
        weights = [2, 2, 1, 1, 2, 2, 2] if count == 7 else [3, 1, 2, 2, 1, 3]
        empty = [(0, 3), (3, 6), (6, 9), (9, 12), (6, 8), (8, 10), (10, 12)] if count == 7 else [
            (3 * group, 3 * group + 3) for group in (0, 1, 1, 2, 2, 3)]
        double = [12, 13, 14, 14, -1, -1, -1] if count == 7 else [12, 12, 13, 13, 14, 14]
        for index, weight in enumerate(weights):
            for label in range(15):
                color = BLUE if empty[index][0] <= label < empty[index][1] else RUST if double[index] == label else PALE
                axis.add_patch(Rectangle((label, index), 0.91, 0.88, facecolor=color))
            axis.text(15.6, index + 0.45, f'{weight}/12', va='center', fontsize=9)
        axis.set(xlim=(-0.1, 17.8), ylim=(7.25, -1.3))
        axis.axis('off')
        axis.text(5.8, -0.35, 'Ordinary', ha='center', fontsize=9)
        axis.text(13.45, -0.35, 'Special', ha='center', fontsize=9)
        axis.text(15.4, -0.35, 'Mass', fontsize=9)
        axis.set_title('A    p = 9/20   /   seven plans' if count == 7 else 'B    p = 1/2   /   six plans')
    figure.tight_layout(w_pad=1.3)
    finish(figure, 'assignments')


if __name__ == '__main__':
    history()
    prices()
    frontiers()
    assignments()
