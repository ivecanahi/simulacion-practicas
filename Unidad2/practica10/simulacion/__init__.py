"""Simulación de distribuciones de probabilidad (APE 010).

Los módulos se agrupan así:

- ``acotadas``, ``esperas`` y ``otras``: una estrategia de muestreo por
  distribución, con su modelo teórico de SciPy.
- ``distribuciones``: catálogo único de las nueve distribuciones.
- ``tabla``: tabla comparativa y exportación a CSV.
- ``graficos``: histograma, densidad o masa y medias de cada distribución.
- ``ejecucion``: recorrido completo con una sola semilla.
"""

# Semilla y tamaño de muestra que garantizan la reproducibilidad del estudio.
SEMILLA = 12345
CANTIDAD = 10_000
