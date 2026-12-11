"""Presentación en consola de las tablas de simulación."""

from . import CANTIDAD, SEMILLA

_MEDIDAS = (
    ("Media", "Media teórica", "Media experimental"),
    ("Varianza", "Varianza teórica", "Varianza experimental"),
    ("Desv. estándar", "Desviación estándar teórica", "Desviación estándar experimental"),
)
_TASA_TEORICA = "Tasa de aceptación teórica"
_TASA_EXPERIMENTAL = "Tasa de aceptación experimental"
_UMBRAL_TASA = 0.01  # diferencia de aceptación (1 punto porcentual) que se marca en verde

_ESTILOS = {"negrita": "1", "cian": "36", "verde": "32", "amarillo": "33", "tenue": "2"}


def _estilo(texto, nombre, color):
    return f"\033[{_ESTILOS[nombre]}m{texto}\033[0m" if color else texto


def _caja(encabezados, filas, color, subtitulos=None, estilo_celda=None):
    """Dibuja una tabla con bordes; la primera columna va a la izquierda y el resto centrado."""
    encabezado = [encabezados] + ([subtitulos] if subtitulos else [])
    anchos = [max(len(f[i]) for f in [*encabezado, *filas]) for i in range(len(encabezados))]

    def borde(izq, medio, der):
        return izq + medio.join("─" * (a + 2) for a in anchos) + der

    def linea(celdas, estilos=None):
        partes = []
        for i, (celda, ancho) in enumerate(zip(celdas, anchos)):
            texto = celda.ljust(ancho) if i == 0 else celda.center(ancho)
            partes.append(f" {_estilo(texto, estilos[i], color) if estilos and estilos[i] else texto} ")
        return "│" + "│".join(partes) + "│"

    salida = [borde("┌", "┬", "┐"), linea(encabezados, ["negrita"] * len(anchos))]
    if subtitulos:
        salida.append(linea(subtitulos, ["tenue"] * len(anchos)))
    salida.append(borde("├", "┼", "┤"))
    for indice, fila in enumerate(filas):
        estilos = estilo_celda(indice) if estilo_celda else None
        salida.append(linea(fila, estilos))
    salida.append(borde("└", "┴", "┘"))
    return "\n".join(salida)


def formatear_tabla(tabla, color=False):
    """Devuelve el texto de la comparación teórico/experimental y las tasas de aceptación."""
    filas = [
        [fila["Distribución"]]
        + [f"{fila[t]:>8.4f} / {fila[e]:>8.4f}" for _, t, e in _MEDIDAS]
        for _, fila in tabla.iterrows()
    ]
    medidas = _caja(
        ["Distribución"] + [nombre for nombre, _, _ in _MEDIDAS],
        filas,
        color,
        subtitulos=[""] + ["teórica / experimental"] * len(_MEDIDAS),
        estilo_celda=lambda i: ["negrita"] + [None] * len(_MEDIDAS),
    )

    con_aceptacion = [f for _, f in tabla.iterrows() if f[_TASA_TEORICA] != "no aplica"]
    tasas = [
        [f["Distribución"], f"{f[_TASA_TEORICA]:.2%}", f"{f[_TASA_EXPERIMENTAL]:.2%}",
         f"{f[_TASA_EXPERIMENTAL] - f[_TASA_TEORICA]:+.2%}"]
        for f in con_aceptacion
    ]
    cercanas = [abs(f[_TASA_EXPERIMENTAL] - f[_TASA_TEORICA]) < _UMBRAL_TASA for f in con_aceptacion]
    aceptacion = _caja(
        ["Distribución", "Teórica", "Experimental", "Diferencia"],
        tasas,
        color,
        estilo_celda=lambda i: ["negrita", None, None, "verde" if cercanas[i] else "amarillo"],
    )

    titulo = f"Simulación de distribuciones · {CANTIDAD:,} muestras · semilla {SEMILLA}".replace(",", " ")
    return "\n".join([
        _estilo(titulo, "negrita", color),
        "",
        _estilo("Medidas estadísticas", "cian", color),
        medidas,
        "",
        _estilo("Tasas de aceptación (aceptación-rechazo)", "cian", color),
        aceptacion,
    ])


def formatear_puntos(conteos, color=False):
    """Devuelve la tabla de puntos lanzados y muestras finales por distribución."""
    def numero(valor):
        return "—" if valor is None else f"{valor:,}".replace(",", " ")

    filas = [
        [nombre, numero(lanzados), numero(muestras), numero(rechazados)]
        for nombre, lanzados, muestras, rechazados in conteos
    ]
    return "\n".join([
        _estilo("Puntos lanzados por distribución", "cian", color),
        _caja(
            ["Distribución", "Puntos lanzados", "Muestras finales", "Propuestas rechazadas"],
            filas,
            color,
            estilo_celda=lambda i: ["negrita", None, None, None],
        ),
    ])
