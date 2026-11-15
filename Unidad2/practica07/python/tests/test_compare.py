"""Pruebas de los ayudantes de compare.py (sin compilar ni ejecutar Java)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd  # noqa: E402

from compare import (  # noqa: E402
    JAVA_WARMUP,
    REPS,
    build_results,
    build_stats_comparacion,
    build_stats_error,
    build_stats_tiempos,
    build_timings_raw,
    find_tool,
    java_command,
    parse_java_csv,
    run_checked,
    run_java_seed_parity,
    seed_study,
    stats_comparacion_markdown,
    stats_error_markdown,
    stats_tiempos_markdown,
    to_markdown,
    verify_parity,
    verify_seed_parity,
)
import stats  # noqa: E402

JAVA_CSV = (
    "n,nc,pi,error,time_ms,rep\n"
    "1000,793,3.172,0.0304,5.0,1\n"
    "1000,793,3.172,0.0304,1.0,2\n"
    "1000,793,3.172,0.0304,3.0,3\n"
)


# Formato nuevo: la ultima columna (first_ms) repite, en cada fila de un N, el
# tiempo de la primera ejecucion (en frio), que NO forma parte de las repeticiones.
JAVA_CSV_WITH_FIRST = (
    "n,nc,pi,error,time_ms,rep,first_ms\n"
    "1000,793,3.172,0.0304,2.0,1,9.0\n"
    "1000,793,3.172,0.0304,1.0,2,9.0\n"
    "1000,793,3.172,0.0304,3.0,3,9.0\n"
)


def py_frame():
    return pd.DataFrame({
        "n": [1000, 1000, 1000],
        "nc": [793, 793, 793],
        "time_ms": [10.0, 20.0, 30.0],
    })


class CompareTest(unittest.TestCase):
    def test_parse_java_csv(self):
        df = parse_java_csv(JAVA_CSV)
        self.assertEqual(list(df.columns), ["n", "nc", "pi", "error", "time_ms", "rep"])
        self.assertEqual(len(df), 3)
        self.assertEqual(int(df["nc"].iloc[0]), 793)

    def test_verify_parity_ok(self):
        verify_parity(py_frame(), parse_java_csv(JAVA_CSV))

    def test_verify_parity_detects_mismatch(self):
        java = parse_java_csv(JAVA_CSV)
        java.loc[0, "nc"] = 794
        with self.assertRaises(ValueError):
            verify_parity(py_frame(), java)

    def test_build_results_uses_median_and_min(self):
        res = build_results(py_frame(), parse_java_csv(JAVA_CSV))
        row = res.iloc[0]
        self.assertEqual(row["n"], 1000)
        self.assertEqual(row["nc"], 793)
        self.assertAlmostEqual(row["pi"], 4 * 793 / 1000)
        self.assertAlmostEqual(row["error"], abs(4 * 793 / 1000 - 3.141592653589793))
        self.assertEqual(row["py_ms"], 20.0)
        self.assertEqual(row["java_ms"], 3.0)
        self.assertEqual(row["py_min_ms"], 10.0)
        self.assertEqual(row["java_min_ms"], 1.0)
        self.assertEqual(row["java_first_ms"], 5.0)

    def test_build_results_prefers_first_ms_column_when_present(self):
        res = build_results(py_frame(), parse_java_csv(JAVA_CSV_WITH_FIRST))
        row = res.iloc[0]
        self.assertEqual(row["java_first_ms"], 9.0)
        self.assertEqual(row["java_ms"], 2.0)  # mediana solo de las repeticiones medidas

    def test_parity_accepts_csv_with_first_ms_column(self):
        verify_parity(py_frame(), parse_java_csv(JAVA_CSV_WITH_FIRST))

    def test_protocol_uses_warmup_and_enough_repetitions(self):
        self.assertGreaterEqual(JAVA_WARMUP, 1)
        self.assertGreaterEqual(REPS, 10)

    def test_java_command_passes_seed_reps_and_warmup(self):
        cmd = java_command("/usr/bin/java", "/tmp/out", seed=42, reps=15, warmup=5)
        self.assertEqual(cmd[0], "/usr/bin/java")
        self.assertIn("MonteCarloPi", cmd)
        for flag, value in (("--seed", "42"), ("--reps", "15"), ("--warmup", "5")):
            self.assertEqual(cmd[cmd.index(flag) + 1], value)

    def test_find_tool_returns_path_when_available(self):
        self.assertEqual(find_tool("java", which=lambda name: "/usr/bin/" + name), "/usr/bin/java")

    def test_find_tool_explains_missing_tool(self):
        with self.assertRaises(RuntimeError) as ctx:
            find_tool("javac", which=lambda name: None)
        self.assertIn("javac", str(ctx.exception))
        self.assertIn("JDK", str(ctx.exception))

    def test_run_checked_shows_stderr_of_failed_command(self):
        code = "import sys; sys.stderr.write('error de compilacion simulado'); sys.exit(1)"
        with self.assertRaises(RuntimeError) as ctx:
            run_checked([sys.executable, "-c", code], "compilar Java")
        self.assertIn("error de compilacion simulado", str(ctx.exception))
        self.assertIn("compilar Java", str(ctx.exception))

    def test_run_checked_returns_stdout_on_success(self):
        out = run_checked([sys.executable, "-c", "print('hola')"], "probar")
        self.assertEqual(out.strip(), "hola")

    def test_to_markdown_has_header_and_rows(self):
        res = build_results(py_frame(), parse_java_csv(JAVA_CSV))
        md = to_markdown(res)
        lines = md.strip().splitlines()
        self.assertEqual(lines[0],
                         "| N | pi estimado | Error absoluto | Tiempo Python (ms) | Tiempo Java (ms) |")
        self.assertTrue(lines[1].startswith("|---"))
        self.assertIn("1,000", lines[2])
        self.assertIn("3.172000", lines[2])

    def test_seed_study_shape_and_determinism(self):
        a = seed_study(seeds=(1, 2), n_values=(100, 1000))
        b = seed_study(seeds=(1, 2), n_values=(100, 1000))
        self.assertEqual(list(a.columns), ["seed", "n", "nc", "pi", "error"])
        self.assertEqual(len(a), 4)
        pd.testing.assert_frame_equal(a, b)


def raw_frames():
    """Dos lenguajes, dos N, 3 repeticiones cada uno (valores a mano)."""
    py = pd.DataFrame({
        "n": [1000] * 3 + [10000] * 3,
        "nc": [793] * 3 + [7843] * 3,
        "time_ms": [10.0, 20.0, 30.0, 100.0, 110.0, 120.0],
        "rep": [1, 2, 3, 1, 2, 3],
    })
    java = pd.DataFrame({
        "n": [1000] * 3 + [10000] * 3,
        "nc": [793] * 3 + [7843] * 3,
        "time_ms": [1.0, 2.0, 6.0, 10.0, 10.0, 11.0],
        "rep": [1, 2, 3, 1, 2, 3],
        "first_ms": [9.0] * 3 + [15.0] * 3,
    })
    return py, java


class RawTimingsTest(unittest.TestCase):
    def test_keeps_every_repetition_of_both_languages(self):
        py, java = raw_frames()
        raw = build_timings_raw(py, java)
        self.assertEqual(list(raw.columns), ["lang", "n", "rep", "time_ms"])
        self.assertEqual(len(raw), len(py) + len(java))
        self.assertEqual(set(raw["lang"]), {"python", "java"})
        sel = raw[(raw["lang"] == "java") & (raw["n"] == 1000)].sort_values("rep")
        self.assertEqual(sel["time_ms"].tolist(), [1.0, 2.0, 6.0])

    def test_does_not_include_java_first_cold_run(self):
        py, java = raw_frames()
        raw = build_timings_raw(py, java)
        self.assertNotIn(9.0, raw["time_ms"].tolist())


class StatsTablesTest(unittest.TestCase):
    def setUp(self):
        py, java = raw_frames()
        self.raw = build_timings_raw(py, java)

    def test_stats_tiempos_columns_and_values(self):
        st = build_stats_tiempos(self.raw)
        self.assertEqual(list(st.columns), [
            "lang", "n", "reps", "mean_ms", "median_ms", "std_ms", "min_ms",
            "max_ms", "cv_pct", "ci95_lo_ms", "ci95_hi_ms"])
        self.assertEqual(len(st), 4)  # 2 lenguajes x 2 N
        row = st[(st["lang"] == "python") & (st["n"] == 1000)].iloc[0]
        self.assertEqual(row["reps"], 3)
        self.assertAlmostEqual(row["mean_ms"], 20.0)
        self.assertAlmostEqual(row["median_ms"], 20.0)
        self.assertAlmostEqual(row["std_ms"], 10.0)
        self.assertAlmostEqual(row["min_ms"], 10.0)
        self.assertAlmostEqual(row["max_ms"], 30.0)
        self.assertAlmostEqual(row["cv_pct"], 50.0)
        half = 4.303 * 10.0 / 3 ** 0.5   # t(df=2) = 4.303
        self.assertAlmostEqual(row["ci95_lo_ms"], 20.0 - half)
        self.assertAlmostEqual(row["ci95_hi_ms"], 20.0 + half)

    def test_stats_comparacion_ratios_and_overlap(self):
        cmp_df = build_stats_comparacion(self.raw)
        self.assertEqual(list(cmp_df.columns), [
            "n", "ratio_median", "ratio_mean", "ratio_min", "diff_median_ms",
            "ci_overlap", "observacion"])
        r0 = cmp_df[cmp_df["n"] == 1000].iloc[0]
        self.assertAlmostEqual(r0["ratio_median"], 20.0 / 2.0)
        self.assertAlmostEqual(r0["ratio_mean"], 20.0 / 3.0)
        self.assertAlmostEqual(r0["ratio_min"], 10.0)
        self.assertAlmostEqual(r0["diff_median_ms"], 18.0)
        self.assertTrue(bool(r0["ci_overlap"]))      # IC muy anchos con 3 datos
        r1 = cmp_df[cmp_df["n"] == 10000].iloc[0]
        self.assertFalse(bool(r1["ci_overlap"]))     # 110 +/- ... vs 10.3 +/- ...
        self.assertIn("disjuntos", r1["observacion"])
        self.assertIn("solapados", r0["observacion"])

    def test_markdown_renderers_have_header_and_one_row_per_record(self):
        st = build_stats_tiempos(self.raw)
        md = stats_tiempos_markdown(st).strip().splitlines()
        self.assertEqual(len(md), 2 + len(st))
        self.assertTrue(md[0].startswith("| Lenguaje | N |"))
        self.assertTrue(md[1].startswith("|---"))
        cmp_md = stats_comparacion_markdown(build_stats_comparacion(self.raw)).strip().splitlines()
        self.assertEqual(len(cmp_md), 4)
        self.assertIn("Razon de medianas", cmp_md[0])


class SeedParityTest(unittest.TestCase):
    def study(self):
        return pd.DataFrame({
            "seed": [1, 1, 2, 2], "n": [100, 1000, 100, 1000],
            "nc": [80, 770, 79, 790],
            "pi": [3.2, 3.08, 3.16, 3.16], "error": [0.05, 0.06, 0.02, 0.02]})

    def java_runner(self, nc_by_seed):
        def run(seed, n_values):
            return pd.DataFrame({"n": list(n_values), "nc": nc_by_seed[seed],
                                 "pi": 0.0, "error": 0.0, "time_ms": 0.1,
                                 "rep": 1, "first_ms": 0.1})
        return run

    def test_run_java_seed_parity_collects_nc_per_seed_and_n(self):
        runner = self.java_runner({1: [80, 770], 2: [79, 790]})
        par = run_java_seed_parity(self.study(), runner)
        self.assertEqual(list(par.columns), ["seed", "n", "nc_python", "nc_java", "equal"])
        self.assertEqual(len(par), 4)
        self.assertTrue(par["equal"].all())
        verify_seed_parity(par)  # no lanza

    def test_verify_seed_parity_aborts_with_clear_message(self):
        runner = self.java_runner({1: [80, 771], 2: [79, 790]})
        par = run_java_seed_parity(self.study(), runner)
        self.assertEqual(int((~par["equal"]).sum()), 1)
        with self.assertRaises(ValueError) as ctx:
            verify_seed_parity(par)
        msg = str(ctx.exception)
        self.assertIn("seed=1", msg)
        self.assertIn("n=1000", msg)
        self.assertIn("770", msg)
        self.assertIn("771", msg)


class ErrorStatsTest(unittest.TestCase):
    def test_stats_error_per_n(self):
        study = pd.DataFrame({
            "seed": [1, 2, 1, 2], "n": [100, 100, 1000, 1000],
            "nc": [0, 0, 0, 0], "pi": [0.0] * 4,
            "error": [0.1, 0.3, 0.02, 0.04]})
        parity = pd.DataFrame({
            "seed": [1, 2, 1, 2], "n": [100, 100, 1000, 1000],
            "nc_python": [0] * 4, "nc_java": [0] * 4, "equal": [True] * 4})
        out = build_stats_error(study, parity)
        self.assertEqual(list(out.columns), [
            "n", "seeds", "mean_abs_error", "std_abs_error", "min_abs_error",
            "max_abs_error", "rmse", "sigma_teorico", "nc_coincide"])
        row = out[out["n"] == 100].iloc[0]
        self.assertEqual(row["seeds"], 2)
        self.assertAlmostEqual(row["mean_abs_error"], 0.2)
        self.assertAlmostEqual(row["std_abs_error"], stats.std([0.1, 0.3]))
        self.assertAlmostEqual(row["min_abs_error"], 0.1)
        self.assertAlmostEqual(row["max_abs_error"], 0.3)
        self.assertAlmostEqual(row["rmse"], (0.5 * (0.01 + 0.09)) ** 0.5)
        self.assertAlmostEqual(row["sigma_teorico"], stats.sigma_estimator(100))
        self.assertEqual(row["nc_coincide"], "2/2")

    def test_stats_error_counts_mismatches_in_nc_coincide(self):
        study = pd.DataFrame({"seed": [1, 2], "n": [100, 100], "nc": [0, 0],
                              "pi": [0.0] * 2, "error": [0.1, 0.3]})
        parity = pd.DataFrame({"seed": [1, 2], "n": [100, 100], "nc_python": [0, 0],
                               "nc_java": [0, 1], "equal": [True, False]})
        self.assertEqual(build_stats_error(study, parity).iloc[0]["nc_coincide"], "1/2")

    def test_markdown_error_table(self):
        study = pd.DataFrame({"seed": [1, 2], "n": [100, 100], "nc": [0, 0],
                              "pi": [0.0] * 2, "error": [0.1, 0.3]})
        parity = pd.DataFrame({"seed": [1, 2], "n": [100, 100], "nc_python": [0, 0],
                               "nc_java": [0, 0], "equal": [True, True]})
        md = stats_error_markdown(build_stats_error(study, parity)).strip().splitlines()
        self.assertEqual(len(md), 3)
        self.assertIn("2/2", md[2])
        self.assertIn("Error absoluto medio", md[0])


if __name__ == "__main__":
    unittest.main()
