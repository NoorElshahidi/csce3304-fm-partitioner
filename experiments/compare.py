"""Compare partitioners on cut and run time as the netlist grows.

  python3 experiments/compare.py [--sizes 100 200 500 1000] [--starts 5] [--max-scan 500]

Methods (all start from the same seeded random balanced starts, and every result is
scored in cut nets with run.cut):
  random       the best of the random starts themselves (a baseline)
  fm           run.py's own pass (run.fm_pass + run.best_prefix), passes until no improvement
  fm-buckets   the same FM with incremental gains and gain buckets (fm_buckets.py)
  kl           Kernighan-Lin on the clique graph (kl.py)
  anneal       simulated annealing over single-cell moves (anneal.py)

Inputs: part12, part40, a 55-cell netlist with lopsided clusters (45 + 10), and generated
netlists of the given sizes with 2- to 6-pin nets. "fm" is skipped above --max-scan cells
because its full gain recompute grows about as n squared.

Writes results/compare.csv, compare_cut.png and compare_time.png (needs matplotlib).
"""
import argparse
import platform
import statistics
import time

import anneal
import common
import fm_buckets
import kl
from clique import clique_graph
from common import run
from report_runs import passes_until_stuck


def buckets_until_stuck(cells, nets, part0):
    part0 = set(part0)
    current = run.cut(nets, part0)
    while True:
        moves = fm_buckets.fm_pass(cells, nets, sorted(part0))
        keep = common.kept_prefix(current, moves)
        if keep == 0:
            return part0
        for cell, _ in moves[:keep]:
            part0 ^= {cell}
        current = moves[keep - 1][1]


def methods(cells, nets, include_scan):
    adj = None

    def kl_method(start, seed):
        nonlocal adj
        if adj is None:
            adj = clique_graph(cells, nets)
        return kl.kl_partition(cells, adj, start)

    found = [('random', lambda start, seed: set(start))]
    if include_scan:
        found.append(('fm', lambda start, seed: passes_until_stuck(cells, nets, start)[0]))
    found += [('fm-buckets', lambda start, seed: buckets_until_stuck(cells, nets, start)),
              ('kl', kl_method),
              ('anneal', lambda start, seed: anneal.anneal(cells, nets, start, seed))]
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sizes', type=int, nargs='+', default=[100, 200, 500, 1000])
    ap.add_argument('--starts', type=int, default=5)
    ap.add_argument('--max-scan', type=int, default=500)
    ap.add_argument('--seed', type=int, default=1)
    args = ap.parse_args()

    inputs = [('part12', common.public('part12')), ('part40', common.public('part40')),
              ('gen55-lopsided', common.generated(55, seed=4, pins=(2, 4), clusters=(45, 10)))]
    inputs += [(f'gen{n}', common.generated(n, seed=args.seed, pins=(2, 6))) for n in args.sizes]

    print(f'machine: {platform.machine()}, {platform.system()} {platform.release()}, '
          f'Python {platform.python_version()}; {args.starts} starts per method')
    rows = []
    for label, path in inputs:
        cells, nets = common.load(path)
        n = len(cells)
        low, high = 2 * n // 5, -(-3 * n // 5)
        starts = [common.random_start(cells, s) for s in range(args.seed, args.seed + args.starts)]
        line = []
        for name, method in methods(cells, nets, n <= args.max_scan):
            cuts, t = [], time.perf_counter()
            for seed, start in zip(range(args.seed, args.seed + args.starts), starts):
                part0 = method(start, seed)
                assert low <= len(part0) <= high and low <= n - len(part0) <= high, (name, label)
                cuts.append(run.cut(nets, part0))
            seconds = (time.perf_counter() - t) / args.starts
            rows.append((label, n, len(nets), name, min(cuts), statistics.median(cuts), max(cuts), f'{seconds:.4f}'))
            line.append(f'{name} {min(cuts)}/{statistics.median(cuts):g} ({seconds:.2f}s)')
        print(f'{label:>15} ({n} cells): ' + ', '.join(line))
    csv = common.write_csv('compare.csv', ['input', 'cells', 'nets', 'method', 'best_cut', 'median_cut',
                                           'worst_cut', 'seconds_per_start'], rows)
    print('(best/median cut nets, time per start)', csv)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    colours = {'random': '#999999', 'fm': '#d62728', 'fm-buckets': '#2f6fd0', 'kl': '#2ca02c', 'anneal': '#9467bd'}
    # fm and fm-buckets give identical cuts, so draw fm wider underneath and buckets dashed on top
    styles = {'fm': dict(linewidth=4, markersize=9), 'fm-buckets': dict(linestyle='--', marker='s')}
    generated = [r for r in rows if r[0].startswith('gen') and 'lopsided' not in r[0]]
    for what, col, ylabel, fname, log in (('cut', 5, 'median cut (nets)', 'compare_cut.png', False),
                                          ('time', 7, 'time per start (s)', 'compare_time.png', True)):
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        for name in colours:
            pts = [(r[1], float(r[col])) for r in generated if r[3] == name]
            if pts and not (what == 'time' and name == 'random'):
                style = dict(marker='o', linestyle='-')
                style.update(styles.get(name, {}))
                ax.plot(*zip(*pts), color=colours[name], label=name, **style)
        ax.set_xlabel('cells (generated netlists, 2 nets per cell, 2 to 6 pins)')
        ax.set_ylabel(ylabel)
        if log:
            ax.set_xscale('log')
            ax.set_yscale('log')
        ax.set_title(f'{"Cut" if what == "cut" else "Run time"} vs netlist size, {args.starts} random starts each')
        ax.grid(alpha=0.3, which='both')
        ax.legend()
        fig.tight_layout()
        fig.savefig(common.out(fname), dpi=160)
        print(common.out(fname))


if __name__ == '__main__':
    main()
