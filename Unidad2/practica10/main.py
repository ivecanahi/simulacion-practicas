"""Punto de entrada de la simulación: ``python main.py``."""

import os
import sys

from simulacion.consola import formatear_puntos, formatear_tabla
from simulacion.ejecucion import DIRECTORIO_GRAFICOS, RUTA_CSV, contar_puntos, ejecutar, generar_resultados


def main():
    resultados = generar_resultados()
    tabla = ejecutar(resultados=resultados)
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    print(formatear_tabla(tabla, color=color))
    print()
    print(formatear_puntos(contar_puntos(resultados), color=color))
    print()
    print(f"CSV generado: {RUTA_CSV}")
    print(f"Gráficos generados: {len(tabla)} en {DIRECTORIO_GRAFICOS}/")


if __name__ == "__main__":
    main()
