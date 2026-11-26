import sys


def read_tokens(path):
    try:
        with open(path) as f:
            return [tok for line in f for tok in line.split('#', 1)[0].split()]
    except OSError as err:
        sys.exit(f'{path}: {err.strerror}')


def parse(path):
    statements = []
    for tok in read_tokens(path):
        if tok.startswith('.'):
            statements.append([tok])
        elif statements:
            statements[-1].append(tok)
        else:
            sys.exit(f'{path}: {tok} comes before any directive')

    cells, nets, init = [], {}, []
    for kind, *args in statements:
        if kind == '.cells':
            cells += args
        elif kind == '.net':
            if not args:
                sys.exit(f'{path}: .net without a name')
            name, *members = args
            # a cell listed twice in one net still counts once
            nets[name] = list(dict.fromkeys(members))
        elif kind == '.init':
            init += args
        else:
            sys.exit(f'{path}: unknown directive {kind}')

    known = set(cells)
    for name, members in nets.items():
        for cell in members:
            if cell not in known:
                sys.exit(f'{path}: net {name} uses unknown cell {cell}')
    for cell in init:
        if cell not in known:
            sys.exit(f'{path}: .init uses unknown cell {cell}')
    return cells, nets, init


def cut(nets, part0):
    count = 0
    for members in nets.values():
        in_part0 = sum(cell in part0 for cell in members)
        if 0 < in_part0 < len(members):
            count += 1
    return count


def gains(cells, nets, part0):
    gain = {cell: 0 for cell in cells}
    for members in nets.values():
        in_part0 = sum(cell in part0 for cell in members)
        for cell in members:
            same_side = in_part0 if cell in part0 else len(members) - in_part0
            if same_side == 1:
                gain[cell] += 1
            if same_side == len(members):
                gain[cell] -= 1
    return gain


def fm_pass(cells, nets, init):
    """Run one FM pass from init (the PART0 cells).

    Returns the moves in order as (cell, cut after the move).
    """
    n = len(cells)
    low, high = 2 * n // 5, -(-3 * n // 5)  # floor(0.4 n), ceil(0.6 n)
    part0 = set(init)
    unlocked = set(cells)
    moves = []
    while True:
        legal = []
        for cell in unlocked:
            size0 = len(part0) - 1 if cell in part0 else len(part0) + 1
            if low <= size0 <= high and low <= n - size0 <= high:
                legal.append(cell)
        if not legal:
            return moves
        # full recompute each move; gain buckets would make this faster on big netlists
        gain = gains(cells, nets, part0)
        best = min(legal, key=lambda cell: (-gain[cell], cell))
        part0 ^= {best}
        unlocked.remove(best)
        moves.append((best, cut(nets, part0)))


def best_prefix(nets, init, moves):
    """Apply the shortest prefix of moves that reaches the smallest cut."""
    keep, best_cut = 0, cut(nets, set(init))
    for i, (_, cut_after) in enumerate(moves, 1):
        if cut_after < best_cut:
            keep, best_cut = i, cut_after
    part0 = set(init)
    for cell, _ in moves[:keep]:
        part0 ^= {cell}
    return part0


def print_partition(cells, nets, part0):
    print('CUT', cut(nets, part0))
    print('PART0', *sorted(part0))
    print('PART1', *sorted(cell for cell in cells if cell not in part0))


def main():
    if len(sys.argv) != 3 or sys.argv[1] != 'pass':
        sys.exit('usage: python3 run.py pass FILE')
    cells, nets, init = parse(sys.argv[2])
    moves = fm_pass(cells, nets, init)
    print_partition(cells, nets, best_prefix(nets, init, moves))


if __name__ == '__main__':
    main()
