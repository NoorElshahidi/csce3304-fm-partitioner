# Research: Alternatives Study

Full citations are given for each paper below. Results referred to below are in `experiments/results/`.

## Baseline: Fiduccia-Mattheyses (my method)

Citation: C. M. Fiduccia and R. M. Mattheyses, "A Linear-Time Heuristic for Improving Network
Partitions," Proc. 19th Design Automation Conference (DAC), 1982, pp. 175-181.

How it works: Two teams of cells. Move one cell at a time to the other team, always the one that
fixes the most cut nets (the highest gain), as long as the teams stay balanced. Once a cell moves
it is locked for the rest of the pass. Bad moves are allowed, because sometimes you have to go
downhill before you can go up. At the end, rewind to the best point you saw.

- Gain = nets I'd stop cutting minus nets I'd start cutting.
- Their real trick is speed. Gains are kept in buckets (one list per gain value), so the best cell
  is found without scanning everything, and a move only updates nets that are one cell away from
  changing ("critical nets"). One pass costs O(pins), linear.
- Only a few passes are needed. They saw 2 to 5 on real chips; part40 stopped after 2 for me.
- My numbers: at 4,000 cells one pass takes 28 s with a plain scan and 0.06 s with buckets.

## Approach 1: Kernighan-Lin

Citation: B. W. Kernighan and S. Lin, "An Efficient Heuristic Procedure for Partitioning Graphs,"
Bell System Technical Journal, vol. 49, no. 2, pp. 291-307, Feb. 1970.

How it works: Same idea as FM but older, and it swaps pairs. Pick one cell from each side whose
swap helps the most, swap them, lock both, repeat until everyone is locked. Then keep the best
prefix of swaps. Repeat passes until nothing improves.

- FM took two ideas from KL: lock cells after moving them, and keep the best prefix.
- It works on graphs (edges between two cells), not nets with many cells. A 5-pin net has to be
  split into 10 edges, which counts the cut wrong. On my 200-cell netlist this gave a best cut of
  217 nets against 200 for FM on the real nets.
- Swapping pairs means both sides keep their starting sizes, so it can't use the 40/60 slack.
- About n^2 log n per pass, so it gets slow. My run: KL was clearly worse than FM above 100 cells
  (1174 vs 1008 at 1,000 cells).
- They also say one random start is not enough on big inputs, so try several. My `part` does that.

## Approach 2: Simulated annealing

Citation: S. Kirkpatrick, C. D. Gelatt Jr. and M. P. Vecchi, "Optimization by Simulated
Annealing," Science, vol. 220, no. 4598, pp. 671-680, May 1983.

How it works: Like cooling metal slowly so it settles nicely. Flip a random cell to the other
side. If the cut gets better, keep it. If it gets worse, keep it anyway with probability
exp(-change / T). T (the temperature) starts high, so almost anything is accepted, and is lowered
a little at a time until nothing moves.

- Accepting some bad moves is how it escapes local minima. T = 0 from the start is just greedy
  and gets stuck.
- Cooling slowly matters. In their chip example, slow cooling gave 271 and 183 pins on the two
  chips; fast cooling gave about 700.
- It's simple to write but needs a lot of tries.
- My run: annealing found slightly better cuts on big netlists (981 vs 1008 at 1,000 cells) but
  was 33 to 53 times slower than FM with buckets.

## Approach 3: TritonPart

Citation: I. Bustany, G. Gasparyan, A. B. Kahng, I. Koutis, B. Pramanik and Z. Wang, "An
Open-Source Constraints-Driven General Partitioning Multi-Tool for VLSI Physical Design," Proc.
IEEE/ACM International Conference on Computer-Aided Design (ICCAD), 2023.

How it works: A modern, open-source partitioner in OpenROAD. It shrinks the netlist first by
gluing tightly connected cells together, level after level, until it's tiny. It splits the tiny
version (many random tries plus an exact ILP solver), then un-glues level by level and runs FM at
each level to clean up.

- FM is still used today, as the clean-up step inside this "multilevel" scheme.
- It handles real chip rules: fixed cells, groups that must stay together, several kinds of
  balance at once, and timing-critical paths.
- It uses priority queues instead of gain buckets, because its gains aren't whole numbers.
- About 20% better cut than hMETIS on some benchmarks, on designs up to 10 million cells.
- Like my `part`, it leans on many random starts.
- I did not build this. Multilevel coarsening is a non-goal for `run.py` in the handout.

## What won and why

FM wins overall: fast (linear per pass with buckets), works on real multi-pin nets, and can use
the balance slack. KL loses because it needs edges and keeps side sizes fixed. Annealing can beat
FM on cut for big inputs, but it costs much more time. Bigger tools like TritonPart keep FM and
wrap it in multilevel coarsening to get better cuts on huge designs.
