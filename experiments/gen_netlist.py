"""Write a random netlist in the project's input format.

Examples:
  python3 experiments/gen_netlist.py 200 --pins 2 6 --seed 1 > big.txt
  python3 experiments/gen_netlist.py 55 --clusters 45 10 --seed 2 > lopsided.txt

With --clusters, cells are split into groups of the given sizes and most nets
stay inside one group, so a good cut exists along the group boundaries.
Cell names are shuffled, so they say nothing about the groups.
"""
import argparse
import random
import sys


def generate(n, nets=None, pins=(2, 4), clusters=None, inside=0.9, seed=0):
    rng = random.Random(seed)
    names = [f'c{i:0{len(str(n))}d}' for i in range(1, n + 1)]
    rng.shuffle(names)

    if clusters:
        if sum(clusters) != n:
            raise ValueError(f'cluster sizes add up to {sum(clusters)}, not {n}')
        groups, start = [], 0
        for size in clusters:
            groups.append(names[start:start + size])
            start += size
    else:
        groups = [names]

    lines = ['.cells ' + ' '.join(sorted(names))]
    for i in range(nets if nets is not None else 2 * n):
        k = rng.randint(*pins)
        group = rng.choice([g for g in groups if len(g) >= k] or [names])
        pool = group if rng.random() < inside else names
        members = rng.sample(pool, min(k, len(pool)))
        lines.append(f'.net n{i:04d} ' + ' '.join(members))

    # every cell gets at least one net, so none is left floating
    used = {cell for line in lines[1:] for cell in line.split()[2:]}
    for cell in sorted(set(names) - used):
        partner = rng.choice([c for c in names if c != cell])
        lines.append(f'.net n{len(lines) - 1:04d} {cell} {partner}')
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('cells', type=int, help='number of cells')
    ap.add_argument('--nets', type=int, help='number of nets (default: 2 x cells)')
    ap.add_argument('--pins', type=int, nargs=2, default=(2, 4), metavar=('MIN', 'MAX'),
                    help='pins per net (default: 2 4)')
    ap.add_argument('--clusters', type=int, nargs='+', metavar='SIZE',
                    help='group sizes that add up to the cell count')
    ap.add_argument('--inside', type=float, default=0.9,
                    help='chance that a net stays inside one group (default: 0.9)')
    ap.add_argument('--seed', type=int, default=0)
    args = ap.parse_args()
    if args.cells < 2 or args.pins[0] < 2 or args.pins[0] > args.pins[1]:
        sys.exit('need at least 2 cells and 2 <= MIN <= MAX pins')
    try:
        text = generate(args.cells, args.nets, tuple(args.pins), args.clusters, args.inside, args.seed)
    except ValueError as err:
        sys.exit(str(err))
    sys.stdout.write(text)


if __name__ == '__main__':
    main()
