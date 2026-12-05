# Experiments

Alternatives study and the report items for Option 3. None of this is run by the grader;
`run.py` stays standard-library only.

## Setup

- Python 3.9 or later. The plots need matplotlib (`pip install matplotlib`); everything else is standard library.
- Run every command from the repository root.
- The scripts read the handout's public inputs (`part12.txt`, `part40.txt`). If they aren't found, point
  `FM_PUBLIC` at the folder that holds them:
  `export FM_PUBLIC=/path/to/option3_fm/tests/fm/visible`
- Output goes to `experiments/results/`. Generated netlists are cached in `experiments/results/netlists/`.
- Every random choice is seeded, so a rerun gives the same numbers on the same code.

The FM results come from `run.py` itself (`run.fm_pass`, `run.best_prefix`, `run.cut`), so these scripts
measure the submitted code. Everything is scored the same way: the number of cut nets.

## Report items (all on part40.txt unless a netlist is given)

| Item | Command | Writes |
|---|---|---|
| 1. Cut after every move of one pass, kept prefix marked | `python3 experiments/report_moves.py [--seed S]` | `r1_cut_per_move.csv`, `.png` |
| 2. Cut after each pass of one run, until it stops improving | `python3 experiments/report_runs.py [--seed S]` | `r2_cut_per_pass.csv` |
| 3. 10 random balanced starts: best, median, worst cut, run time | same command (`--starts 10` is the default) | `r3_starts.csv` |
| 4. Nets replaced by clique edges, then cut nets counted | `python3 experiments/clique.py [NETLIST]` | `r4_clique.csv` (part40), `r4_clique_<name>.csv` otherwise |
| 5. Time of one pass as the netlist grows (1,000+ cells) | `python3 experiments/report_pass_time.py` | `r5_pass_time.csv`, `.png` |

For item 4, part40 has mostly small nets, so the two cost functions often agree there. Running it on a
netlist with bigger nets shows the difference more clearly:

```bash
python3 experiments/gen_netlist.py 200 --pins 2 6 --seed 3 > experiments/results/big200.txt
python3 experiments/clique.py experiments/results/big200.txt
```

Item 5 runs the plain scan up to 4,000 cells by default (about half a minute there) and the bucket
version up to 16,000. Use `--sizes` and `--max-scan` to change that.

## Alternatives

| Method | File | Command |
|---|---|---|
| Kernighan-Lin on the clique graph (Kernighan and Lin, 1970) | `kl.py` | `python3 experiments/kl.py [NETLIST]` |
| Simulated annealing over single-cell moves (Kirkpatrick et al., 1983) | `anneal.py` | `python3 experiments/anneal.py [NETLIST]` |
| FM with incremental gains and gain buckets (Fiduccia and Mattheyses, 1982) | `fm_buckets.py` | used by `report_pass_time.py` and `compare.py` |

- **KL** swaps pairs of cells, so both sides keep their start sizes. It works on clique edges and is
  scored on cut nets.
- **Annealing** moves one random cell at a time inside the balance band and accepts uphill moves with
  probability exp(-d / T). Options: `--alpha` (cooling factor), `--moves` (tries per cell per temperature).
- **Gain buckets** make the same moves as `run.fm_pass` (`report_pass_time.py` checks this at every size)
  but update only the gains that change and find the best cell without scanning.

## Comparison

```bash
python3 experiments/compare.py [--sizes 100 200 500 1000] [--starts 5]
```

Runs random starts (as a baseline), FM from `run.py`, FM with buckets, KL and annealing from the same
seeded starts on part12, part40, a lopsided 55-cell netlist (clusters of 45 and 10) and generated
netlists of the given sizes. Writes `compare.csv` (best, median and worst cut and time per start for
every method and input), `compare_cut.png` and `compare_time.png`. FM from `run.py` is skipped above
`--max-scan` cells (500 by default) because its full gain recompute grows about as n squared.
With the default sizes it takes under a minute.

## Netlist generator

```bash
python3 experiments/gen_netlist.py CELLS [--nets N] [--pins MIN MAX] [--clusters SIZE ...] [--inside P] [--seed S]
```

Writes a netlist in the project's input format to standard output. `--clusters 45 10` splits the cells
into groups of those sizes and keeps a fraction `--inside` (0.9 by default) of the nets inside one group.
Cell names are shuffled so they say nothing about the groups.

## Animation of one pass

```bash
python3 experiments/animate_pass.py [NETLIST]
```

Draws every move of one FM pass from `run.py` (pass1.txt by default, or any netlist with an `.init`):
locked cells turn dark, cut nets are red, gains are shown under each cell, and the last frame rewinds to
the kept prefix. Writes `results/pass_animation.gif` (needs matplotlib and Pillow).

![One FM pass on pass1.txt](results/pass_animation.gif)

## Other files

- `common.py`: loading netlists, seeded random balanced starts, the kept-prefix rule, output paths.
- `clique.py` also holds the clique-graph builder and the graph version of FM that `kl.py` reuses.
