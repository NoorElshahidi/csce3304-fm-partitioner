"""Animate one FM pass from run.py as a GIF.

  python3 experiments/animate_pass.py [NETLIST] [--out NAME.gif]

Default netlist: the public pass1.txt (it has an .init). Each frame is one move: the moved
cell is locked (dark), cut nets are red, and the number under each free cell is its gain.
The last frame rewinds to the kept prefix. Needs matplotlib and Pillow.
"""
import argparse
import io
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

import common
from common import run

BLUE, ORANGE, RED, GREY, INK, NIGHT = '#2F6FD0', '#E0702A', '#C8262A', '#B5BBC4', '#172033', '#131C2B'
FILL = {True: '#E3ECFA', False: '#FBE6D8'}


def slots(x0):
    return [(x0 + 1.2 + 1.6 * (i % 2), 4.2 - 1.5 * (i // 2)) for i in range(6)]


def frame(cells, nets, part0, locked, title, note, cut_now, history, moved=None, blocked=None):
    pos = {}
    for side, x0 in ((True, 0.0), (False, 5.6)):
        group = sorted(c for c in cells if (c in part0) == side)
        for cell, xy in zip(group, slots(x0)):
            pos[cell] = xy
    gain = run.gains(cells, nets, part0)

    fig, ax = plt.subplots(figsize=(10.0, 7.6), dpi=100)
    fig.patch.set_facecolor('#F6F5F1')
    ax.set_facecolor('#F6F5F1')
    ax.set_xlim(-0.3, 10.7)
    ax.set_ylim(-2.1, 6.4)
    ax.set_aspect('equal')
    ax.axis('off')
    for x0, label, colour in ((0.0, 'PART0', BLUE), (5.6, 'PART1', ORANGE)):
        ax.add_patch(plt.Rectangle((x0, 0.2), 4.8, 5.0, fill=False, ec=colour, lw=2.5))
        size = sum(1 for c in cells if (c in part0) == (label == 'PART0'))
        ax.text(x0 + 0.1, 5.35, f'{label} · {size} cells', color=colour, fontsize=13, weight='bold')

    for name, members in sorted(nets.items(), key=lambda kv: 0 < sum(c in part0 for c in kv[1]) < len(kv[1])):
        is_cut = 0 < sum(c in part0 for c in members) < len(members)
        cx = sum(pos[c][0] for c in members) / len(members)
        cy = sum(pos[c][1] for c in members) / len(members)
        for c in members:
            ax.plot([cx, pos[c][0]], [cy, pos[c][1]], color=RED if is_cut else GREY,
                    lw=2.4 if is_cut else 1.4, zorder=1)
        ax.plot(cx, cy, 'o', color=RED if is_cut else GREY, ms=5, zorder=2)

    for c, (x, y) in pos.items():
        lock = c in locked
        ax.add_patch(plt.Circle((x, y), 0.48, fc=NIGHT if lock else FILL[c in part0],
                                ec='#F2B48C' if c == moved else (NIGHT if lock else (BLUE if c in part0 else ORANGE)),
                                lw=5 if c == moved else 2.2, zorder=3))
        ax.text(x, y + 0.06, c, ha='center', va='center', fontsize=20, weight='bold',
                color='#F1EFE9' if lock else INK, zorder=4)
        ax.text(x, y - 0.75, 'locked' if lock else f'{gain[c]:+d}'.replace('+0', '0'),
                ha='center', fontsize=11, color='#4B5568', zorder=4)
        if c == blocked:
            ax.add_patch(plt.Circle((x, y), 0.62, fill=False, ec=RED, lw=3, ls='--', zorder=5))
            ax.text(x + 0.75, y, 'blocked', ha='left', va='center', fontsize=11, weight='bold', color=RED, zorder=5)

    ax.text(0.0, 6.0, title, fontsize=18, weight='bold', color=INK)
    ax.text(10.6, 6.0, f'cut {cut_now}', fontsize=22, weight='bold', color=RED, ha='right')
    ax.text(0.0, -0.55, note, fontsize=12.5, color='#4B5568')
    best = min(history)
    x = 0.0
    ax.text(x, -1.25, 'cut: start, then each move', fontsize=12, color='#4B5568')
    for i, c in enumerate(history):
        ax.text(3.6 + 0.55 * i, -1.25, str(c), fontsize=13, weight='bold',
                color=RED if c == best and i == history.index(best) else INK)
    ax.text(0.0, -1.9, 'red = cut net    grey = uncut net    dark = locked    number = gain',
            fontsize=10, color='#7A8392')
    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('netlist', nargs='?')
    ap.add_argument('--out', default='pass_animation.gif')
    args = ap.parse_args()
    cells, nets, init = run.parse(args.netlist or common.public('pass1'))
    n = len(cells)
    low, high = 2 * n // 5, -(-3 * n // 5)

    moves = run.fm_pass(cells, nets, init)
    kept = run.best_prefix(nets, init, moves)
    keep = common.kept_prefix(run.cut(nets, set(init)), moves)

    part0, locked = set(init), []
    history = [run.cut(nets, part0)]
    frames = [frame(cells, nets, part0, locked, 'Start: every gain computed',
                    f'Each side keeps {low} to {high} cells. The highest legal gain moves first.',
                    history[0], history)]
    best_cut = min([history[0]] + [c for _, c in moves])
    for i, (cell, cut_after) in enumerate(moves, 1):
        g = run.gains(cells, nets, part0)[cell]
        side = 'PART1' if cell in part0 else 'PART0'
        part0 ^= {cell}
        locked.append(cell)
        history.append(cut_after)
        note = 'Moved even though it does not help: the pass keeps going.' if g <= 0 else \
               'Highest gain among legal moves (ties: smallest name).'
        blocked = None
        if i < len(moves):
            # the next choice: is a better-gain cell ruled out by the balance rule?
            nxt = moves[i][0]
            gains_now = run.gains(cells, nets, part0)
            free = [c for c in cells if c not in locked]

            def legal(c):
                size0 = len(part0) - 1 if c in part0 else len(part0) + 1
                return low <= size0 <= high and low <= n - size0 <= high
            ruled_out = [c for c in free if not legal(c) and gains_now[c] > gains_now[nxt]]
            if ruled_out:
                blocked = max(ruled_out, key=lambda c: (gains_now[c], [-ord(ch) for ch in c]))
                note = (f'{blocked} has the best gain ({gains_now[blocked]:+d}), but moving it breaks '
                        f'the balance rule. So {nxt} moves next.')
        if cut_after == best_cut and best_cut not in history[:-1]:
            note = f'Cut {cut_after}: the best point of this pass. The pass still goes on to the end.'
        frames.append(frame(cells, nets, part0, locked, f'Move {i}: {cell} to {side} (gain {g:+d})',
                            note, cut_after, history, moved=cell, blocked=blocked))
    best = run.cut(nets, kept)
    frames.append(frame(cells, nets, kept, [], f'Rewind: keep the first {keep} moves',
                        f'Lowest cut {best}, first reached after move {keep}: the answer run.py prints.',
                        best, history))

    # quick moves; a little longer on the two highlighted frames (blocked cell, best point)
    durations = [1200] + [1600 if i in (1, keep) else 800 for i in range(1, len(moves) + 1)] + [2500]
    path = common.out(args.out)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0)
    print(path)


if __name__ == '__main__':
    main()
