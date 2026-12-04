"""Punto de entrada de la simulación: ``python main.py``."""

import os
import sys

from simulacion.consola import formatear_tabla
from simulacion.ejecucion import DIRECTORIO_GRAFICOS, RUTA_CSV, ejecutar


def main():
    tabla = ejecutar()
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    print(formatear_tabla(tabla, color=color))
    print()
    print(f"CSV generado: {RUTA_CSV}")
    print(f"Gráficos generados: {len(tabla)} en {DIRECTORIO_GRAFICOS}/")


if __name__ == "__main__":
    main()
