# CSCE 3304 Project 2: FM Hypergraph Partitioner

Option 3: Fiduccia-Mattheyses bipartitioning of hypergraph netlists. Python 3.10+, standard library only.

## Running it

```bash
python3 run.py pass FILE              # one FM pass from the .init partition
python3 run.py part FILE              # full partitioner, ignores any .init
python3 run.py draw FILE PARTITION    # SVG picture of a partition (the output of part)
```

For example:

```bash
python3 run.py part part40.txt > out.txt
python3 run.py draw part40.txt out.txt > part40.svg
```

## Input

```
.cells c1 c2 ...
.net NAME c1 c2 ...
.init c1 c2 ...      cells that start in PART0; all others start in PART1
```

Tokens are separated by whitespace and `#` starts a comment. A directive's
arguments run until the next token that starts with `.`, so a long `.cells`
or `.net` line can wrap onto the next line.

## Output

```
CUT k
PART0 a b ...
PART1 c d ...
```

Names on each line are sorted as plain strings. A net is cut when it has cells
on both sides, and `k` counts cut nets, so a 3-pin net split 1 | 2 adds 1.

## How a pass works

The gain of a cell is +1 for each of its nets where it is the last cell on its
side, minus 1 for each of its nets that lies entirely on its side.

With n cells, each side has to keep between floor(0.4 n) and ceil(0.6 n) cells.
Each step looks at the unlocked cells whose move keeps both sides in that range,
moves the one with the highest gain (ties go to the smaller name), and locks it.
The pass ends when no unlocked cell can move.

The cut is recorded after every move. At the end, the program keeps the prefix
of moves with the smallest cut, preferring the shortest prefix on a tie. The
empty prefix counts, so if no move helps, the starting partition is printed.

Gains are recomputed from scratch before every move, which costs about
(number of pins) per move. That is fast enough for the test netlists; gain
buckets would make each move cheaper on large ones (see `experiments/fm_buckets.py`).

## The full partitioner

`part` tries 10 random balanced starts. For each one it shuffles the cells, puts
the first n // 2 in PART0, and runs passes until a pass stops lowering the cut
(that loop is `improve`). Then it prints the best of the 10. The random generator
is seeded, so every run gives the same answer.

## The picture

`draw` puts each side in its own box, names every cell, draws each net as a star
from a centre dot to its cells, shows cut nets in red, and puts the cut and the
side sizes in the title.

## Code layout

Everything is in `run.py`:

| Function | What it does |
|---|---|
| `parse` | reads the netlist into cells, nets and the `.init` list |
| `cut` | counts cut nets for a given PART0 |
| `gains` | computes every cell's gain for a given PART0 |
| `fm_pass` | runs one pass and returns the moves with the cut after each |
| `best_prefix` | keeps the shortest prefix with the smallest cut |
| `improve` | repeats passes until one no longer lowers the cut |
| `part` | tries 10 seeded random balanced starts and keeps the best |
| `print_partition` | prints the `CUT` / `PART0` / `PART1` lines |
| `read_partition` | reads a `CUT` / `PART0` / `PART1` file for `draw` |
| `layout`, `draw_svg` | place the cells and write the SVG |

## Repository

| Path | What is in it |
|---|---|
| `run.py` | the program the grader runs |
| `slides.pdf` | the full slide deck (problem, solution, results, alternatives study) |
| `presentation.pdf` | the shorter deck for the 5-minute presentation and live demo |
| `decks/` | the same two decks as PowerPoint files |
| `experiments/` | report items, alternatives (Kernighan-Lin, simulated annealing, gain buckets) and how to run them; see `experiments/README.md` |
| `research/` | notes on the papers I read, with full citations |
