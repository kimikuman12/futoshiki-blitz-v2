# SPDX-License-Identifier: MIT
"""Generate minimal-clue Futoshiki batches and benchmark main.solve_case.

A puzzle is minimal here in the greedy sense: starting from a full Latin
square with every true adjacent inequality, givens are removed first and
inequalities second, keeping a removal only while the solution stays
unique (count_solutions capped at 2). No remaining given/inequality can
then be dropped without breaking uniqueness in that removal order.

Usage: python3 bench.py [count] [n] [seed]
"""
import random
import sys
import time

from main import count_solutions, solve_case


def generate(n, rng):
    base = [[(r + c) % n + 1 for c in range(n)] for r in range(n)]
    rp, cp, sp = list(range(n)), list(range(n)), list(range(1, n + 1))
    rng.shuffle(rp)
    rng.shuffle(cp)
    rng.shuffle(sp)
    flat = [sp[base[rp[r]][cp[c]] - 1] for r in range(n) for c in range(n)]
    ineq = []
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 < n and c2 < n:
                    a, b = r * n + c, r2 * n + c2
                    ineq.append((a, b) if flat[a] < flat[b] else (b, a))
    grid = flat[:]
    order = list(range(n * n))
    rng.shuffle(order)
    for i in order:
        keep, grid[i] = grid[i], 0
        if count_solutions(n, grid, ineq) != 1:
            grid[i] = keep
    rng.shuffle(ineq)
    for e in list(ineq):
        trial = [x for x in ineq if x != e]
        if count_solutions(n, grid, trial) == 1:
            ineq = trial
    return grid, ineq, flat


def verify(n, grid, ineq, sol):
    want = set(range(1, n + 1))
    assert sol is not None
    for r in range(n):
        assert {sol[r * n + c] for c in range(n)} == want
        assert {sol[c * n + r] for c in range(n)} == want
    for i, v in enumerate(grid):
        assert v == 0 or sol[i] == v
    for a, b in ineq:
        assert sol[a] < sol[b]


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 32
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 20261217
    cases = []
    t0 = time.perf_counter()
    for i in range(count):
        cases.append(generate(n, random.Random(seed + i)))
    gen_s = time.perf_counter() - t0

    times = []
    for grid, ineq, flat in cases:
        t0 = time.perf_counter()
        sol = solve_case(n, grid, ineq)
        times.append(time.perf_counter() - t0)
        verify(n, grid, ineq, sol)
        assert sol == flat  # unique solution must be the generated one
    givens = [sum(1 for v in g if v) for g, _, _ in cases]
    ineqs = [len(e) for _, e, _ in cases]
    print(f"cases={count} n={n} seed={seed}")
    print(f"givens min/avg/max = {min(givens)}/{sum(givens)/count:.1f}/{max(givens)}")
    print(f"inequalities min/avg/max = {min(ineqs)}/{sum(ineqs)/count:.1f}/{max(ineqs)}")
    print(f"generation total = {gen_s:.2f}s")
    print(f"solve total = {sum(times)*1000:.1f}ms  "
          f"avg = {sum(times)/count*1000:.2f}ms/case  "
          f"max = {max(times)*1000:.2f}ms/case")
    print("all solutions verified (Latin, givens, inequalities, uniqueness target)")


if __name__ == "__main__":
    main()
