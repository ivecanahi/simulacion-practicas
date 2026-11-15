"""Ejecuta los estimadores de pi en Python y en Java y los compara.

Ejecutar desde la raiz de ape7:  .venv/bin/python python/compare.py

Que hace, en orden: (1) mide Python, (2) compila y mide Java en una sola JVM,
(3) verifica que Nc sea identico en ambos lenguajes para cada N (paridad),
(4) resume con medianas, (5) repite el estudio de semillas 1 a 10 tambien en Java
y aborta si algun Nc difiere, y (6) escribe en results/: results.csv, results.md,
error_vs_n.png, time_vs_n.png, seeds.csv, seeds.md, timings_raw.csv (todas las
repeticiones), parity_seeds.csv y las tablas estadisticas stats_tiempos,
stats_comparacion y stats_error (.csv y .md).

Protocolo de medicion: cada (lenguaje, N) se repite REPS veces y se reporta la
MEDIANA, que resiste valores atipicos (una pausa del recolector de basura, otro
proceso del sistema). En Java ademas se descartan JAVA_WARMUP ejecuciones por N
antes de medir, porque el compilador JIT tarda en optimizar el bucle; la primera
ejecucion (en frio) se conserva aparte como java_first_ms. Las 15 repeticiones
medidas de cada lenguaje se guardan SIN resumir en timings_raw.csv; las
estadisticas (media, desviacion, IC95 %, ...) estan en python/stats.py.
"""
import io
import math
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import stats  # noqa: E402
from lcg import DEFAULT_SEED  # noqa: E402
from monte_carlo_pi import N_VALUES, count_inside  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
JAVA_DIR = os.path.join(ROOT, "java")
JAVA_OUT = os.path.join(JAVA_DIR, "out")
RESULTS_DIR = os.path.join(ROOT, "results")
REPS = 15          # repeticiones medidas por (lenguaje, N); se reporta la mediana
JAVA_WARMUP = 5    # ejecuciones de calentamiento descartadas por N en Java (JIT)
STUDY_SEEDS = tuple(range(1, 11))


# --- ayudantes puros (con pruebas unitarias) -------------------------------------

def parse_java_csv(text: str) -> pd.DataFrame:
    return pd.read_csv(io.StringIO(text))


def find_tool(name: str, which=shutil.which) -> str:
    """Devuelve la ruta de un ejecutable del JDK o explica que falta."""
    path = which(name)
    if path is None:
        raise RuntimeError(
            f"No se encontro '{name}' en el PATH. Instala un JDK (se probo con "
            "OpenJDK 21) y verifica que `javac -version` y `java -version` funcionen.")
    return path


def run_checked(cmd: list[str], what: str) -> str:
    """Ejecuta cmd; devuelve stdout o lanza RuntimeError mostrando el stderr real.

    Sin esto, un error de compilacion de Java solo aparece como un generico
    CalledProcessError y se pierde el mensaje del compilador.
    """
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Fallo al {what} (codigo {proc.returncode}).\n"
            f"Comando: {' '.join(cmd)}\n--- stderr ---\n{proc.stderr.strip()}")
    return proc.stdout


def java_command(java: str, classpath: str, seed: int, reps: int, warmup: int) -> list[str]:
    return [java, "-cp", classpath, "MonteCarloPi", "--seed", str(seed),
            "--reps", str(reps), "--warmup", str(warmup)]


def verify_parity(py_df: pd.DataFrame, java_df: pd.DataFrame) -> None:
    """Lanza ValueError salvo que Nc sea identico en ambos lenguajes para cada N.

    Es la comprobacion en tiempo de ejecucion de que Python y Java generan la
    misma secuencia: si algun Nc difiere, la comparacion de tiempos no tendria
    sentido (estarian calculando cosas distintas).
    """
    py_nc =py_df.groupby("n")["nc"].agg(lambda s: sorted(set(s)))
    java_nc = java_df.groupby("n")["nc"].agg(lambda s: sorted(set(s)))
    if not py_nc.equals(java_nc):
        raise ValueError(f"Nc mismatch between languages:\nPython:\n{py_nc}\nJava:\n{java_nc}")
    if any(len(v) != 1 for v in py_nc):
        raise ValueError("Nc differs between repetitions of the same language")


def build_results(py_df: pd.DataFrame, java_df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por N: estimacion, error y tiempos (mediana y minimo) de ambos lenguajes.

    pi y el error se recalculan a partir de Nc (igual en ambos lenguajes). Para
    java_first_ms se usa la columna first_ms si existe (primera ejecucion, en
    frio, descartada de las repeticiones); con el formato antiguo del CSV se usa
    la repeticion 1.
    """
    rows = []
    for n in sorted(py_df["n"].unique()):
        py_times = py_df.loc[py_df["n"] == n, "time_ms"].to_numpy()
        jv = java_df.loc[java_df["n"] == n]
        nc = int(py_df.loc[py_df["n"] == n, "nc"].iloc[0])
        pi_est = 4.0 * nc / n  # formula del metodo: pi ~= 4 * Nc / N
        rows.append({
            "n": int(n),
            "nc": nc,
            "pi": pi_est,
            "error": abs(pi_est - math.pi),
            "py_ms": float(np.median(py_times)),
            "java_ms": float(np.median(jv["time_ms"].to_numpy())),
            "py_min_ms": float(py_times.min()),
            "java_min_ms": float(jv["time_ms"].min()),
            "java_first_ms": float(
                jv["first_ms"].iloc[0] if "first_ms" in jv.columns
                else jv.sort_values("rep")["time_ms"].iloc[0]),
        })
    return pd.DataFrame(rows)


def to_markdown(res: pd.DataFrame) -> str:
    lines = [
        "| N | pi estimado | Error absoluto | Tiempo Python (ms) | Tiempo Java (ms) |",
        "|---|---|---|---|---|",
    ]
    for r in res.itertuples():
        lines.append(f"| {r.n:,} | {r.pi:.6f} | {r.error:.6f} | {r.py_ms:.3f} | {r.java_ms:.3f} |")
    return "\n".join(lines) + "\n"


def build_timings_raw(py_df: pd.DataFrame, java_df: pd.DataFrame) -> pd.DataFrame:
    """Todas las repeticiones medidas, sin resumir: lang, n, rep, time_ms.

    Para Java solo estan las repeticiones medidas (el calentamiento se descarta en
    el propio programa); la corrida en frio queda en java_first_ms de results.csv.
    """
    frames = []
    for lang, df in (("python", py_df), ("java", java_df)):
        part = df[["n", "rep", "time_ms"]].sort_values(["n", "rep"]).astype(
            {"n": int, "rep": int})
        part.insert(0, "lang", lang)
        frames.append(part)
    return pd.concat(frames, ignore_index=True)


def build_stats_tiempos(raw: pd.DataFrame) -> pd.DataFrame:
    """Estadisticos de tiempo por lenguaje y N (media, mediana, s, min, max, CV, IC95 %)."""
    rows = []
    for lang in ("python", "java"):
        for n in sorted(raw["n"].unique()):
            times = raw.loc[(raw["lang"] == lang) & (raw["n"] == n), "time_ms"].tolist()
            s = stats.summarize(times)
            rows.append({
                "lang": lang, "n": int(n), "reps": s["n"], "mean_ms": s["mean"],
                "median_ms": s["median"], "std_ms": s["std"], "min_ms": s["min"],
                "max_ms": s["max"], "cv_pct": s["cv_pct"],
                "ci95_lo_ms": s["ci95_lo"], "ci95_hi_ms": s["ci95_hi"],
            })
    return pd.DataFrame(rows)


CV_HIGH_PCT = 20.0   # a partir de este CV (%) se advierte de variabilidad alta


def _observation(py: dict, java: dict, overlap: bool) -> str:
    faster = "Java" if java["median"] < py["median"] else "Python"
    text = (f"{faster} mas rapido; IC95% disjuntos" if not overlap
            else "IC95% solapados: diferencia no concluyente")
    noisy = [name for name, s in (("Python", py), ("Java", java))
             if s["cv_pct"] > CV_HIGH_PCT]
    if noisy:
        text += f"; CV alto en {' y '.join(noisy)} (> {CV_HIGH_PCT:.0f}%)"
    return text


def build_stats_comparacion(raw: pd.DataFrame) -> pd.DataFrame:
    """Python frente a Java por N: razones, diferencia de medianas y solape de IC95 %."""
    rows = []
    for n in sorted(raw["n"].unique()):
        py_t = raw.loc[(raw["lang"] == "python") & (raw["n"] == n), "time_ms"].tolist()
        jv_t = raw.loc[(raw["lang"] == "java") & (raw["n"] == n), "time_ms"].tolist()
        py_s, jv_s = stats.summarize(py_t), stats.summarize(jv_t)
        ratios = stats.ratios(py_t, jv_t)
        overlap = stats.intervals_overlap((py_s["ci95_lo"], py_s["ci95_hi"]),
                                          (jv_s["ci95_lo"], jv_s["ci95_hi"]))
        rows.append({
            "n": int(n),
            "ratio_median": ratios["median"],
            "ratio_mean": ratios["mean"],
            "ratio_min": ratios["min"],
            "diff_median_ms": py_s["median"] - jv_s["median"],
            "ci_overlap": overlap,
            "observacion": _observation(py_s, jv_s, overlap),
        })
    return pd.DataFrame(rows)


def run_java_seed_parity(study: pd.DataFrame, runner) -> pd.DataFrame:
    """Compara Nc de Python (study) con el de Java para cada (semilla, N).

    runner(seed, n_values) devuelve el DataFrame del CSV de Java para esa semilla
    (se inyecta para poder probar sin ejecutar Java).
    """
    rows = []
    n_values = sorted(study["n"].unique())
    for seed in sorted(study["seed"].unique()):
        java_df = runner(int(seed), [int(n) for n in n_values])
        for rec in study[study["seed"] == seed].itertuples():
            nc_java = int(java_df.loc[java_df["n"] == rec.n, "nc"].iloc[0])
            rows.append({"seed": int(seed), "n": int(rec.n), "nc_python": int(rec.nc),
                         "nc_java": nc_java, "equal": int(rec.nc) == nc_java})
    return pd.DataFrame(rows)


def verify_seed_parity(parity: pd.DataFrame) -> None:
    """Lanza ValueError con el detalle de cada (semilla, N) donde Nc difiere."""
    bad = parity[~parity["equal"]]
    if len(bad):
        detail = "; ".join(f"seed={r.seed}, n={r.n}: Python={r.nc_python}, Java={r.nc_java}"
                           for r in bad.itertuples())
        raise ValueError(f"Nc distinto entre Python y Java en {len(bad)} de "
                         f"{len(parity)} casos: {detail}")


def build_stats_error(study: pd.DataFrame, parity: pd.DataFrame) -> pd.DataFrame:
    """Precision por N sobre las semillas: error medio, s, min, max, RECM y sigma teorico.

    rmse es la raiz del error cuadratico medio; si el estimador es insesgado debe
    ser parecida a sigma_teorico = 4 * sqrt(p (1 - p) / N). nc_coincide cuenta en
    cuantas semillas el Nc de Java fue igual al de Python.
    """
    rows = []
    for n in sorted(study["n"].unique()):
        errors = study.loc[study["n"] == n, "error"].tolist()
        eq = parity.loc[parity["n"] == n, "equal"]
        rows.append({
            "n": int(n),
            "seeds": len(errors),
            "mean_abs_error": stats.mean(errors),
            "std_abs_error": stats.std(errors),
            "min_abs_error": stats.minimum(errors),
            "max_abs_error": stats.maximum(errors),
            "rmse": stats.rmse(errors),
            "sigma_teorico": stats.sigma_estimator(int(n)),
            "nc_coincide": f"{int(eq.sum())}/{len(eq)}",
        })
    return pd.DataFrame(rows)


def stats_tiempos_markdown(st: pd.DataFrame) -> str:
    lines = [
        "| Lenguaje | N | Repeticiones | Media (ms) | Mediana (ms) | Desv. est. (ms) | Min (ms) | Max (ms) | CV (%) | IC95% de la media (ms) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in st.itertuples():
        lines.append(
            f"| {r.lang.capitalize()} | {r.n:,} | {r.reps} | {r.mean_ms:.3f} | {r.median_ms:.3f} "
            f"| {r.std_ms:.3f} | {r.min_ms:.3f} | {r.max_ms:.3f} | {r.cv_pct:.1f} "
            f"| [{r.ci95_lo_ms:.3f}, {r.ci95_hi_ms:.3f}] |")
    return "\n".join(lines) + "\n"


def stats_comparacion_markdown(cmp_df: pd.DataFrame) -> str:
    lines = [
        "| N | Razon de medianas (Py/Java) | Razon de medias | Razon de minimos | Diferencia de medianas (ms) | IC95% solapados | Observacion |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in cmp_df.itertuples():
        lines.append(
            f"| {r.n:,} | {r.ratio_median:.1f} | {r.ratio_mean:.1f} | {r.ratio_min:.1f} "
            f"| {r.diff_median_ms:.3f} | {'si' if r.ci_overlap else 'no'} | {r.observacion} |")
    return "\n".join(lines) + "\n"


def stats_error_markdown(err: pd.DataFrame) -> str:
    lines = [
        "| N | Semillas | Error absoluto medio | Desv. est. del error | Min | Max | Raiz del error cuadratico medio | Sigma teorico | Nc coincide en ambos lenguajes |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in err.itertuples():
        lines.append(
            f"| {r.n:,} | {r.seeds} | {r.mean_abs_error:.6f} | {r.std_abs_error:.6f} "
            f"| {r.min_abs_error:.6f} | {r.max_abs_error:.6f} | {r.rmse:.6f} "
            f"| {r.sigma_teorico:.6f} | {r.nc_coincide} |")
    return "\n".join(lines) + "\n"


def seed_study(seeds=STUDY_SEEDS, n_values=N_VALUES) -> pd.DataFrame:
    """Error para varias semillas en Python (main verifica despues que Java da el mismo Nc).

    Una sola semilla es una unica realizacion aleatoria; con varias se ve que la
    tendencia ~1/sqrt(N) es estadistica y no se cumple en cada corrida.
    """
    rows = []
    for seed in seeds:
        for n in n_values:
            nc = count_inside(n, seed)
            pi_est = 4.0 * nc / n
            rows.append({"seed": seed, "n": n, "nc": nc, "pi": pi_est,
                         "error": abs(pi_est - math.pi)})
    return pd.DataFrame(rows)


# --- ejecutores ----------------------------------------------------------------

def run_python(reps: int = REPS) -> pd.DataFrame:
    """Mide Python: perf_counter alrededor de count_inside, `reps` veces por N.

    No hay calentamiento: CPython 3.12 interpreta el bucle sin compilacion JIT, asi
    que no existe una fase "lenta" inicial comparable a la de la JVM.
    """
    rows = []
    for n in N_VALUES:
        for rep in range(1, reps + 1):
            start = time.perf_counter()
            nc = count_inside(n, DEFAULT_SEED)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            rows.append({"n": n, "nc": nc, "time_ms": elapsed_ms, "rep": rep})
    return pd.DataFrame(rows)


def run_java(reps: int = REPS, warmup: int = JAVA_WARMUP) -> pd.DataFrame:
    """Compila y ejecuta MonteCarloPi UNA vez (una sola JVM para todos los N).

    El cronometraje ocurre dentro de Java (System.nanoTime alrededor del calculo),
    por lo que el arranque de la JVM no entra en los tiempos.
    """
    javac, java = find_tool("javac"), find_tool("java")
    os.makedirs(JAVA_OUT, exist_ok=True)
    sources = [os.path.join(JAVA_DIR, name) for name in ("Lcg.java", "MonteCarloPi.java")]
    run_checked([javac, "-d", JAVA_OUT, *sources], "compilar Java")
    stdout = run_checked(java_command(java, JAVA_OUT, DEFAULT_SEED, reps, warmup),
                         "ejecutar MonteCarloPi")
    return parse_java_csv(stdout)


def run_java_for_seed(seed: int, n_values) -> pd.DataFrame:
    """Ejecuta el programa Java ya compilado con una semilla (1 repeticion, sin calentamiento)."""
    java = find_tool("java")
    cmd = java_command(java, JAVA_OUT, seed, 1, 0) + [str(n) for n in n_values]
    return parse_java_csv(run_checked(cmd, f"ejecutar MonteCarloPi con la semilla {seed}"))


# --- graficos ------------------------------------------------------------------

def plot_error(res: pd.DataFrame, path: str) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.loglog(res["n"], res["error"], "o-", color="#2a6fbb", label="Error absoluto (semilla 42)")
    # Referencia teorica: error ~ 1/sqrt(N), anclada en el primer punto medido.
    ref = res["error"].iloc[0] * math.sqrt(res["n"].iloc[0]) / np.sqrt(res["n"])
    ax.loglog(res["n"], ref, "--", color="#888888", label=r"Referencia $\propto 1/\sqrt{N}$")
    ax.set_xlabel("N (puntos)")
    ax.set_ylabel("|pi estimado - pi|")
    ax.set_title("Error absoluto vs. tamano de muestra")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_time(res: pd.DataFrame, path: str) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.loglog(res["n"], res["py_ms"], "o-", color="#2a6fbb", label="Python (mediana)")
    ax.loglog(res["n"], res["java_ms"], "s-", color="#d9822b", label="Java (mediana)")
    ax.set_xlabel("N (puntos)")
    ax.set_ylabel("Tiempo (ms)")
    ax.set_title("Tiempo de ejecucion vs. tamano de muestra")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# --- programa principal ---------------------------------------------------------

def main() -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    print(f"Ejecutando Python ({REPS} repeticiones por N)...")
    py_df = run_python()
    print(f"Ejecutando Java ({JAVA_WARMUP} de calentamiento + {REPS} repeticiones por N, una JVM)...")
    try:
        java_df = run_java()
    except RuntimeError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(2)

    # Paridad: aborta si Python y Java no calcularon exactamente lo mismo.
    verify_parity(py_df, java_df)
    print("OK: Nc identico en Python y Java para cada N.")

    print("Ejecutando estudio de semillas (Python) y verificandolo contra Java...")
    study = seed_study()
    parity_seeds = run_java_seed_parity(study, run_java_for_seed)
    try:
        verify_seed_parity(parity_seeds)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(3)
    print(f"OK: Nc identico en Python y Java en {len(parity_seeds)} de {len(parity_seeds)} "
          "casos (semillas 1 a 10 x 4 valores de N).")

    res = build_results(py_df, java_df)
    res.to_csv(os.path.join(RESULTS_DIR, "results.csv"), index=False)
    with open(os.path.join(RESULTS_DIR, "results.md"), "w", encoding="utf-8") as handle:
        handle.write(to_markdown(res))
    plot_error(res, os.path.join(RESULTS_DIR, "error_vs_n.png"))
    plot_time(res, os.path.join(RESULTS_DIR, "time_vs_n.png"))

    study.to_csv(os.path.join(RESULTS_DIR, "seeds.csv"), index=False)
    pivot = study.pivot(index="seed", columns="n", values="error")
    with open(os.path.join(RESULTS_DIR, "seeds.md"), "w", encoding="utf-8") as handle:
        header = "| Semilla | " + " | ".join(f"N={n:,}" for n in pivot.columns) + " |"
        handle.write(header + "\n|" + "---|" * (len(pivot.columns) + 1) + "\n")
        for seed, row in pivot.iterrows():
            handle.write(f"| {seed} | " + " | ".join(f"{v:.6f}" for v in row) + " |\n")

    # Datos crudos y estadisticas (python/stats.py).
    raw = build_timings_raw(py_df, java_df)
    raw.to_csv(os.path.join(RESULTS_DIR, "timings_raw.csv"), index=False)
    parity_seeds.to_csv(os.path.join(RESULTS_DIR, "parity_seeds.csv"), index=False)
    tables = (
        ("stats_tiempos", build_stats_tiempos(raw), stats_tiempos_markdown),
        ("stats_comparacion", build_stats_comparacion(raw), stats_comparacion_markdown),
        ("stats_error", build_stats_error(study, parity_seeds), stats_error_markdown),
    )
    for name, table, render in tables:
        table.to_csv(os.path.join(RESULTS_DIR, name + ".csv"), index=False)
        with open(os.path.join(RESULTS_DIR, name + ".md"), "w", encoding="utf-8") as handle:
            handle.write(render(table))

    pd.set_option("display.width", 160)
    print(res.to_string(index=False))
    print("\nError absoluto medio por N sobre las semillas:\n", pivot.mean().to_string())
    increases = int((pivot.diff(axis=1).iloc[:, 1:] > 0).sum().sum())
    print(f"Pasos entre N consecutivos donde el error aumento: {increases} de {pivot.shape[0] * (pivot.shape[1] - 1)}")
    print("Tiempos: mediana de las repeticiones; Java descarta el calentamiento (ver java_first_ms).")


if __name__ == "__main__":
    main()
