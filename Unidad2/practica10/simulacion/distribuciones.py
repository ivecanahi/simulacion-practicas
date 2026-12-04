"""Catálogo único de las nueve distribuciones del estudio.

Agrupar los tres módulos en un solo catálogo evita que ``ejecucion`` conozca el
orden de importación y deja un único punto donde agregar una distribución.
"""

from .acotadas import DISTRIBUCIONES as ACOTADAS
from .acotadas import M_BETA, M_TRIANGULAR
from .esperas import DISTRIBUCIONES as ESPERAS
from .otras import DISTRIBUCIONES as OTRAS

# El orden del diccionario define el orden del CSV y de los gráficos.
CATALOGO = {**ACOTADAS, **ESPERAS, **OTRAS}

# Envolvente M de las estrategias por aceptación-rechazo; la tasa teórica es 1/M.
ENVOLVENTES = {
    "Beta(2, 3)": M_BETA,
    "Triangular(0, 0.5, 1)": M_TRIANGULAR,
}
