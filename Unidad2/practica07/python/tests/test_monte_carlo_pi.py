"""Pruebas unitarias del estimador de pi por Monte Carlo."""
import argparse
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lcg import Lcg  # noqa: E402
from monte_carlo_pi import count_inside, estimate_pi, positive_int  # noqa: E402


class MonteCarloPiTest(unittest.TestCase):
    def test_count_matches_manual_loop(self):
        lcg = Lcg(42)
        expected = 0
        for _ in range(500):
            x = lcg.next_double()
            y = lcg.next_double()
            if x * x + y * y <= 1.0:
                expected += 1
        self.assertEqual(count_inside(500, 42), expected)

    def test_deterministic(self):
        self.assertEqual(count_inside(2000, 42), count_inside(2000, 42))

    def test_zero_points(self):
        self.assertEqual(count_inside(0, 42), 0)

    def test_count_bounds(self):
        nc = count_inside(1000, 42)
        self.assertTrue(0 <= nc <= 1000)

    def test_estimate_formula(self):
        nc, pi_est = estimate_pi(1000, 42)
        self.assertEqual(pi_est, 4.0 * nc / 1000)

    def test_estimate_within_tolerance(self):
        _, pi_est = estimate_pi(100_000, 42)
        self.assertLess(abs(pi_est - math.pi), 0.05)

    def test_smaller_run_is_prefix_of_larger_run(self):
        # Each run restarts from the same seed, so the first N points coincide.
        self.assertLessEqual(count_inside(1000, 42), count_inside(10_000, 42))

    def test_rejects_negative_n(self):
        with self.assertRaises(ValueError):
            count_inside(-1, 42)

    def test_estimate_pi_rejects_zero_points(self):
        # 4*Nc/N dividiria entre cero: debe fallar con un error explicito.
        with self.assertRaises(ValueError):
            estimate_pi(0, 42)

    def test_count_inside_zero_still_returns_zero(self):
        self.assertEqual(count_inside(0, 42), 0)

    def test_positive_int_accepts_positive_and_rejects_the_rest(self):
        self.assertEqual(positive_int("1000"), 1000)
        for bad in ("0", "-5", "abc"):
            with self.assertRaises(argparse.ArgumentTypeError):
                positive_int(bad)

    def test_seed_with_high_bit_gives_same_count_as_negative_equivalent(self):
        self.assertEqual(count_inside(500, 2**64 - 1), count_inside(500, -1))


if __name__ == "__main__":
    unittest.main()
