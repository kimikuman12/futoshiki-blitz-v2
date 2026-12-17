# FUTOSHIKI BLITZ — inequality bounds chain through empty cells: 32 minimal 8x8 grids solved, 20ms median, 0-6 givens, hidden singles + MRV

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/kimikuman12/futoshiki-blitz-v2/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/kimikuman12/futoshiki-blitz-v2/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Fastest-inequality-grid solver for Futoshiki: each row and column is a
permutation of `1..N` (N = 4–8), givens are fixed, and every listed
adjacent pair must satisfy `cell(r1,c1) < cell(r2,c2)`. The solution is
unique. Pure Python 3 standard library, single file (`main.py`).

## How it solves

- **Bitmask domains** — one integer mask per cell, with precomputed
  min/max/popcount/value tables for every mask.
- **Inequality bound propagation through empty cells** — `a < b` caps
  `a` below `max(b)` and floors `b` above `min(a)`; every shrink
  re-queues the cell, so bounds chain along inequality paths even when
  no cell on the path is filled yet. A queued cell whose bounds have not
  moved since it was last processed is skipped (the neighbour whose
  bounds did move tightens both ends).
- **Singleton elimination** into row/column peers, queue-driven: only
  cells whose domain shrank are ever reprocessed, and search children
  start propagation from just the branched cell.
- **Hidden singles** scanned only in rows/columns dirtied since the
  last scan.
- **MRV branching** (smallest domain, tie-break most inequality
  neighbours) with **ascending value order** — measured on 44 generated
  minimal-clue 8x8 puzzles, ascending beat least-constraining and
  descending on both batches (avg 75/38ms vs 90/80ms and 81/68ms),
  because MRV cells usually sit on the small side of an inequality
  chain. Naked/hidden pairs and restart portfolios were also measured
  and rejected: both cost more than they saved on these batches.

## Measured

Generated minimal-clue puzzles (`bench.py`): starting from a full Latin
square with every true adjacent inequality, givens then inequalities are
removed greedily while the solution stays unique — nothing left can be
dropped. These are far sparser than typical contest puzzles.

| Batch | Givens | Inequalities | Solve avg | Median | Max |
|---|---|---|---|---|---|
| 32 × 8x8 minimal (seed 20261217) | 0–6 (avg 3.1) | 23–44 (avg 33.1) | 75ms | 20ms | 664ms |
| 12 × 8x8 minimal (seed 777000) | 0–9 | 26–41 | 38ms | 33ms | 95ms |
| 3 × each N=4,5,6,7 minimal | 0–3 | 6–28 | ≤4.6ms (one 7x7: 18.5ms) | — | 18.5ms |

End to end, the full T=32 minimal 8x8 file solves in ~2.45s including
parsing and output on this machine; a typical (non-minimal) puzzle with
more givens solves in well under a millisecond to a few milliseconds.
Every generated solution was verified: Latin rows/columns, givens,
inequalities, uniqueness, and equality with the generated target.

## I/O contract

- Input: `T` (1–32), then per case `N K`, N grid rows (`0` = empty),
  K lines `r1 c1 r2 c2` meaning `cell(r1,c1) < cell(r2,c2)` (adjacent;
  0- or 1-based coordinates are detected per case).
- Output: the solved grid per case, space-separated rows, blank line
  between cases.
- Reads the sole `.in` file in `$MAKEFUN_INPUT_DIR` (fallback `/input`)
  and writes the matching `.out` in `$MAKEFUN_OUTPUT_DIR` (fallback
  `/output`); with no input directory it reads stdin and writes stdout.

## Run

```sh
python3 main.py < puzzle.in > puzzle.out   # local stdin/stdout
python3 -m unittest test_solver -v         # unit tests
python3 bench.py 32 8 20261217             # regenerate + benchmark
```

## License

MIT — see [LICENSE](LICENSE). SPDX-License-Identifier: MIT
