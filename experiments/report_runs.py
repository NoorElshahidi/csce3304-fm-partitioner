"""Report items 2 and 3 on one netlist (default part40).

  python3 experiments/report_runs.py [NETLIST] [--starts 10] [--seed 1]

Item 2: from one random balanced start, run FM passes (run.fm_pass + run.best_prefix)
until a pass no longer lowers the cut, and list the cut after each pass.
Item 3: repeat that from --starts different random starts and report the best, median
and worst final cut and the run time.

Writes results/r2_cut_per_pass.csv and results/r3_starts.csv.
"""
import argparse
import statistics
import time

import common
from common import run


def passes_until_stuck(cells, nets, part0):
    """Run passes from part0 until the cut stops going down. Returns (part0, [cut after each pass])."""
    part0 = set(part0)
    cuts = [run.cut(nets, part0)]
    while True:
        moves = run.fm_pass(cells, nets, sorted(part0))
        new = run.best_prefix(nets, sorted(part0), moves)
        new_cut = run.cut(nets, new)
        if new_cut >= cuts[-1]:
            return part0, cuts
        part0 = new
        cuts.append(new_cut)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('netlist', nargs='?', help='netlist file (default: part40)')
    ap.add_argument('--starts', type=int, default=10, help='number of random starts (default: 10)')
    ap.add_argument('--seed', type=int, default=1, help='seed of the first start; the others follow it')
    args = ap.parse_args()
    path = args.netlist or common.public('part40')
    cells, nets = common.load(path)
    name = path.split('/')[-1]

    # item 2: one run
    _, cuts = passes_until_stuck(cells, nets, common.random_start(cells, args.seed))
    common.write_csv('r2_cut_per_pass.csv', ['pass', 'cut'], enumerate(cuts))
    print(f'Item 2, {name}, start seed {args.seed}:')
    for i, c in enumerate(cuts):
        print(f'  {"start" if i == 0 else f"after pass {i}"}: cut {c}')
    print(f'  (one more pass gave no improvement, so the run stops after {len(cuts) - 1} passes)')

    # item 3: many starts
    rows = []
    for seed in range(args.seed, args.seed + args.starts):
        t = time.perf_counter()
        _, run_cuts = passes_until_stuck(cells, nets, common.random_start(cells, seed))
        rows.append((seed, run_cuts[0], run_cuts[-1], len(run_cuts) - 1, time.perf_counter() - t))
    common.write_csv('r3_starts.csv', ['seed', 'start_cut', 'final_cut', 'passes', 'seconds'],
                     [(s, a, b, p, f'{t:.4f}') for s, a, b, p, t in rows])
    finals = [r[2] for r in rows]
    total = sum(r[4] for r in rows)
    print(f'\nItem 3, {name}, {args.starts} random balanced starts (seeds {args.seed}-{args.seed + args.starts - 1}):')
    print(f'  best {min(finals)}, median {statistics.median(finals)}, worst {max(finals)}')
    print(f'  time: {total:.2f} s in total, {total / len(rows):.3f} s per start on average')


if __name__ == '__main__':
    main()
