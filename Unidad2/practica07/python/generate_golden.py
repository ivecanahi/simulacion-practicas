"""Genera los archivos golden de golden/ con la implementacion de Python.

Un archivo por semilla (lcg_seed42.json, lcg_seed2.json y
lcg_seed_max_u64.json): primeros estados, primeros dobles y Nc para cada N.
Las suites de Python y de Java verifican contra estos archivos.

Ojo: como se generan con el propio codigo de Python, solo demuestran que Java
reproduce a Python (paridad), no que el LCG sea correcto; eso lo respaldan los
literales fijos de las pruebas (test_lcg.py / LcgTests.java).

Ejecutar desde la raiz de ape7:  .venv/bin/python python/generate_golden.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lcg import DEFAULT_SEED, Lcg  # noqa: E402
from monte_carlo_pi import N_VALUES, count_inside  # noqa: E402

RAW_OUTPUTS = 5
GOLDEN_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "golden"))

# Semillas con proposito: la de la practica; una pequena distinta; y 2^64-1, con
# el bit alto encendido (en Java es un long negativo: caso de signo/desbordamiento).
HIGH_BIT_SEED = 2**64 - 1
GOLDEN_SEEDS = (DEFAULT_SEED, 2, HIGH_BIT_SEED)
_FILE_NAMES = {HIGH_BIT_SEED: "lcg_seed_max_u64.json"}


def golden_path(seed: int) -> str:
    return os.path.join(GOLDEN_DIR, _FILE_NAMES.get(seed, f"lcg_seed{seed}.json"))


def build_golden(seed: int) -> dict:
    lcg = Lcg(seed)
    states, doubles = [], []
    for _ in range(RAW_OUTPUTS):
        # Se reutiliza el generador tal cual (sin recalcular a mano 2^-53) y
        # se lee el estado resultante, que es el que produjo ese double.
        doubles.append(lcg.next_double())
        states.append(str(lcg.state))  # texto: un uint64 no cabe en un long con signo
    return {
        "seed": seed,
        "states": states,
        "doubles": doubles,
        "nc": {str(n): count_inside(n, seed) for n in N_VALUES},
    }


def main() -> None:
    for seed in GOLDEN_SEEDS:
        path = golden_path(seed)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(build_golden(seed), handle, indent=2)
            handle.write("\n")
        print(f"escrito {path}")


if __name__ == "__main__":
    main()
