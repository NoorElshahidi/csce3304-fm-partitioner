"""Report item 4: partition with every net replaced by clique edges, then count cut nets.

  python3 experiments/clique.py [NETLIST] [--starts 10] [--seed 1]

A k-pin net becomes k(k-1)/2 edges, one between every pair of its cells. Two cells
that share several nets get an edge weight equal to the number of shared nets.
The graph version of FM below minimises the total weight of cut edges, with the same
rules as the hypergraph pass (balance band, highest gain, ties by name, lock, keep
the shortest best prefix, passes until no improvement). Its result is then scored
with the real rule: run.cut counts cut nets.

Writes results/r4_clique.csv for part40, or results/r4_clique_<name>.csv for another netlist.
"""
import argparse
import os
import statistics

import common
from common import run
from report_runs import passes_until_stuck


def clique_graph(cells, nets):
    """cell -> {neighbour: weight}, weight = number of nets the two cells share."""
    adj = {cell: {} for cell in cells}
    for members in nets.values():
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                adj[a][b] = adj[a].get(b, 0) + 1
                adj[b][a] = adj[b].get(a, 0) + 1
    return adj


def edge_cut(adj, part0):
    """Total weight of edges with one end on each side (each edge counted once)."""
    return sum(w for a in adj for b, w in adj[a].items() if a < b and (a in part0) != (b in part0))


def graph_pass(cells, adj, part0):
    """One FM pass on the weighted graph. Returns [(cell, edge cut after the move)]."""
    n = len(cells)
    low, high = 2 * n // 5, -(-3 * n // 5)
    part0 = set(part0)
    # gain = weight to the other side minus weight to the own side
    gain = {c: sum(w if (b in part0) != (c in part0) else -w for b, w in adj[c].items()) for c in cells}
    unlocked = set(cells)
    current = edge_cut(adj, part0)
    moves = []
    while True:
        legal = [c for c in unlocked
                 if low <= (len(part0) - 1 if c in part0 else len(part0) + 1) <= high
                 and low <= n - (len(part0) - 1 if c in part0 else len(part0) + 1) <= high]
        if not legal:
            return moves
        best = min(legal, key=lambda c: (-gain[c], c))
        current -= gain[best]
        was_in_part0 = best in part0
        part0 ^= {best}
        unlocked.remove(best)
        for b, w in adj[best].items():
            # b's edge to best flips between "same side" and "other side"
            gain[b] += 2 * w if (b in part0) == was_in_part0 else -2 * w
        gain[best] = -gain[best]
        moves.append((best, current))


def graph_partition(cells, adj, part0):
    """Graph FM passes until the edge cut stops going down. Returns PART0."""
    part0 = set(part0)
    best_cut = edge_cut(adj, part0)
    while True:
        moves = graph_pass(cells, adj, part0)
        keep = common.kept_prefix(best_cut, moves)
        if keep == 0:
            return part0
        for cell, _ in moves[:keep]:
            part0 ^= {cell}
        best_cut = moves[keep - 1][1]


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
        start = common.random_start(cells, seed)
        graph_p0 = graph_partition(cells, adj, start)
        hyper_p0, _ = passes_until_stuck(cells, nets, start)
        rows.append((seed, edge_cut(adj, graph_p0), run.cut(nets, graph_p0),
                     edge_cut(adj, hyper_p0), run.cut(nets, hyper_p0)))
    name = 'r4_clique.csv'
    if args.netlist:
        name = f'r4_clique_{os.path.splitext(os.path.basename(path))[0]}.csv'
    common.write_csv(name,
                     ['seed', 'graph_fm_cut_edges', 'graph_fm_cut_nets', 'hyper_fm_cut_edges', 'hyper_fm_cut_nets'],
                     rows)

    sizes = [len(m) for m in nets.values()]
    print(f'{path.split("/")[-1]}: {len(nets)} nets -> {sum(k * (k - 1) // 2 for k in sizes)} clique edges '
          f'(net sizes {min(sizes)} to {max(sizes)})')
    print(f'{"seed":>4}  {"graph FM: edges, nets":>22}  {"hypergraph FM: edges, nets":>27}')
    for seed, ge, gn, he, hn in rows:
        print(f'{seed:>4}  {ge:>14}, {gn:>5}  {he:>19}, {hn:>5}')
    g_nets, h_nets = [r[2] for r in rows], [r[4] for r in rows]
    print(f'cut nets, best / median / worst: graph FM {min(g_nets)} / {statistics.median(g_nets)} / {max(g_nets)}, '
          f'hypergraph FM {min(h_nets)} / {statistics.median(h_nets)} / {max(h_nets)}')


if __name__ == '__main__':
    main()
