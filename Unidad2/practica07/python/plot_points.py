"""Dispersion ilustrativa del experimento de Monte Carlo (ayudante de graficos).

Dibuja los primeros puntos que produce el LCG compartido en el cuadrado
unitario, coloreados segun caigan dentro o fuera del cuarto de circulo. Sirve
para la figura del informe: muestra de forma visual por que pi ~= 4 * Nc / N.
Ejecutar desde la raiz de ape7:  .venv/bin/python python/plot_points.py
Salida: results/points_scatter.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lcg import DEFAULT_SEED, Lcg  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUTPUT = os.path.join(ROOT, "results", "points_scatter.png")
POINTS = 2000  # suficientes para ver la forma del arco sin saturar el grafico


def sample_points(n: int, seed: int = DEFAULT_SEED) -> list[tuple[float, float, bool]]:
    """Devuelve n tuplas (x, y, dentro) generadas igual que en count_inside.

    Mismo orden (x primero, luego y) y misma prueba x^2 + y^2 <= 1, por lo que
    la cantidad de puntos "dentro" coincide con Nc de count_inside(n, seed).
    """
    lcg = Lcg(seed)
    points = []
    for _ in range(n):
        x = lcg.next_double()
        y = lcg.next_double()
        points.append((x, y, x * x + y * y <= 1.0))
    return points


def main() -> None:
    # matplotlib se importa aqui (y no arriba) para que las pruebas de
    # sample_points no dependan de tener un backend grafico disponible.
    import matplotlib

    matplotlib.use("Agg")  # backend sin ventana: solo escribe el archivo PNG
    import matplotlib.pyplot as plt

    points = sample_points(POINTS)
    inside = [(x, y) for x, y, ok in points if ok]
    outside = [(x, y) for x, y, ok in points if not ok]

    fig, ax = plt.subplots(figsize=(5.2, 5.2))
    ax.scatter(*zip(*inside), s=5, color="#2a6fbb", label=f"Dentro (Nc = {len(inside)})")
    ax.scatter(*zip(*outside), s=5, color="#d9822b", label=f"Fuera ({len(outside)})")
    # Arco de la circunferencia unitaria en el primer cuadrante (theta de 0 a pi/2).
    theta = [i * (math.pi / 2) / 200 for i in range(201)]
    ax.plot([math.cos(t) for t in theta], [math.sin(t) for t in theta], color="black", linewidth=1.2)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_title(f"Primeros {POINTS} puntos (semilla {DEFAULT_SEED})")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False)
    fig.tight_layout()
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    fig.savefig(OUTPUT, dpi=150)
    plt.close(fig)
    print(f"escrito {OUTPUT} (estimacion de pi con estos puntos: {4 * len(inside) / POINTS})")


if __name__ == "__main__":
    main()
