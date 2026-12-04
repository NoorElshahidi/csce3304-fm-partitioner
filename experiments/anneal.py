"""Alternative 2: simulated annealing (Kirkpatrick, Gelatt and Vecchi, 1983) over single-cell moves.

  python3 experiments/anneal.py [NETLIST] [--starts 10] [--seed 1] [--alpha 0.95] [--moves 20]

State: a balanced partition. Move: pick a random cell whose move keeps both sides in
[floor(0.4 n), ceil(0.6 n)] and move it. Cost: cut nets (the same quantity FM minimises),
so the change in cost of a move is minus the cell's FM gain, computed from per-net side counts.
A move that raises the cut by d is accepted with probability exp(-d / T).
Schedule: T starts where a +1 move is accepted about 80% of the time, and is multiplied
by --alpha after --moves x n tries. Stops when T < 0.02 or after 25 temperatures in a row
without a new best. The best partition seen is returned.

Writes results/anneal.csv (per start) and results/anneal_schedule.csv (cut vs temperature, first start).
"""
import argparse
import math
import random
import statistics
import time

import common
from common import run


def anneal(cells, nets, part0, seed=0, alpha=0.95, moves_per_cell=20, trace=None):
    rng = random.Random(seed)
    n = len(cells)
    low, high = 2 * n // 5, -(-3 * n // 5)
    side = {c: 1 if c in part0 else 0 for c in cells}
    cell_nets = {c: [] for c in cells}
    count = {}
    for name, members in nets.items():
        count[name] = [0, 0]
        for c in members:
            cell_nets[c].append(name)
            count[name][side[c]] += 1
    size0 = sum(side.values())
    cut = sum(1 for k in count.values() if k[0] and k[1])
    best_cut, best_side = cut, dict(side)

    def gain(c):
        s = side[c]
        return sum((count[m][s] == 1) - (count[m][1 - s] == 0) for m in cell_nets[c])

    temperature = 1 / math.log(1 / 0.8)
    stale = 0
    while temperature > 0.02 and stale < 25:
        improved = False
        for _ in range(moves_per_cell * n):
            c = cells[rng.randrange(n)]
            new0 = size0 - 1 if side[c] else size0 + 1
            if not (low <= new0 <= high and low <= n - new0 <= high):
                continue
            delta = -gain(c)
            if delta <= 0 or rng.random() < math.exp(-delta / temperature):
                s = side[c]
                for m in cell_nets[c]:
                    count[m][s] -= 1
                    count[m][1 - s] += 1
                side[c] = 1 - s
                size0 = new0
                cut += delta
                if cut < best_cut:
                    best_cut, best_side, improved = cut, dict(side), True
        if trace is not None:
            trace.append((temperature, cut, best_cut))
        stale = 0 if improved else stale + 1
        temperature *= alpha
    return {c for c, s in best_side.items() if s}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('netlist', nargs='?', help='netlist file (default: part40)')
    ap.add_argument('--starts', type=int, default=10)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--alpha', type=float, default=0.95, help='cooling factor per temperature')
    ap.add_argument('--moves', type=int, default=20, help='tries per cell at each temperature')
    args = ap.parse_args()
    path = args.netlist or common.public('part40')
    cells, nets = common.load(path)

    rows, trace = [], []
    for seed in range(args.seed, args.seed + args.starts):
        t = time.perf_counter()
        part0 = anneal(cells, nets, common.random_start(cells, seed), seed, args.alpha, args.moves,
                       trace if seed == args.seed else None)
        rows.append((seed, run.cut(nets, part0), len(part0), time.perf_counter() - t))
    common.write_csv('anneal.csv', ['seed', 'cut_nets', 'part0_size', 'seconds'],
                     [(s, c, p, f'{t:.4f}') for s, c, p, t in rows])
    common.write_csv('anneal_schedule.csv', ['temperature', 'cut', 'best_cut'],
                     [(f'{t:.4f}', c, b) for t, c, b in trace])
    cuts = [r[1] for r in rows]
    print(f'Annealing on {path.split("/")[-1]}, {args.starts} starts: cut nets best {min(cuts)}, '
          f'median {statistics.median(cuts)}, worst {max(cuts)}; '
          f'{sum(r[3] for r in rows) / len(rows):.2f} s per start')


if __name__ == '__main__':
    main()
