"""Pruebas del ayudante de dispersion (los puntos salen del LCG compartido)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from monte_carlo_pi import count_inside  # noqa: E402
from plot_points import sample_points  # noqa: E402


class SamplePointsTest(unittest.TestCase):
    def test_returns_requested_number_of_points(self):
        self.assertEqual(len(sample_points(250, 42)), 250)

    def test_points_are_in_unit_square(self):
        for x, y, _ in sample_points(300, 42):
            self.assertTrue(0.0 <= x < 1.0)
            self.assertTrue(0.0 <= y < 1.0)

    def test_first_point_matches_golden_doubles(self):
        x, y, _ = sample_points(1, 42)[0]
        self.assertEqual(x, 0.5682303266439076)
        self.assertEqual(y, 0.2254634289477513)

    # La figura debe ser coherente con el calculo: puntos "dentro" == Nc.
    def test_inside_flags_agree_with_count_inside(self):
        points = sample_points(2000, 42)
        self.assertEqual(sum(1 for _, _, inside in points if inside), count_inside(2000, 42))


if __name__ == "__main__":
    unittest.main()
