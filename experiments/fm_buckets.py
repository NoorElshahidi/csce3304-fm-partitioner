"""An FM pass with incremental gain updates and gain buckets (experiment only).

Same rules as run.fm_pass, so it makes exactly the same moves:
  - gain = (+1 per net where the cell is the last one on its side)
           - (1 per net that lies entirely on its side)
  - only moves that keep both sides in [floor(0.4 n), ceil(0.6 n)]
  - highest gain first, ties to the smallest name; each cell moves once.

What's different is the cost of finding and updating:
  - gains are updated only for cells on the moved cell's nets, using per-net counts
    of cells on each side (the "critical net" cases of Fiduccia and Mattheyses, 1982);
  - unlocked cells sit in buckets by side and gain, so the best move is found by
    walking down from the highest gain instead of scanning every cell.
"""


def fm_pass(cells, nets, init):
    """Run one FM pass from init. Returns [(cell, cut after the move)], like run.fm_pass."""
    n = len(cells)
    low, high = 2 * n // 5, -(-3 * n // 5)
    side = {c: 0 for c in cells}
    for c in init:
        side[c] = 1                     # 1 = PART0, 0 = PART1 (makes "side[c]" read as "in PART0")
    cell_nets = {c: [] for c in cells}
    count = {}                           # net -> [cells in PART1, cells in PART0]
    for name, members in nets.items():
        count[name] = [0, 0]
        for c in members:
            cell_nets[c].append(name)
            count[name][side[c]] += 1

    gain = {c: 0 for c in cells}
    for name, members in nets.items():
        for c in members:
            if count[name][side[c]] == 1:
                gain[c] += 1
            if count[name][1 - side[c]] == 0:
                gain[c] -= 1

    max_gain = max([len(v) for v in cell_nets.values()] + [1])
    buckets = [{g: set() for g in range(-max_gain, max_gain + 1)} for _ in (0, 1)]
    for c in cells:
        buckets[side[c]][gain[c]].add(c)
    locked = set()
    size0 = sum(side.values())
    cut = sum(1 for name in nets if count[name][0] and count[name][1])

    def bump(c, delta):
        if c not in locked:
            buckets[side[c]][gain[c]].remove(c)
            gain[c] += delta
            buckets[side[c]][gain[c]].add(c)

    moves = []
    while True:
        # which sides may give up a cell without leaving the band
        from_part0_ok = low <= size0 - 1 <= high and low <= n - size0 + 1 <= high
        from_part1_ok = low <= size0 + 1 <= high and low <= n - size0 - 1 <= high
        sides = [s for s, ok in ((1, from_part0_ok), (0, from_part1_ok)) if ok]
        best = None
        for g in range(max_gain, -max_gain - 1, -1):
            candidates = [c for s in sides for c in buckets[s][g]]
            if candidates:
                best = min(candidates)
                break
        if best is None:
            return moves

        frm, to = side[best], 1 - side[best]
        buckets[frm][gain[best]].remove(best)
        locked.add(best)
        cut -= gain[best]
        for name in cell_nets[best]:
            members = nets[name]
            c = count[name]
            if c[to] == 0:
                for other in members:
                    bump(other, +1)
            elif c[to] == 1:
                for other in members:
                    if side[other] == to:
                        bump(other, -1)
            c[frm] -= 1
            c[to] += 1
            if c[frm] == 0:
                for other in members:
                    bump(other, -1)
            elif c[frm] == 1:
                for other in members:
                    if side[other] == frm and other != best:
                        bump(other, +1)
        side[best] = to
        size0 += 1 if to == 1 else -1
        moves.append((best, cut))
