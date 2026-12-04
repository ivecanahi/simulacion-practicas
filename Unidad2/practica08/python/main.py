"""Practica 8: generacion de variables aleatorias con la Transformada Inversa.

Orquesta los seis pasos de la guia usando las funciones puras de inversa.py:
  1. uniformes U(0,1), media, varianza e histograma;
  2. Transformada Inversa con lambda = 0.5;
  3. histograma de X con la densidad teorica;
  4. comparacion de media y varianza (teoricas y experimentales);
  5. comparacion de lambda = 0.5, 1.0 y 2.0;
  6. tabla de resultados en CSV y Markdown.

Uso (desde ape8/):
    .venv/bin/python python/main.py [--n 10000] [--semilla 42] [--lambda 0.5]
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import inversa  # noqa: E402

RESULTADOS = Path(__file__).resolve().parent.parent / "results"
TAMANOS_ERROR = (100, 1_000, 10_000, 100_000, 1_000_000)
COLUMNAS_ERROR = ("n", "error_media_pct", "error_varianza_pct")
COLORES = ("#1f77b4", "#d95f02", "#2ca02c")


def graficar_uniformes(u: np.ndarray, ruta: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(u, bins=30, range=(0, 1), density=True, color=COLORES[0], alpha=0.75,
            edgecolor="white", label=f"Muestra de U (N = {len(u)})")
    ax.axhline(1.0, color=COLORES[1], linewidth=2, label="Densidad teórica f(u) = 1")
    ax.set_title("Histograma de uniformes U(0,1)")
    ax.set_xlabel("u")
    ax.set_ylabel("Densidad")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def graficar_exponencial(x: np.ndarray, lam: float, ruta: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(x, bins=50, density=True, color=COLORES[0], alpha=0.75, edgecolor="white",
            label=f"Muestra de X (N = {len(x)})")
    xs = np.linspace(0, x.max(), 400)
    ax.plot(xs, inversa.densidad_exponencial(xs, lam), color=COLORES[1], linewidth=2,
            label=f"Densidad teórica f(x) = λ·e^(−λx), λ = {lam}")
    ax.set_title(f"Histograma de X exponencial (Transformada Inversa, λ = {lam})")
    ax.set_xlabel("x")
    ax.set_ylabel("Densidad")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def graficar_comparacion(u: np.ndarray, lambdas, ruta: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    limite = 6.0
    xs = np.linspace(0, limite, 400)
    for color, lam in zip(COLORES, lambdas):
        x = inversa.transformada_inversa_exponencial(u, lam)
        ax.hist(x, bins=60, range=(0, limite), density=True, color=color, alpha=0.3)
        ax.plot(xs, inversa.densidad_exponencial(xs, lam), color=color, linewidth=2,
                label=f"λ = {lam} (media teórica {inversa.media_teorica(lam):.2f})")
    ax.set_xlim(0, limite)
    ax.set_title("Distribución exponencial para distintos valores de λ")
    ax.set_xlabel("x")
    ax.set_ylabel("Densidad")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def graficar_error_vs_n(filas, ruta: Path) -> None:
    ns = [f["n"] for f in filas]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(ns, [f["error_media_pct"] for f in filas], "o-", color=COLORES[0],
            label="Error de la media")
    ax.plot(ns, [f["error_varianza_pct"] for f in filas], "s-", color=COLORES[1],
            label="Error de la varianza")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("Error porcentual medio frente al tamaño de la muestra (λ = 0.5)")
    ax.set_xlabel("N (escala logarítmica)")
    ax.set_ylabel("Error porcentual medio (%, escala logarítmica)")
    ax.legend()
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--n", type=int, default=inversa.N_DEFECTO, help="tamaño de la muestra")
    p.add_argument("--semilla", type=int, default=inversa.SEMILLA_DEFECTO)
    p.add_argument("--lambda", dest="lam", type=float, default=inversa.LAMBDA_DEFECTO,
                   help="tasa para los pasos 2 a 4")
    p.add_argument("--lambdas", type=float, nargs="+", default=list(inversa.LAMBDAS_DEFECTO),
                   help="tasas para el paso 5 y la tabla")
    p.add_argument("--salida", type=Path, default=RESULTADOS, help="carpeta de resultados")
    args = p.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)

    # 1. Uniformes
    u = inversa.generar_uniformes(args.n, args.semilla)
    print(f"[1] Uniformes U(0,1): N = {len(u)}, semilla = {args.semilla}")
    print(f"    media = {inversa.media(u):.6f} (teórica 0.500000), "
          f"varianza = {inversa.varianza(u):.6f} (teórica {1 / 12:.6f})")
    graficar_uniformes(u, args.salida / "histograma_uniformes.png")

    # 2. Transformada inversa
    x = inversa.transformada_inversa_exponencial(u, args.lam)
    print(f"[2] Transformada inversa con λ = {args.lam}")
    print("    primeros 10 valores de X:", ", ".join(f"{v:.4f}" for v in x[:10]))
    print(f"    cantidad de datos generados: {len(x)}")

    # 3. Histograma y curva teorica
    graficar_exponencial(x, args.lam, args.salida / "histograma_exponencial.png")

    # 4. Comparacion de medidas
    m_exp, v_exp = inversa.media(x), inversa.varianza(x)
    m_teo, v_teo = inversa.media_teorica(args.lam), inversa.varianza_teorica(args.lam)
    print("[4] Comparación de estadísticos")
    print(f"    media:    experimental = {m_exp:.6f}, teórica = {m_teo:.6f}, "
          f"error = {inversa.error_porcentual(m_exp, m_teo):.4f} %")
    print(f"    varianza: experimental = {v_exp:.6f}, teórica = {v_teo:.6f}, "
          f"error = {inversa.error_porcentual(v_exp, v_teo):.4f} %")

    # 5. Varios lambda
    graficar_comparacion(u, args.lambdas, args.salida / "comparacion_lambdas.png")

    # 6. Tabla de resultados
    filas = inversa.filas_resultados(args.lambdas, args.n, args.semilla)
    (args.salida / "resultados.csv").write_text(inversa.a_csv(filas), encoding="utf-8")
    (args.salida / "resultados.md").write_text(inversa.a_markdown(filas), encoding="utf-8")
    print("[6] Tabla de resultados:")
    print(inversa.a_markdown(filas), end="")

    # Extra: el error baja al aumentar N (promedio de 30 semillas por N)
    errores = inversa.errores_por_tamano(args.lam, TAMANOS_ERROR, args.semilla)
    (args.salida / "error_vs_n.csv").write_text(
        inversa.a_csv(errores, COLUMNAS_ERROR), encoding="utf-8")
    (args.salida / "error_vs_n.md").write_text(
        inversa.a_markdown(errores, COLUMNAS_ERROR), encoding="utf-8")
    graficar_error_vs_n(errores, args.salida / "error_vs_n.png")
    print("[extra] Error porcentual medio frente a N:")
    print(inversa.a_markdown(errores, COLUMNAS_ERROR), end="")
    print(f"Archivos escritos en {args.salida}")


if __name__ == "__main__":
    main()
