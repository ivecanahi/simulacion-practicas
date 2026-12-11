# ape10-simulacion

APE 010 · Simulación (Unidad 2): análisis y generación computacional de distribuciones de probabilidad.

Copia del trabajo grupal, tomada de [Jaimewww/ape10-simulacion](https://github.com/Jaimewww/ape10-simulacion) (`main` tras el PR #13, más la rama `feat/puntos-lanzados`, commit `90d8ed8`).

El programa genera 10 000 muestras de nueve distribuciones con semilla fija, compara las
medidas experimentales (media, varianza y desviación estándar) con las teóricas y produce
un gráfico por distribución con su densidad o masa teórica y las dos medias. Las
distribuciones por aceptación-rechazo registran además su tasa de aceptación.

## Inicio rápido

```bash
python -m pip install -r requirements.txt
python main.py                      # muestra las tablas y genera resultados.csv y graficos/*.png
python -m unittest discover -v      # ejecuta las pruebas
```

## Estructura

```text
main.py                     punto de entrada: python main.py
requirements.txt            dependencias verificadas
simulacion/
  __init__.py               semilla y tamaño de muestra
  distribuciones.py         catálogo único de las nueve distribuciones
  acotadas.py               Uniforme, Beta y Triangular
  esperas.py                Exponencial, Erlang y Gamma
  otras.py                  Poisson, Johnson SU y Normal
  tabla.py                  comparar(): tabla comparativa y CSV
  consola.py                formatear_tabla(): salida ordenada en la terminal
  graficos.py               graficar(): histograma o masa, densidad y medias
  ejecucion.py              ejecutar(): muestras, tabla y gráficos
tests/                      una prueba por módulo y la ejecución integrada
docs/                       explicación de cada módulo y de la tabla
```

`python main.py` calcula las muestras una sola vez y las reutiliza en las tablas y en los
gráficos, así que ambas salidas describen exactamente los mismos datos. Los archivos
`resultados.csv` y `graficos/` son salidas generadas; en este repositorio se incluye la ejecución con la semilla 12345 como evidencia.

### Puntos lanzados

La terminal muestra, para cada distribución, cuántos puntos se lanzaron para
obtener las 10 000 muestras finales. Beta y Triangular cuentan todas las
propuestas, incluidas las rechazadas. Erlang cuenta tres sorteos exponenciales
por muestra; los demás métodos directos cuentan un sorteo por muestra. No se
cuentan los sorteos internos de NumPy ni el valor auxiliar que decide si una
propuesta se acepta. Un guion (—) indica que no aplica el rechazo.

## Distribuciones

| Distribución | Parámetros | Módulo |
| --- | --- | --- |
| Uniforme | intervalo [0, 1) | `simulacion/acotadas.py` |
| Beta | α = 2, β = 3 | `simulacion/acotadas.py` |
| Triangular | mín 0, moda 0.5, máx 1 | `simulacion/acotadas.py` |
| Exponencial | escala 2 | `simulacion/esperas.py` |
| Erlang | forma 3, escala 2 | `simulacion/esperas.py` |
| Gamma | forma 2.5, escala 2 | `simulacion/esperas.py` |
| Poisson | media 4 | `simulacion/otras.py` |
| Johnson SU | forma a = 1 y b = 2, localización 0, escala 1 | `simulacion/otras.py` |
| Normal | media 0, desviación 1 | `simulacion/otras.py` |

Las tres distribuciones de tiempos de espera comparten la escala 2 para aislar el efecto
de la forma. La documentación de cada módulo está en `docs/`.

## Contrato de muestreo

Cada módulo de distribuciones expone `DISTRIBUCIONES`, un diccionario
`nombre -> (modelo, muestrear)`:

- `modelo`: modelo teórico de `scipy.stats`, del que salen las medidas teóricas.
- `muestrear(rng, n) -> (muestras, intentos)`: usa solo el generador `rng` recibido.
  `intentos` es el número de propuestas en aceptación-rechazo y `None` en muestreo directo.

Para agregar una distribución basta con registrarla en su módulo: el catálogo, la tabla y
los gráficos la toman sin cambios.

## Reproducibilidad

- Semilla `12345` y 10 000 muestras por distribución (`simulacion/__init__.py`).
- Un único generador para las nueve distribuciones, en el orden del catálogo.
- Varianza y desviación estándar experimentales con `ddof = 0`.
- Tasa de aceptación: teórica `1 / M` y experimental `n / intentos`. Uniforme, Exponencial,
  Erlang, Gamma, Poisson, Johnson SU y Normal usan muestreo directo y figuran como
  «no aplica».

## Resultados de referencia

Ejecución con la semilla fijada. Las medidas teóricas y experimentales se comparan en
`resultados.csv`; la tolerancia de aceptación para Beta y Triangular es el 50 % teórico
con `M = 2`.

| Distribución | Media teórica | Media experimental | Aceptación experimental |
| --- | ---: | ---: | ---: |
| Uniforme(0, 1) | 0.500000 | 0.495945 | no aplica |
| Beta(2, 3) | 0.400000 | 0.398092 | 49.47 % |
| Triangular(0, 0.5, 1) | 0.500000 | 0.496308 | 49.20 % |
| Exponencial(escala 2) | 2.000000 | 1.989425 | no aplica |
| Erlang(forma 3, escala 2) | 6.000000 | 5.972169 | no aplica |
| Gamma(forma 2.5, escala 2) | 5.000000 | 4.989418 | no aplica |
| Poisson(media 4) | 4.000000 | 4.012900 | no aplica |
| Johnson SU(a 1, b 2) | -0.590478 | -0.584787 | no aplica |
| Normal(0, 1) | 0.000000 | -0.006633 | no aplica |

## Pruebas

`python -m unittest discover -v` ejecuta las pruebas de cada módulo y de la ejecución
integrada. Las de `tests/test_ejecucion.py` verifican que `main.py` produzca nueve filas,
nueve gráficos y que dos ejecuciones con la misma semilla generen la misma tabla.

## Trabajo en equipo

El proyecto se dividió en cinco tareas (T1 a T5), cada una con su issue, su rama
`feat/ape10-*` y su pull request revisado antes de integrarse a `main`:

| Tarea | Contenido | Responsable |
| --- | --- | --- |
| T1 | Distribuciones acotadas: Uniforme, Beta y Triangular | Victor Roa |
| T2 | Tiempos de espera: Exponencial, Erlang y Gamma | Jaime Landázuri |
| T3 | Poisson, Johnson SU y Normal | Ivett Zaragocin |
| T4 | Tabla comparativa y exportación CSV | Martina Maldonado |
| T5 | Gráficos y ejecución integrada | Domenica Rojas |
