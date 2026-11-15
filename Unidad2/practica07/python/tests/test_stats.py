"""Pruebas de stats.py (funciones estadisticas puras, sin scipy)."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

import stats  # noqa: E402

DATA = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]


class BasicStatsTest(unittest.TestCase):
    def test_mean_median_min_max(self):
        self.assertAlmostEqual(stats.mean(DATA), 5.0)
        self.assertAlmostEqual(stats.median(DATA), 4.5)
        self.assertEqual(stats.minimum(DATA), 2.0)
        self.assertEqual(stats.maximum(DATA), 9.0)

    def test_median_odd_length(self):
        self.assertEqual(stats.median([9.0, 1.0, 5.0]), 5.0)

    def test_sample_std_uses_n_minus_1(self):
        # Suma de cuadrados = 32; con n-1 = 7 -> sqrt(32/7)
        self.assertAlmostEqual(stats.std(DATA), math.sqrt(32.0 / 7.0))
        self.assertAlmostEqual(stats.std(DATA), float(np.std(DATA, ddof=1)))

    def test_std_of_single_value_is_zero(self):
        self.assertEqual(stats.std([3.0]), 0.0)

    def test_cv_percent(self):
        self.assertAlmostEqual(stats.cv_percent(DATA), 100.0 * stats.std(DATA) / 5.0)

    def test_cv_percent_zero_mean_is_nan(self):
        self.assertTrue(math.isnan(stats.cv_percent([-1.0, 1.0])))

    def test_empty_input_raises(self):
        for func in (stats.mean, stats.median, stats.std, stats.minimum, stats.maximum):
            with self.assertRaises(ValueError):
                func([])


class QuantileTest(unittest.TestCase):
    def test_quantile_linear_interpolation_matches_numpy(self):
        for q in (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0):
            self.assertAlmostEqual(stats.quantile(DATA, q), float(np.quantile(DATA, q)))

    def test_iqr_known_value(self):
        # 1..9: Q1 = 3, Q3 = 7 con interpolacion lineal (metodo 7 de Hyndman y Fan)
        self.assertAlmostEqual(stats.iqr([float(v) for v in range(1, 10)]), 4.0)

    def test_iqr_matches_numpy_on_random_data(self):
        rng = np.random.default_rng(0)
        values = rng.normal(size=37).tolist()
        expected = float(np.quantile(values, 0.75) - np.quantile(values, 0.25))
        self.assertAlmostEqual(stats.iqr(values), expected)

    def test_quantile_rejects_out_of_range(self):
        with self.assertRaises(ValueError):
            stats.quantile(DATA, 1.5)


class ConfidenceIntervalTest(unittest.TestCase):
    def test_t_critical_known_values(self):
        self.assertAlmostEqual(stats.t_critical_95(14), 2.145)
        self.assertAlmostEqual(stats.t_critical_95(1), 12.706)
        self.assertAlmostEqual(stats.t_critical_95(9), 2.262)
        self.assertAlmostEqual(stats.t_critical_95(30), 2.042)

    def test_t_critical_beyond_table_is_conservative_and_decreasing(self):
        self.assertAlmostEqual(stats.t_critical_95(35), 2.042)   # usa df=30 (valor mayor)
        self.assertAlmostEqual(stats.t_critical_95(50), 2.021)   # usa df=40
        self.assertAlmostEqual(stats.t_critical_95(10_000), 1.980)
        self.assertGreaterEqual(stats.t_critical_95(31), stats.t_critical_95(500))

    def test_t_critical_rejects_df_below_1(self):
        with self.assertRaises(ValueError):
            stats.t_critical_95(0)

    def test_ci95_mean_uses_t_with_n_minus_1_degrees_of_freedom(self):
        values = [10.0 + 0.1 * k for k in range(15)]  # n = 15 -> df = 14 -> t = 2.145
        mean = stats.mean(values)
        half = 2.145 * stats.std(values) / math.sqrt(15)
        lo, hi = stats.ci95_mean(values)
        self.assertAlmostEqual(lo, mean - half)
        self.assertAlmostEqual(hi, mean + half)

    def test_ci95_single_value_degenerates_to_point(self):
        self.assertEqual(stats.ci95_mean([4.0]), (4.0, 4.0))

    def test_intervals_overlap(self):
        self.assertTrue(stats.intervals_overlap((1.0, 3.0), (2.0, 4.0)))
        self.assertTrue(stats.intervals_overlap((1.0, 2.0), (2.0, 4.0)))   # se tocan
        self.assertFalse(stats.intervals_overlap((1.0, 2.0), (2.5, 4.0)))
        self.assertFalse(stats.intervals_overlap((5.0, 6.0), (1.0, 2.0)))


class RatioAndTheoryTest(unittest.TestCase):
    def test_ratio(self):
        self.assertAlmostEqual(stats.ratio(10.0, 4.0), 2.5)

    def test_ratio_division_by_zero_is_nan(self):
        self.assertTrue(math.isnan(stats.ratio(1.0, 0.0)))

    def test_ratios_of_summaries(self):
        py = [10.0, 20.0, 30.0]
        java = [1.0, 2.0, 6.0]
        r = stats.ratios(py, java)
        self.assertAlmostEqual(r["median"], 20.0 / 2.0)
        self.assertAlmostEqual(r["mean"], 20.0 / 3.0)
        self.assertAlmostEqual(r["min"], 10.0)

    def test_sigma_estimator_formula(self):
        p = math.pi / 4.0
        self.assertAlmostEqual(stats.sigma_estimator(1000), 4.0 * math.sqrt(p * (1 - p) / 1000))
        # valores usados en el informe
        self.assertAlmostEqual(stats.sigma_estimator(1000), 0.051930, places=6)
        self.assertAlmostEqual(stats.sigma_estimator(1_000_000), 0.001642, places=6)

    def test_sigma_estimator_scales_as_inverse_sqrt_n(self):
        self.assertAlmostEqual(stats.sigma_estimator(100) / stats.sigma_estimator(10_000), 10.0)

    def test_sigma_estimator_rejects_non_positive_n(self):
        with self.assertRaises(ValueError):
            stats.sigma_estimator(0)

    def test_rmse(self):
        self.assertAlmostEqual(stats.rmse([3.0, 4.0]), math.sqrt(12.5))

    def test_summarize_has_all_fields(self):
        s = stats.summarize(DATA)
        for key in ("n", "mean", "median", "std", "min", "max", "cv_pct", "iqr",
                    "ci95_lo", "ci95_hi"):
            self.assertIn(key, s)
        self.assertEqual(s["n"], 8)
        self.assertAlmostEqual(s["ci95_lo"], stats.ci95_mean(DATA)[0])


if __name__ == "__main__":
    unittest.main()
