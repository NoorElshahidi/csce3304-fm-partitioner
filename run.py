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


def main():
    if len(sys.argv) != 3 or sys.argv[1] != 'pass':
        sys.exit('usage: python3 run.py pass FILE')
    cells, nets, init = parse(sys.argv[2])
    print('cells', *cells)
    for name, members in nets.items():
        print('net', name, *members)
    print('init', *init)


if __name__ == '__main__':
    main()
