import sys


def read_tokens(path):
    with open(path) as f:
        return [tok for line in f for tok in line.split('#', 1)[0].split()]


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


def print_partition(cells, nets, part0):
    print('CUT', cut(nets, part0))
    print('PART0', *sorted(part0))
    print('PART1', *sorted(cell for cell in cells if cell not in part0))


def main():
    if len(sys.argv) != 3 or sys.argv[1] != 'pass':
        sys.exit('usage: python3 run.py pass FILE')
    cells, nets, init = parse(sys.argv[2])
    print_partition(cells, nets, set(init))


if __name__ == '__main__':
    main()
