"""Report item 1: the cut after every move of one FM pass, with the kept prefix marked.

  python3 experiments/report_moves.py [NETLIST] [--seed S]

Default netlist: part40. Writes results/r1_cut_per_move.csv and .png (needs matplotlib).
"""
import argparse

import common
from common import run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('netlist', nargs='?', help='netlist file (default: part40)')
    ap.add_argument('--seed', type=int, default=1, help='seed of the random balanced start')
    args = ap.parse_args()
    path = args.netlist or common.public('part40')
    cells, nets = common.load(path)

    start = common.random_start(cells, args.seed)
    moves = run.fm_pass(cells, nets, sorted(start))
    start_cut = run.cut(nets, start)
    keep = common.kept_prefix(start_cut, moves)
    cuts = [start_cut] + [c for _, c in moves]

    rows = [(0, '', start_cut)] + [(i, cell, c) for i, (cell, c) in enumerate(moves, 1)]
    csv = common.write_csv('r1_cut_per_move.csv', ['move', 'cell', 'cut'], rows)
    print(f'{path}: {len(cells)} cells, start cut {start_cut}, {len(moves)} moves')
    print(f'kept prefix: {keep} moves, cut {cuts[keep]}  ->  {csv}')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(range(len(cuts)), cuts, color='#2f6fd0', linewidth=1.8, label='cut after the move')
    ax.axvspan(0, keep, color='#2f6fd0', alpha=0.08, label=f'kept prefix ({keep} moves)')
    ax.plot([keep], [cuts[keep]], 'o', color='#d62728', markersize=8,
            label=f'best cut {cuts[keep]} after move {keep}')
    ax.set_xlabel('move number in the pass')
    ax.set_ylabel('cut (nets)')
    ax.set_title(f'One FM pass on {path.split("/")[-1]}: cut after every move (start seed {args.seed})')
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    png = common.out('r1_cut_per_move.png')
    fig.savefig(png, dpi=160)
    print(png)


if __name__ == '__main__':
    main()
