"""Estimacion de pi por Monte Carlo usando el LCG compartido con Java.

Idea: el cuarto de circulo de radio 1 dentro del cuadrado unitario [0,1)x[0,1)
ocupa pi/4 del area. Si se lanzan N puntos uniformes (x, y), la fraccion que cae
dentro tiende a pi/4, es decir  pi ~= 4 * Nc / N,  donde Nc es el numero de
puntos con x^2 + y^2 <= 1. Cada corrida reinicia el generador con la misma
semilla, de modo que es reproducible.
"""
import argparse
import math
import time

from lcg import DEFAULT_SEED, Lcg

N_VALUES = (1_000, 10_000, 100_000, 1_000_000)


def count_inside(n: int, seed: int = DEFAULT_SEED) -> int:
    """Devuelve Nc: cuantos de los n puntos caen dentro del cuarto de circulo.

    Cada punto consume dos salidas consecutivas del LCG: primero x, luego y. Java
    hace lo mismo. Lo que importa para la paridad es el emparejamiento (u0,u1),
    (u2,u3), ...: como x^2 + y^2 es simetrica, solo intercambiar los nombres x e y
    no cambiaria Nc, pero emparejar distinto (p. ej. todas las x y luego todas las
    y) si lo cambiaria.
    """
    if n < 0:
        raise ValueError("n debe ser no negativo")
    lcg = Lcg(seed)
    next_double = lcg.next_double  # referencia local: evita buscar el metodo n veces
    inside = 0
    for _ in range(n):
        x = next_double()
        y = next_double()
        # Se compara el cuadrado de la distancia al origen con 1: es equivalente
        # a sqrt(x^2 + y^2) <= 1 pero se evita la raiz.
        if x * x + y * y <= 1.0:
            inside += 1
    return inside


def estimate_pi(n: int, seed: int = DEFAULT_SEED) -> tuple[int, float]:
    """Devuelve (Nc, estimacion de pi) para n puntos."""
    if n < 1:
        # Con n = 0 la formula 4*Nc/n divide entre cero (count_inside(0) si es valido: 0).
        raise ValueError("n debe ser al menos 1 para estimar pi")
    nc = count_inside(n, seed)
    return nc, 4.0 * nc / n


def positive_int(text: str) -> int:
    """Tipo de argparse: entero >= 1 (rechaza 0, negativos y texto)."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' no es un entero") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"n debe ser al menos 1 (recibido {value})")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--n", type=positive_int, nargs="*", default=list(N_VALUES))
    args = parser.parse_args()
    print("n,nc,pi,error,time_ms")
    for n in args.n:
        # perf_counter: reloj monotono de mayor resolucion; mide solo el calculo.
        start = time.perf_counter()
        nc, pi_est = estimate_pi(n, args.seed)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        print(f"{n},{nc},{pi_est!r},{abs(pi_est - math.pi)!r},{elapsed_ms:.3f}")


if __name__ == "__main__":
    main()
