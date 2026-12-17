# SPDX-License-Identifier: MIT
"""Unit tests: python3 -m unittest test_solver -v"""
import random
import unittest

from bench import generate, verify
from main import count_solutions, solve_case, solve_text


class TestFutoshiki(unittest.TestCase):
    def test_small_case_zero_based(self):
        out = solve_text(
            "1\n4 2\n0 0 0 0\n0 2 0 0\n0 0 0 0\n0 0 0 4\n"
            "0 0 0 1\n1 0 2 0\n"
        )
        nums = list(map(int, out.split()))
        self.assertEqual(len(nums), 16)
        verify(4, [0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4],
               [(0, 1), (4, 8)], nums)

    def test_one_based_coordinates(self):
        out = solve_text(
            "1\n4 1\n1 0 0 0\n0 0 0 0\n0 0 0 0\n0 0 0 0\n1 1 1 2\n"
        )
        nums = list(map(int, out.split()))
        verify(4, [1] + [0] * 15, [(0, 1)], nums)

    def test_generated_minimal_unique(self):
        for n in (5, 6, 7):
            grid, ineq, flat = generate(n, random.Random(9000 + n))
            sol = solve_case(n, grid, ineq)
            verify(n, grid, ineq, sol)
            self.assertEqual(sol, flat)
            self.assertEqual(count_solutions(n, grid, ineq), 1)

    def test_batch_text(self):
        blocks, flats = [], []
        for i in range(4):
            grid, ineq, flat = generate(6, random.Random(31337 + i))
            flats.append(flat)
            lines = [f"6 {len(ineq)}"]
            lines += [" ".join(str(grid[r * 6 + c]) for c in range(6))
                      for r in range(6)]
            lines += [f"{a // 6} {a % 6} {b // 6} {b % 6}" for a, b in ineq]
            blocks.append("\n".join(lines))
        out = solve_text("4\n" + "\n".join(blocks) + "\n")
        nums = list(map(int, out.split()))
        for i, flat in enumerate(flats):
            self.assertEqual(nums[i * 36:(i + 1) * 36], flat)


if __name__ == "__main__":
    unittest.main()
