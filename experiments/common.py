"""Shared helpers for the experiments: loading netlists, seeded starts, output paths.

The partitioning itself always comes from run.py (run.fm_pass, run.best_prefix,
run.cut), so these scripts measure the submitted code.
"""
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RESULTS = os.path.join(HERE, 'results')
# Folder with the handout's public inputs (part12.txt, part40.txt, ...). Set FM_PUBLIC to
# point somewhere else, e.g. FM_PUBLIC=/path/to/option3_fm/tests/fm/visible
PUBLIC = os.environ.get('FM_PUBLIC') or os.path.join(REPO, 'ProfessorInput', 'option3_fm', 'tests', 'fm', 'visible')

sys.path.insert(0, REPO)
import run  # noqa: E402


def public(name):
    """Path of a public test file, e.g. public('part40')."""
    path = os.path.join(PUBLIC, name + '.txt')
    if not os.path.exists(path):
        sys.exit(f'{path} not found: set FM_PUBLIC to the folder with the public test files')
    return path


def generated(n, seed=0, pins=(2, 6), clusters=None):
    """Path of a generated netlist, made once and cached in results/netlists/."""
    folder = os.path.join(RESULTS, 'netlists')
    os.makedirs(folder, exist_ok=True)
    tag = f'n{n}_s{seed}_p{pins[0]}-{pins[1]}' + (f'_c{"-".join(map(str, clusters))}' if clusters else '')
    path = os.path.join(folder, tag + '.txt')
    if not os.path.exists(path):
        args = [sys.executable, os.path.join(HERE, 'gen_netlist.py'), str(n), '--seed', str(seed),
                '--pins', str(pins[0]), str(pins[1])]
        if clusters:
            args += ['--clusters', *map(str, clusters)]
        with open(path, 'w') as f:
            f.write(subprocess.run(args, capture_output=True, text=True, check=True).stdout)
    return path


def load(path):
    cells, nets, _ = run.parse(path)
    return cells, nets


def random_start(cells, seed):
    """A random balanced start: shuffle the cells and put the first n // 2 in PART0."""
    order = cells[:]
    random.Random(seed).shuffle(order)
    return set(order[:len(order) // 2])


def kept_prefix(start_cut, moves):
    """Length of the shortest prefix with the smallest cut (0 = no moves)."""
    cuts = [start_cut] + [c for _, c in moves]
    return cuts.index(min(cuts))


def out(name):
    """Path of an output file in results/."""
    os.makedirs(RESULTS, exist_ok=True)
    return os.path.join(RESULTS, name)


def write_csv(name, header, rows):
    path = out(name)
    with open(path, 'w') as f:
        f.write(','.join(header) + '\n')
        for row in rows:
            f.write(','.join(str(x) for x in row) + '\n')
    return path
