# Tiempos de espera: Exponencial, Erlang y Gamma

> Código: [`simulacion/esperas.py`](../simulacion/esperas.py).

Este módulo define tres estrategias de muestreo de tiempos de espera no
negativos con la **misma escala 2**, de modo que la única diferencia entre
ellas sea la **forma**: 1 (entera), 3 (entera) y 2.5 (no entera).

## Instalación

```bash
python -m pip install numpy scipy
```

## Interfaz pública

`esperas.DISTRIBUCIONES` es un diccionario que asocia el nombre visible de cada
distribución con un par `(modelo, muestrear)`:

```python
import numpy as np
from esperas import DISTRIBUCIONES

rng = np.random.default_rng(12345)
for nombre, (modelo, muestrear) in DISTRIBUCIONES.items():
    muestras, intentos = muestrear(rng, 10_000)
    print(nombre, modelo.mean(), modelo.var(), intentos)
```

- `modelo`: modelo teórico congelado de `scipy.stats`, con `mean()` y `var()`
  teóricas.
- `muestrear(rng, n) -> (muestras, intentos)`: dibuja `n` observaciones usando
  el generador `rng` del llamador (nunca un estado global) y devuelve el arreglo
  de muestras y el número de intentos de aceptación-rechazo. Como las tres
  estrategias usan **muestreo directo**, `intentos` es siempre `None`.

| Nombre | Modelo | Forma | Escala | Media | Varianza |
| --- | --- | --- | --- | --- | --- |
| `Exponencial(escala 2)` | `scipy.stats.expon(scale=2)` | 1 | 2 | 2 | 4 |
| `Erlang(forma 3, escala 2)` | `scipy.stats.erlang(a=3, scale=2)` | 3 | 2 | 6 | 12 |
| `Gamma(forma 2.5, escala 2)` | `scipy.stats.gamma(a=2.5, scale=2)` | 2.5 | 2 | 5 | 10 |

## Métodos de muestreo

- **Exponencial(escala 2):** muestreo con `rng.exponential(scale=2, size=n)`.
- **Erlang(forma 3, escala 2):** suma de tres exponenciales independientes de
  escala 2, una por cada etapa entera de la forma; no se descarta ninguna
  observación.
- **Gamma(forma 2.5, escala 2):** muestreo con
`rng.gamma(shape=2.5, scale=2, size=n)`, válido para forma no entera.

El módulo no implementa un algoritmo propio de aceptación-rechazo ni tiene
acceso a los intentos internos de NumPy. Por eso **no declara `M` ni tasa de
aceptación**: para estas estrategias se registra como no aplicable.

## Aplicaciones informáticas

- **Exponencial:** simular el tiempo entre llegadas de solicitudes a un servidor
  web o de clientes a una cola de atención (proceso de Poisson), para
  dimensionar la capacidad.
- **Erlang (forma 3):** modelar el tiempo de servicio de una tarea que pasa por
  tres etapas consecutivas de igual escala, por ejemplo un pipeline de
  validación, transformación y carga en un sistema de datos.
- **Gamma (forma 2.5):** representar el tiempo de restauración de un servicio
  después de una caída cuando los datos sugieren una espera asimétrica con una
  dispersión relativa menor que la de una exponencial.

## Pruebas

```bash
python -m unittest discover -v
```

Las pruebas verifican el catálogo público, las 10 000 observaciones no negativas
con `intentos is None`, la coherencia de media y varianza teóricas (2/4, 6/12 y
5/10) y la reproducibilidad con el generador del llamador.
