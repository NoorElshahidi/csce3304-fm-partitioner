"""Alternative 1: Kernighan-Lin (1970) on the clique graph.

  python3 experiments/kl.py [NETLIST] [--starts 10] [--seed 1]

Every net becomes clique edges (weight = number of shared nets, see clique.py).
KL works on pairs: in each pass it repeatedly swaps the unlocked pair (a in A, b in B)
with the largest gain D[a] + D[b] - 2 w(a, b), where D[x] = (edge weight to the other
side) - (edge weight to its own side), locks both, and updates D. Then it keeps the
prefix of swaps with the largest total gain (shortest on a tie) and repeats passes
until no prefix gains anything. Swaps keep both sides at exactly their start sizes.

The result is scored with run.cut, i.e. in cut nets, so it can be compared with FM.
Writes results/kl.csv.
"""
import argparse
import statistics
import time

import common
from clique import clique_graph, edge_cut
from common import run


def kl_pass(adj, part0, part1):
    """One KL pass. Returns the list of swaps [(a, b, gain)] in the order they were made."""
    side = {c: 0 for c in part0}
    side.update({c: 1 for c in part1})
    d = {c: sum(w if side[o] != side[c] else -w for o, w in adj[c].items()) for c in side}
    free_a, free_b = set(part0), set(part1)
    swaps = []
    while free_a and free_b:
        order_a = sorted(free_a, key=lambda c: (-d[c], c))
        order_b = sorted(free_b, key=lambda c: (-d[c], c))
        best = None
        for a in order_a:
            if best and d[a] + d[order_b[0]] < best[0]:
                break                      # no b can beat the best pair any more
            for b in order_b:
                if best and d[a] + d[b] < best[0]:
                    break
                g = d[a] + d[b] - 2 * adj[a].get(b, 0)
                if best is None or g > best[0] or (g == best[0] and (a, b) < best[1:]):
                    best = (g, a, b)
        g, a, b = best
        swaps.append((a, b, g))
        free_a.remove(a)
        free_b.remove(b)
        for x in free_a:
            d[x] += 2 * adj[x].get(a, 0) - 2 * adj[x].get(b, 0)
        for y in free_b:
            d[y] += 2 * adj[y].get(b, 0) - 2 * adj[y].get(a, 0)
    return swaps


def kl_partition(cells, adj, part0):
    """KL passes until no prefix of swaps lowers the edge cut. Returns PART0."""
    part0 = set(part0)
    while True:
        part1 = set(cells) - part0
        swaps = kl_pass(adj, part0, part1)
        total, best_total, keep = 0, 0, 0
        for i, (_, _, g) in enumerate(swaps, 1):
            total += g
            if total > best_total:
                best_total, keep = total, i
        if keep == 0:
            return part0
        for a, b, _ in swaps[:keep]:
            part0.remove(a)
            part0.add(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('netlist', nargs='?', help='netlist file (default: part40)')
    ap.add_argument('--starts', type=int, default=10)
    ap.add_argument('--seed', type=int, default=1)
    args = ap.parse_args()
    path = args.netlist or common.public('part40')
    cells, nets = common.load(path)
    adj = clique_graph(cells, nets)

    rows = []
    for seed in range(args.seed, args.seed + args.starts):
        t = time.perf_counter()
        part0 = kl_partition(cells, adj, common.random_start(cells, seed))
        rows.append((seed, edge_cut(adj, part0), run.cut(nets, part0), len(part0), time.perf_counter() - t))
    common.write_csv('kl.csv', ['seed', 'cut_edges', 'cut_nets', 'part0_size', 'seconds'],
                     [(s, e, c, p, f'{t:.4f}') for s, e, c, p, t in rows])
    cuts = [r[2] for r in rows]
    print(f'KL on {path.split("/")[-1]}, {args.starts} starts: cut nets best {min(cuts)}, '
          f'median {statistics.median(cuts)}, worst {max(cuts)}; '
          f'{sum(r[4] for r in rows) / len(rows):.3f} s per start')


if __name__ == '__main__':
    main()
