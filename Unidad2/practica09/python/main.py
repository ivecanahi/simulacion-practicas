"""Practica 9: generacion de variables aleatorias con aceptacion-rechazo de Von Neumann.

Orquesta los pasos de la guia usando las funciones puras de aceptacion_rechazo.py:
  1. simulaciones con N = 1000, 5000 y 10000 para f(x) = 2x (M = 2) y f(x) = 3x^2 (M = 3);
  2. tablas de aceptados, rechazados y eficiencia frente a la teorica (1/M);
  3. histograma de los aceptados con la densidad f(x) y dispersion aceptados/rechazados;
  4. validacion de la muestra (media, varianza y prueba KS);
  5. eficiencia frente a N;
  6. experimento extra: f(x) = 2x con una cota M mayor (por defecto 4).

Uso (desde ape9/):
    .venv/bin/python python/main.py [--n 1000 5000 10000] [--semilla 42] [--m-extra 4]

Las entradas invalidas terminan con codigo 2 y un mensaje de uso, sin traza.
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import aceptacion_rechazo as ar  # noqa: E402

RESULTADOS = Path(__file__).resolve().parent.parent / "results"
TAMANOS_EFICIENCIA = (100, 500, 1_000, 5_000, 10_000, 50_000, 100_000, 1_000_000)
COLUMNAS_EFICIENCIA = ("distribucion", *ar.COLUMNAS_RESULTADOS)
COLORES = ("#1f77b4", "#d95f02", "#2ca02c")  # azul: aceptado/muestra, naranja: rechazado/teoria


def _guardar(fig, ruta: Path) -> None:
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def graficar_histogramas(objetivo: ar.Objetivo, m: float, tamanos, semilla: int,
                         ruta: Path) -> None:
    """Un panel por N: histograma (densidad) de los aceptados y la curva f(x)."""
    fig, ejes = plt.subplots(1, len(tamanos), figsize=(5 * len(tamanos), 4.5), squeeze=False)
    xs = np.linspace(0, 1, 400)
    for ax, n in zip(ejes[0], tamanos):
        sim = ar.simular(objetivo, n, m, semilla)
        ax.hist(sim.aceptados, bins=20, range=(0, 1), density=True, color=COLORES[0],
                alpha=0.75, edgecolor="white",
                label=f"Aceptados ({sim.n_aceptados} de {n})")
        ax.plot(xs, objetivo.f(xs), color=COLORES[1], linewidth=2,
                label=f"Densidad teórica {objetivo.etiqueta}")
        ax.set_title(f"Aceptados, {objetivo.etiqueta}, N = {n}")
        ax.set_xlabel("x")
        ax.set_ylabel("Densidad")
        ax.legend(fontsize=8)
    _guardar(fig, ruta)


def graficar_dispersion(objetivo: ar.Objetivo, m: float, n: int, semilla: int,
                        ruta: Path, aviso: str = "") -> None:
    """Candidatos (x, u*M*g(x)): aceptados bajo la curva f(x), rechazados sobre ella."""
    sim = ar.simular(objetivo, n, m, semilla)
    altura = sim.u * m * ar.densidad_uniforme(sim.x)
    xs = np.linspace(0, 1, 400)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.scatter(sim.x[~sim.aceptado], altura[~sim.aceptado], s=4, color=COLORES[1],
               alpha=0.5, label=f"Rechazados ({sim.n_rechazados})")
    ax.scatter(sim.x[sim.aceptado], altura[sim.aceptado], s=4, color=COLORES[0],
               alpha=0.5, label=f"Aceptados ({sim.n_aceptados})")
    ax.plot(xs, objetivo.f(xs), color="black", linewidth=2,
            label=f"Curva {objetivo.etiqueta}")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, m)
    ax.set_title(f"Aceptados y rechazados, {objetivo.etiqueta}, M = {m:g}, N = {n}{aviso}")
    ax.set_xlabel("x (candidato)")
    ax.set_ylabel("u · M · g(x)")
    ax.legend(loc="upper left", markerscale=3)
    _guardar(fig, ruta)


def graficar_eficiencia(filas, ruta: Path) -> None:
    """Eficiencia experimental frente a N y lineas de eficiencia teorica."""
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    for color, (nombre, objetivo) in zip(COLORES, ar.OBJETIVOS.items()):
        propias = [f for f in filas if f["distribucion"] == nombre]
        ax.plot([f["n"] for f in propias], [f["eficiencia_pct"] for f in propias], "o-",
                color=color, label=f"Experimental, {objetivo.etiqueta}")
        ax.axhline(ar.eficiencia_teorica(objetivo.m), color=color, linestyle="--",
                   linewidth=1.5,
                   label=f"Teórica {ar.eficiencia_teorica(objetivo.m):.2f} % (M = {objetivo.m:g})")
    ax.set_xscale("log")
    ax.set_title("Eficiencia del método frente al número de candidatos")
    ax.set_xlabel("N (escala logarítmica)")
    ax.set_ylabel("Eficiencia (%)")
    ax.legend(fontsize=8)
    ax.grid(True, which="both", alpha=0.3)
    _guardar(fig, ruta)


def _escribir_tabla(filas, columnas, base: Path) -> None:
    base.with_suffix(".csv").write_text(ar.a_csv(filas, columnas), encoding="utf-8")
    base.with_suffix(".md").write_text(ar.a_markdown(filas, columnas), encoding="utf-8")


def _validar_entrada(p: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """Termina con codigo 2 y mensaje de uso si N o M son invalidos."""
    try:
        for n in args.n:
            ar.validar_parametros(ar.OBJETIVOS["2x"], n, ar.OBJETIVOS["2x"].m)
        ar.validar_parametros(ar.OBJETIVOS["2x"], 1, args.m_extra)
    except ValueError as error:
        p.error(str(error))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--n", type=int, nargs="+", default=list(ar.N_DEFECTO),
                   help="candidatos por simulacion (por defecto 1000 5000 10000)")
    p.add_argument("--semilla", type=int, default=ar.SEMILLA_DEFECTO,
                   help="semilla de cada simulacion (por defecto 42)")
    p.add_argument("--m-extra", dest="m_extra", type=float, default=ar.M_EXTRA_DEFECTO,
                   help="cota M del experimento extra con f(x) = 2x (debe ser >= 2)")
    p.add_argument("--salida", type=Path, default=RESULTADOS, help="carpeta de resultados")
    args = p.parse_args()
    _validar_entrada(p, args)
    args.salida.mkdir(parents=True, exist_ok=True)
    n_grande = max(args.n)

    # 1 a 4. Cada distribucion de la guia
    for nombre, objetivo in ar.OBJETIVOS.items():
        m = objetivo.m
        print(f"\n== {objetivo.etiqueta}, g(x) = 1, M = {m:g}, "
              f"eficiencia teórica = {ar.eficiencia_teorica(m):.2f} % ==")
        filas = ar.filas_resultados(objetivo, args.n, m, args.semilla)
        _escribir_tabla(filas, ar.COLUMNAS_RESULTADOS, args.salida / f"resultados_{nombre}")
        print(ar.a_markdown(filas, ar.COLUMNAS_RESULTADOS), end="")

        graficar_histogramas(objetivo, m, args.n, args.semilla,
                             args.salida / f"histograma_{nombre}.png")
        graficar_dispersion(objetivo, m, n_grande, args.semilla,
                            args.salida / f"dispersion_{nombre}.png")

    validacion = []
    for nombre, objetivo in ar.OBJETIVOS.items():
        for n in args.n:
            sim = ar.simular(objetivo, n, objetivo.m, args.semilla)
            fila = ar.validar_muestra(objetivo, sim.aceptados)
            validacion.append({"distribucion": objetivo.etiqueta, "n": n,
                               "aceptados": sim.n_aceptados, **fila})
    _escribir_tabla(validacion, ar.COLUMNAS_VALIDACION, args.salida / "validacion")
    print("\n== Validación de la muestra aceptada (media, varianza, KS) ==")
    print(ar.a_markdown(validacion, ar.COLUMNAS_VALIDACION), end="")

    # 5. Eficiencia frente a N
    por_n = []
    for nombre, objetivo in ar.OBJETIVOS.items():
        for fila in ar.filas_resultados(objetivo, TAMANOS_EFICIENCIA, objetivo.m, args.semilla):
            por_n.append({"distribucion": nombre, **fila})
    _escribir_tabla(por_n, COLUMNAS_EFICIENCIA, args.salida / "eficiencia_vs_n")
    graficar_eficiencia(por_n, args.salida / "eficiencia_vs_n.png")
    print("\n== Eficiencia frente a N ==")
    print(ar.a_markdown(por_n, COLUMNAS_EFICIENCIA), end="")

    # 6. Extra: cota M peor que la optima
    lineal = ar.OBJETIVOS["2x"]
    sufijo = f"m{args.m_extra:g}"
    filas = ar.filas_resultados(lineal, args.n, args.m_extra, args.semilla)
    _escribir_tabla(filas, ar.COLUMNAS_RESULTADOS, args.salida / f"extra_{sufijo}_2x")
    graficar_dispersion(lineal, args.m_extra, n_grande, args.semilla,
                        args.salida / f"extra_{sufijo}_dispersion_2x.png",
                        aviso=" (extra)")
    print(f"\n== Extra: f(x) = 2x con M = {args.m_extra:g} "
          f"(eficiencia teórica {ar.eficiencia_teorica(args.m_extra):.2f} %) ==")
    print(ar.a_markdown(filas, ar.COLUMNAS_RESULTADOS), end="")
    print(f"\nArchivos escritos en {args.salida}")


if __name__ == "__main__":
    main()
