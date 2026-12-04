"""Report item 5: time one FM pass as the netlist grows, plain scan vs gain buckets.

  python3 experiments/report_pass_time.py [--sizes 250 500 1000 2000 4000] [--max-scan 4000]

"scan" is run.fm_pass from run.py (the submitted code). "buckets" is experiments/fm_buckets.py,
which makes the same moves with incremental gains and gain buckets. Both start from the same
seeded random balanced start on generated netlists with 2- to 6-pin nets (2 nets per cell).
The two are checked to give identical moves at every size where both run.

Writes results/r5_pass_time.csv and .png (needs matplotlib).
"""
import argparse
import platform
import time

import common
import fm_buckets
from common import run


def timed(fn, *args):
    t = time.perf_counter()
    result = fn(*args)
    return result, time.perf_counter() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sizes', type=int, nargs='+', default=[250, 500, 1000, 2000, 4000, 8000, 16000])
    ap.add_argument('--max-scan', type=int, default=4000,
                    help='largest size to run the plain scan on (it grows about as n squared)')
    ap.add_argument('--seed', type=int, default=1)
    args = ap.parse_args()

    print(f'machine: {platform.machine()}, {platform.system()} {platform.release()}, '
          f'Python {platform.python_version()}')
    rows = []
    for n in args.sizes:
        cells, nets = common.load(common.generated(n, seed=args.seed, pins=(2, 6)))
        start = sorted(common.random_start(cells, args.seed))
        pins = sum(len(m) for m in nets.values())
        fast_moves, fast = timed(fm_buckets.fm_pass, cells, nets, start)
        slow = ''
        if n <= args.max_scan:
            slow_moves, slow = timed(run.fm_pass, cells, nets, start)
            if slow_moves != fast_moves:
                raise SystemExit(f'n={n}: scan and buckets made different moves')
        rows.append((n, len(nets), pins, f'{slow:.4f}' if slow != '' else '', f'{fast:.4f}'))
        scan_text = f'{slow:8.3f} s' if slow != '' else ' skipped'
        print(f'{n:>6} cells, {pins:>6} pins: scan {scan_text}   buckets {fast:7.4f} s')
    csv = common.write_csv('r5_pass_time.csv', ['cells', 'nets', 'pins', 'scan_seconds', 'bucket_seconds'], rows)
    print(csv)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    scan = [(r[0], float(r[3])) for r in rows if r[3]]
    ax.loglog([n for n, _ in scan], [t for _, t in scan], 'o-', color='#d62728',
              label='plain scan + full gain recompute (run.py)')
    ax.loglog([r[0] for r in rows], [float(r[4]) for r in rows], 's-', color='#2f6fd0',
              label='incremental gains + gain buckets')
    ax.set_xlabel('cells (2 nets per cell, 2 to 6 pins)')
    ax.set_ylabel('time for one pass (s)')
    ax.set_title('Time per FM pass vs netlist size (log-log)')
    ax.grid(alpha=0.3, which='both')
    ax.legend()
    fig.tight_layout()
    png = common.out('r5_pass_time.png')
    fig.savefig(png, dpi=160)
    print(png)


if __name__ == '__main__':
    main()
