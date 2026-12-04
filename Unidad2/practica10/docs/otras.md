# Otras distribuciones: Poisson, Johnson SU y Normal

> Código: [`simulacion/otras.py`](../simulacion/otras.py).

Tres estrategias con la misma interfaz que `simulacion/esperas.py`: `otras.DISTRIBUCIONES`
asocia cada nombre con `(modelo, muestrear)`, y `muestrear(rng, n)` devuelve
`(muestras, intentos)` usando el generador del llamador.

| Nombre | Modelo | Tipo | Media | Varianza |
| --- | --- | --- | --- | --- |
| `Poisson(media 4)` | `scipy.stats.poisson(mu=4)` | discreta | 4 | 4 |
| `Johnson SU(a 1, b 2)` | `scipy.stats.johnsonsu(a=1, b=2)` | continua, asimétrica | ≈ -0.59 | ≈ 0.42 |
| `Normal(0, 1)` | `scipy.stats.norm(0, 1)` | continua, simétrica | 0 | 1 |

## Por qué cada modelo

- **Poisson:** cuenta eventos (enteros ≥ 0) en un intervalo; es discreta, por eso
  se grafica su masa (`modelo.pmf`) y no una densidad.
- **Johnson SU:** continua y asimétrica con colas pesadas; ajusta datos que una
  normal no representa.
- **Normal:** continua y simétrica; es la referencia para errores de medición y
  sumas de muchos efectos pequeños.

Para graficar, `hasattr(modelo, "pmf")` identifica la discreta; las continuas
tienen `pdf`.

## Métodos de muestreo

- **Poisson:** `rng.poisson(lam=4, size=n)`.
- **Johnson SU:** NumPy no la trae; se transforma una normal estándar `Z` con
  `X = sinh((Z - 1) / 2)`.
- **Normal:** `rng.normal(0, 1, size=n)`.

Los tres son muestreo directo: no declaran `M`, `intentos` es `None` y la tasa de
aceptación es «no aplica».

## Aplicaciones informáticas

- **Poisson:** solicitudes por segundo que llegan a un servidor, o errores por
  bloque en una transmisión.
- **Johnson SU:** tiempos de respuesta o consumo de CPU con asimetría y colas
  pesadas que se ajustan a datos medidos.
- **Normal:** ruido de medición en sensores y latencias agregadas de muchas
  etapas independientes.

## Pruebas

```bash
python -m unittest test_otras -v
```

Verifican el catálogo, 10 000 observaciones con `intentos is None`, enteros no
negativos en Poisson, coherencia de media y varianza con el modelo, ajuste de
Johnson con Kolmogorov-Smirnov y reproducibilidad con la semilla.
