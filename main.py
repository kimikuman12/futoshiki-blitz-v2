# SPDX-License-Identifier: MIT
"""Futoshiki solver: bitmask domains + bound propagation + hidden singles + MRV.

Input : T, then per case N K, N grid rows (0 = empty),
        K lines r1 c1 r2 c2 meaning cell(r1,c1) < cell(r2,c2), adjacent.
        Coordinates may be 0- or 1-based; detected per case.
Output: solved grid per case, space-separated rows, blank line between cases.

I/O contract: sole .in file in $MAKEFUN_INPUT_DIR (fallback /input) ->
matching .out in $MAKEFUN_OUTPUT_DIR (fallback /output); stdin/stdout locally.
"""
import os
import sys
from glob import glob

sys.setrecursionlimit(10000)


def _solve(n, grid, ineq, cap):
    """Return up to `cap` solved flat lists. ineq: (a, b) flat idx, a < b."""
    full = (1 << (n + 1)) - 2  # bits 1..n
    dom = [full] * (n * n)
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << v

    rows = [[r * n + c for c in range(n)] for r in range(n)]
    cols = [[r * n + c for r in range(n)] for c in range(n)]
    units = rows + cols
    peers = [[] for _ in range(n * n)]
    for unit in units:
        for i in unit:
            peers[i].extend(j for j in unit if j != i)
    # dedupe peers (row+col overlap only at self, already excluded)
    ineq_out = [[] for _ in range(n * n)]  # i < j
    ineq_in = [[] for _ in range(n * n)]   # j < i
    for a, b in ineq:
        ineq_out[a].append(b)
        ineq_in[b].append(a)

    # Precomputed masks: values < v, values > v
    lt_mask = [(1 << v) - 2 for v in range(n + 2)]          # bits 1..v-1
    gt_mask = [full & ~((1 << (v + 1)) - 1) for v in range(n + 2)]  # bits v+1..n
    # Per-mask tables (<=512 entries): min/max value, popcount, value list.
    min_val = [0] * (1 << (n + 1))
    max_val = [0] * (1 << (n + 1))
    popcnt = [0] * (1 << (n + 1))
    values_of = [()] * (1 << (n + 1))
    for mask in range(1, 1 << (n + 1)):
        low = mask & -mask
        min_val[mask] = low.bit_length() - 1
        max_val[mask] = mask.bit_length() - 1
        popcnt[mask] = popcnt[mask ^ low] + 1
        values_of[mask] = (min_val[mask],) + values_of[mask ^ low]

    cell_row = [i // n for i in range(n * n)]
    cell_col = [i % n for i in range(n * n)]
    degree = [len(ineq_out[i]) + len(ineq_in[i]) for i in range(n * n)]

    def propagate(dom, start):
        """Queue propagation to fixpoint; False on contradiction.

        Only cells whose domain shrank are (re)processed: singleton
        elimination into row/column peers, and inequality bound
        tightening (a < b caps a below max(b), floors b above min(a);
        bounds chain through empty cells as each shrink re-queues).
        When the queue drains, hidden singles are scanned in just the
        rows/columns dirtied since the last scan.
        start = branched cell, or -1 at the root (queue everything).
        """
        inqueue = bytearray(n * n)
        # Bounds last processed per cell. Inequality tightening and
        # singleton elimination depend only on min/max, so a queued cell
        # whose bounds are unchanged since processing (e.g. a middle
        # value was removed) needs no edge recheck: the neighbour whose
        # bounds did move tightens both ends when it is processed.
        seen_lo = [0] * (n * n)
        seen_hi = [0] * (n * n)
        if start >= 0:
            # Parent state was a fixpoint: entry bounds are processed.
            for i in range(n * n):
                seen_lo[i] = min_val[dom[i]]
                seen_hi[i] = max_val[dom[i]]
            seen_lo[start] = seen_hi[start] = 0
        if start < 0:
            queue = list(range(n * n))
            for i in queue:
                inqueue[i] = 1
            dirty = list(range(2 * n))
            dirty_flag = bytearray(b"\x01" * (2 * n))
        else:
            queue = [start]
            inqueue[start] = 1
            dirty = [cell_row[start], n + cell_col[start]]
            dirty_flag = bytearray(2 * n)
            dirty_flag[dirty[0]] = dirty_flag[dirty[1]] = 1

        def shrink(i, nd):
            """Set dom[i]=nd (a strict shrink); queue + dirty-mark it."""
            if nd == 0:
                return False
            dom[i] = nd
            if not inqueue[i]:
                inqueue[i] = 1
                queue.append(i)
            u = cell_row[i]
            if not dirty_flag[u]:
                dirty_flag[u] = 1
                dirty.append(u)
            u = n + cell_col[i]
            if not dirty_flag[u]:
                dirty_flag[u] = 1
                dirty.append(u)
            return True

        while True:
            while queue:
                i = queue.pop()
                inqueue[i] = 0
                d = dom[i]
                if d == 0:
                    return False
                lo_i = min_val[d]
                hi_i = max_val[d]
                if lo_i == seen_lo[i] and hi_i == seen_hi[i]:
                    continue
                seen_lo[i] = lo_i
                seen_hi[i] = hi_i
                if d & (d - 1) == 0:  # singleton: eliminate from peers
                    for p in peers[i]:
                        if dom[p] & d:
                            if not shrink(p, dom[p] & ~d):
                                return False
                for b in ineq_out[i]:  # i < b
                    nd = dom[b] & gt_mask[lo_i]
                    if nd != dom[b] and not shrink(b, nd):
                        return False
                    nd = dom[i] & lt_mask[max_val[dom[b]]]
                    if nd != dom[i]:
                        if not shrink(i, nd):
                            return False
                        d = nd
                        lo_i = min_val[d]
                        hi_i = max_val[d]
                        seen_lo[i] = lo_i
                        seen_hi[i] = hi_i
                for a in ineq_in[i]:  # a < i
                    nd = dom[a] & lt_mask[hi_i]
                    if nd != dom[a] and not shrink(a, nd):
                        return False
                    nd = dom[i] & gt_mask[min_val[dom[a]]]
                    if nd != dom[i]:
                        if not shrink(i, nd):
                            return False
                        d = nd
                        lo_i = min_val[d]
                        hi_i = max_val[d]
                        seen_lo[i] = lo_i
                        seen_hi[i] = hi_i
            if not dirty:
                return True
            # Hidden singles in dirty units only.
            units_now, dirty = dirty, []
            for u in units_now:
                dirty_flag[u] = 0
            assigned = False
            for u in units_now:
                unit = units[u]
                count = [0] * (n + 1)
                spot = [-1] * (n + 1)
                for i in unit:
                    for v in values_of[dom[i]]:
                        count[v] += 1
                        spot[v] = i
                for v in range(1, n + 1):
                    if count[v] == 0:
                        return False
                    if count[v] == 1:
                        i = spot[v]
                        if dom[i] != (1 << v):
                            if not shrink(i, 1 << v):
                                return False
                            assigned = True
            if not assigned and not queue:
                # Dirty units from the scan itself hold no new singles;
                # loop once more only if shrink() queued real work.
                if not dirty:
                    return True
                dirty.clear()
                dirty_flag = bytearray(2 * n)
                return True

    found = []

    def search(dom, start):
        if len(found) >= cap or not propagate(dom, start):
            return
        # MRV: smallest domain > 1, tie-break most inequality neighbours
        best, best_size, best_deg = -1, n + 1, -1
        for i in range(n * n):
            size = popcnt[dom[i]]
            if size > 1 and (size < best_size or (
                    size == best_size and degree[i] > best_deg)):
                best, best_size, best_deg = i, size, degree[i]
                if size == 2 and best_deg >= 3:
                    break
        if best == -1:
            found.append([max_val[d] for d in dom])
            return
        # Value order: ascending. Measured on 44 generated minimal-clue
        # 8x8 puzzles, ascending beat least-constraining and descending
        # on both batches (avg 77/39ms vs 90/80ms and 81/68ms): MRV
        # cells usually sit on the small side of an inequality chain.
        for v in values_of[dom[best]]:
            if len(found) >= cap:
                break
            child = dom[:]
            child[best] = 1 << v
            search(child, best)

    search(dom, -1)
    return found


def solve_case(n, grid, ineq):
    got = _solve(n, grid, ineq, 1)
    return got[0] if got else None


def count_solutions(n, grid, ineq, cap=2):
    return len(_solve(n, grid, ineq, cap))


def solve_text(text):
    nums = list(map(int, text.split()))
    if not nums:
        return ""
    pos = 0
    t = nums[pos]
    pos += 1
    out_blocks = []
    for _ in range(t):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        grid = nums[pos:pos + n * n]
        pos += n * n
        raw = nums[pos:pos + 4 * k]
        pos += 4 * k
        # Detect 1-based coordinates: any coordinate == n (impossible 0-based)
        one_based = any(v == n for v in raw) if raw else False
        off = 1 if one_based else 0
        ineq = []
        for j in range(k):
            r1, c1, r2, c2 = (raw[4 * j + m] - off for m in range(4))
            ineq.append((r1 * n + c1, r2 * n + c2))
        sol = solve_case(n, grid, ineq)
        if sol is None:
            raise ValueError("no solution")
        out_blocks.append(
            "\n".join(
                " ".join(str(sol[r * n + c]) for c in range(n))
                for r in range(n)
            )
        )
    return "\n\n".join(out_blocks) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    ins = sorted(glob(os.path.join(in_dir, "*.in"))) if os.path.isdir(in_dir) else []
    if ins:
        src = ins[0]
        with open(src) as f:
            text = f.read()
        result = solve_text(text)
        os.makedirs(out_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(src))[0]
        with open(os.path.join(out_dir, base + ".out"), "w") as f:
            f.write(result)
    else:
        sys.stdout.write(solve_text(sys.stdin.read()))


if __name__ == "__main__":
    main()
