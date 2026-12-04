# Tabla comparativa de distribuciones

> Código: [`simulacion/tabla.py`](../simulacion/tabla.py).

`comparar(resultados, *, ruta_csv=None) -> pd.DataFrame` calcula estadísticas
para muestras ya generadas de distribuciones continuas o discretas. Acepta
subconjuntos del catálogo, conserva el orden de entrada y deja las muestras
intactas. Jaime Landázuri, líder del grupo, confirmó la firma de `comparar()`,
la estructura de entrada y el formato de las tasas como proporciones.

## Datos de entrada

`resultados` es un diccionario ordenado por inserción. Cada nombre de distribución
identifica un registro con estos campos.

| Campo | Contenido |
| --- | --- |
| `modelo` | Modelo teórico congelado de SciPy con `mean()`, `var()` y `std()`. |
| `muestras` | Vector unidimensional y no vacío de enteros o flotantes finitos. |
| `intentos` | `None` para muestreo directo. Para aceptación-rechazo, entero positivo que cuenta las propuestas y es al menos igual al número de muestras. |
| `M` | Constante real finita, mayor o igual a 1, obligatoria para aceptación-rechazo. En muestreo directo puede omitirse o ser `None`. |

La función lanza `KeyError` si falta `modelo`, `muestras` o `intentos`, y
`ValueError` si las muestras o los datos de aceptación incumplen el contrato.

## Cálculos y exportación

El modelo SciPy aporta la media, la varianza y la desviación estándar teóricas.
NumPy calcula la media experimental con `np.mean`, la varianza con
`np.var(muestras, ddof=0)` y la desviación estándar con `np.std(muestras, ddof=0)`.
El divisor es el tamaño de la muestra porque se describe el conjunto de valores
generados en cada ejecución, según el criterio de la práctica.

En aceptación-rechazo estándar con propuesta normalizada, la tasa teórica es
`1 / M` y la experimental es `len(muestras) / intentos`. Se expresan como
proporciones entre 0 y 1. Por ejemplo, `0.5` equivale al 50 %. En muestreo directo
ambas celdas contienen el literal `no aplica`.

Si se indica `ruta_csv`, Pandas escribe la tabla en UTF-8 con `index=False` y sin
redondeo explícito. La función siempre devuelve el `DataFrame`. El CSV tiene una
fila por distribución. Empieza con `Distribución`, seguida de los pares teórico y
experimental de media, varianza, desviación estándar y tasa de aceptación, en ese
orden.

## Ejemplo con las nueve estrategias

Los catálogos de `acotadas`, `esperas` y `otras` exponen las nueve estrategias
disponibles. El ejemplo y la prueba recorren los catálogos en ese orden y
respetan su orden interno. El orden definitivo de T5 queda pendiente.

```python
import numpy as np

from simulacion import acotadas, esperas, otras
from simulacion.tabla import comparar

envolventes = {
    "Beta(2, 3)": acotadas.M_BETA,
    "Triangular(0, 0.5, 1)": acotadas.M_TRIANGULAR,
}
rng = np.random.default_rng(12345)
resultados = {}
for modulo in (acotadas, esperas, otras):
    for nombre, (modelo, muestrear) in modulo.DISTRIBUCIONES.items():
        muestras, intentos = muestrear(rng, 10_000)
        registro = dict(modelo=modelo, muestras=muestras, intentos=intentos)
        if nombre in envolventes:
            registro["M"] = envolventes[nombre]
        resultados[nombre] = registro

tabla = comparar(resultados)
```

`M_BETA` y `M_TRIANGULAR` valen `2.0` en `simulacion/acotadas.py`, así que las dos tasas
teóricas son `0.5`. Para las siete estrategias directas se conserva
`intentos=None` y se omite `M`.

La ejecución integrada ya está en `simulacion/ejecucion.py`: genera las muestras una
sola vez y comparte los mismos arreglos entre la tabla y las gráficas. `main.py` solo
llama a `ejecutar()`. La evidencia de T4 quedó enlazada en el Issue #4.

## Pruebas

La prueba de integración exporta y relee un CSV temporal de nueve filas y nueve
columnas. Verifica los momentos de SciPy y NumPy, las tasas, la conservación de
las muestras y la igualdad exacta de las tablas tras dos simulaciones con la
misma semilla y orden. Para Beta y Triangular se permite una diferencia de hasta
dos puntos porcentuales respecto al 50 %. Con 10 000 aceptaciones, este margen
equivale a unos 5,7 errores estándar bajo el modelo de intentos binomial negativo.

```bash
python -m unittest test_salida.TestIntegracionCompleta -v
python -m unittest discover -v
```
