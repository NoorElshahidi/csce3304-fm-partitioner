import math
import sys
from xml.sax.saxutils import escape
import random

USAGE = '''usage: python3 run.py pass FILE
       python3 run.py part FILE
       python3 run.py draw FILE PARTITION'''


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
    count=0
    for members in nets.values():
        sides=set()
        for cell in members:
            sides.add(cell in part0)
        if len (sides)== 2:
            count+= 1
    return count


def gains(cells,nets,part0):
    gain={}
    for cell in cells:
        gain[cell]= 0
    for members in nets.values():
        in_part0= 0
        for cell in members:
            if cell in part0:
                in_part0+=1
        for cell in members:
            if cell in part0:
                mine,other=in_part0,len(members)-in_part0
            else:
                mine,other=len(members)-in_part0,in_part0
            if mine==1:
                gain[cell]+=1
            if other==0:
                gain[cell]-=1
    return gain


def fm_pass(cells, nets,init):
    n=len(cells)
    low= 2*n//5 
    high=(3*n+4)//5 
    part0 = set(init)
    free=sorted(cells)
    moves=[]
    while free:
        gain=gains(cells,nets, part0)
        best=None
        for cell in free:
            if cell in part0:
                size0 =len(part0)-1
            else:
                size0=len(part0)+ 1
            size1=n-size0
            if size0<low or size0>high or size1<low or size1>high:
                continue
            if best is None or gain[cell]>gain[best]:
                best=cell
        if best is None:
            break
        free.remove(best)
        if best in part0:
            part0.remove(best)
        else:
            part0.add(best)
        moves.append((best,cut(nets,part0)))
    return moves


def best_prefix(nets,init,moves):
    best_cut= cut(nets,set(init))
    keep= 0
    i=0
    while i<len(moves):
        if moves[i][1]<best_cut:
            best_cut=moves[i][1]
            keep=i+1
        i+=1
    part0 =set(init)
    for cell, _ in moves[:keep]:
        if cell in part0:
            part0.remove(cell)
        else:
            part0.add(cell)
    return part0

def improve(cells,nets,part0):
    current=cut(nets,part0)
    while True:
        moved =best_prefix(nets,part0,fm_pass(cells, nets,part0))
        moved_cut=cut(nets,moved)
        if moved_cut>=current:
            return part0,current
        part0, current=moved, moved_cut

def part(cells,nets,starts=10,seed=1):
    rng=random.Random(seed)
    best_part0, best_cut = None, None
    for _ in range (starts):
        order=cells[:]
        rng.shuffle(order)
        part0, found= improve(cells, nets, set(order[:len(order)//2]))

        if best_cut is None or found < best_cut:
            best_part0, best_cut=part0, found
    return best_part0

def print_partition(cells, nets, part0):
    print('CUT', cut(nets, part0))
    print('PART0', *sorted(part0))
    print('PART1', *sorted(cell for cell in cells if cell not in part0))


def read_partition(path, cells):
    """Read a CUT / PART0 / PART1 file and return the set of PART0 cells."""
    try:
        with open(path) as f:
            lines = f.read().splitlines()
    except OSError as err:
        sys.exit(f'{path}: {err.strerror}')

    sides = {}
    for line in lines:
        words = line.split()
        if words and words[0] in ('PART0', 'PART1'):
            sides[words[0]] = words[1:]
    if set(sides) != {'PART0', 'PART1'}:
        sys.exit(f'{path}: needs a PART0 line and a PART1 line')

    listed = sides['PART0'] + sides['PART1']
    known = set(cells)
    for cell in listed:
        if cell not in known:
            sys.exit(f'{path}: unknown cell {cell}')
    if len(listed) != len(set(listed)):
        sys.exit(f'{path}: a cell is listed more than once')
    missing = known - set(listed)
    if missing:
        sys.exit(f'{path}: cell {min(missing)} is on neither side')
    return set(sides['PART0'])


SIDE_COLOURS = ('#2f6fd0', '#e0702a')  # PART0 blue, PART1 orange
CUT_COLOUR, NET_COLOUR = '#d62728', '#a0a0a0'


def layout(cells, nets, part0, gap=56, margin=40, top=90, middle=80, rounds=12):
    """Place each side's cells on a grid inside its own region, connected cells close together.

    Returns (cell -> (x, y), the two region boxes as (x, y, w, h), width, height).
    """
    sides = [sorted(c for c in cells if c in part0), sorted(c for c in cells if c not in part0)]
    cols = [max(1, math.ceil(math.sqrt(len(side)))) for side in sides]
    rows = max(max(1, math.ceil(len(side) / col)) for side, col in zip(sides, cols))

    slots, boxes, x = [], [], margin
    for side, col in zip(sides, cols):
        w, h = col * gap + gap // 2, rows * gap + gap // 2
        slots.append([(x + gap * 3 // 4 + (i % col) * gap, top + gap * 3 // 4 + (i // col) * gap)
                      for i in range(len(side))])
        boxes.append((x, top, w, h))
        x += w + middle
    pos = {cell: slot for side, side_slots in zip(sides, slots) for cell, slot in zip(side, side_slots)}

    neighbours = {cell: [] for cell in cells}
    for members in nets.values():
        for cell in members:
            neighbours[cell] += [other for other in members if other != cell]

    # Each round, sort a side's cells by where their neighbours are (rows by y, then x
    # inside a row) and hand out the grid slots in that order. Stars get shorter, and
    # cells on cut nets drift towards the other side.
    for _ in range(rounds):
        for side, side_slots, col in zip(sides, slots, cols):
            target = {}
            for cell in side:
                others = neighbours[cell] or [cell]
                target[cell] = (sum(pos[o][0] for o in others) / len(others),
                                sum(pos[o][1] for o in others) / len(others))
            by_y = sorted(side, key=lambda c: (target[c][1], c))
            order = []
            for start in range(0, len(by_y), col):
                order += sorted(by_y[start:start + col], key=lambda c: (target[c][0], c))
            for cell, slot in zip(order, side_slots):
                pos[cell] = slot
    width = max(x - middle + margin, 680)  # at least as wide as the legend
    height = top + rows * gap + gap // 2 + 90
    return pos, boxes, width, height


def draw_svg(cells, nets, part0):
    pos, boxes, width, height = layout(cells, nets, part0)
    size0, size1 = len(part0), len(cells) - len(part0)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{width}" height="{height}" fill="white"/>',
           f'<text x="40" y="38" font-size="22" font-weight="bold">'
           f'CUT {cut(nets, part0)} | PART0 {size0} cells | PART1 {size1} cells</text>',
           f'<text x="40" y="62" font-size="13" fill="#555">{len(cells)} cells, {len(nets)} nets. '
           f'Each net is a star from its centre dot to its cells.</text>']

    for (x, y, w, h), label, colour in zip(boxes, ('PART0', 'PART1'), SIDE_COLOURS):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
                   f'fill="{colour}" fill-opacity="0.07" stroke="{colour}" stroke-width="1.5"/>')
        out.append(f'<text x="{x + 10}" y="{y - 8}" font-size="15" font-weight="bold" '
                   f'fill="{colour}">{label}</text>')

    # uncut nets first, so the cut ones are drawn on top
    stars = []
    for members in nets.values():
        in_part0 = sum(cell in part0 for cell in members)
        stars.append((0 < in_part0 < len(members), members))
    for is_cut, members in sorted(stars, key=lambda star: star[0]):
        colour, stroke = (CUT_COLOUR, 2) if is_cut else (NET_COLOUR, 1)
        cx = sum(pos[c][0] for c in members) / len(members)
        cy = sum(pos[c][1] for c in members) / len(members)
        for c in members:
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{pos[c][0]}" y2="{pos[c][1]}" '
                       f'stroke="{colour}" stroke-width="{stroke}" stroke-opacity="0.8"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3" fill="{colour}"/>')

    for cell in cells:
        x, y = pos[cell]
        colour = SIDE_COLOURS[0] if cell in part0 else SIDE_COLOURS[1]
        out.append(f'<circle cx="{x}" cy="{y}" r="17" fill="white" stroke="{colour}" stroke-width="2.5"/>')
        out.append(f'<text x="{x}" y="{y + 4}" font-size="11" text-anchor="middle">{escape(cell)}</text>')

    ly = height - 50
    out += [f'<line x1="40" y1="{ly}" x2="80" y2="{ly}" stroke="{CUT_COLOUR}" stroke-width="2"/>',
            f'<text x="88" y="{ly + 4}" font-size="13">cut net</text>',
            f'<line x1="170" y1="{ly}" x2="210" y2="{ly}" stroke="{NET_COLOUR}" stroke-width="1"/>',
            f'<text x="218" y="{ly + 4}" font-size="13">uncut net</text>',
            f'<circle cx="310" cy="{ly}" r="3" fill="{NET_COLOUR}"/>',
            f'<text x="320" y="{ly + 4}" font-size="13">net centre</text>',
            f'<circle cx="420" cy="{ly}" r="9" fill="white" stroke="{SIDE_COLOURS[0]}" stroke-width="2.5"/>',
            f'<text x="435" y="{ly + 4}" font-size="13">PART0 cell</text>',
            f'<circle cx="540" cy="{ly}" r="9" fill="white" stroke="{SIDE_COLOURS[1]}" stroke-width="2.5"/>',
            f'<text x="555" y="{ly + 4}" font-size="13">PART1 cell</text>',
            '</svg>']
    return '\n'.join(out) + '\n'


def main():
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == 'pass':
        cells, nets, init = parse(args[1])
        moves = fm_pass(cells, nets, init)
        print_partition(cells, nets, best_prefix(nets, init, moves))
    elif len(args) == 2 and args[0] == 'part':
        cells, nets, _ = parse(args[1])
        print_partition(cells, nets, part(cells, nets))
    elif len(args) == 3 and args[0] == 'draw':
        cells, nets, _ = parse(args[1])
        sys.stdout.write(draw_svg(cells, nets, read_partition(args[2], cells)))
    else:
        sys.exit(USAGE)


if __name__ == '__main__':
    main()
