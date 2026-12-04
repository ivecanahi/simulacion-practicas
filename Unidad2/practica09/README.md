# Práctica 9: Generación de variables aleatorias con el método de aceptación-rechazo de Von Neumann (Python)

## Objetivo

Implementar y analizar el método de aceptación-rechazo para generar variables aleatorias
que sigan una distribución objetivo `f(x)`, usando una distribución propuesta `g(x)`.
Se visualizan los valores aceptados y rechazados, se calcula la eficiencia del método y se
compara con la teórica. La práctica se implementa solo en **Python**, con semilla fija (42).

## Teoría

Distribución objetivo, propuesta y constante de aceptación (caso principal de la guía):

```
f(x) = 2x,   0 ≤ x ≤ 1        (objetivo)
g(x) = 1,    0 ≤ x ≤ 1        (propuesta uniforme)
M = max f(x)/g(x) = 2         (se exige f(x) ≤ M·g(x))
```

Algoritmo (se repite `N` veces, donde `N` es el número de candidatos generados):

```
1. X ~ U(0,1)  (candidato, proviene de g)
2. U ~ U(0,1)
3. R = f(X) / (M · g(X))        para f = 2x: R = X
4. si U ≤ R: se acepta X; si no, se rechaza
```

Eficiencia, con `NA` candidatos aceptados y `NG = N` candidatos generados:

```
E  = (NA / NG) · 100            (experimental)
ET = (1 / M) · 100              (teórica: cada candidato se acepta con probabilidad 1/M)
```

Actividad complementaria: `f(x) = 3x²` en `[0, 1]`, con `g(x) = 1`, `M = 3`, criterio
`U ≤ X²` y `ET = 33.33 %`.

Valores teóricos usados para validar la muestra aceptada:

| Densidad | Media | Varianza | Acumulada (prueba KS) |
|---|---|---|---|
| `2x` | 2/3 | 1/18 | `x²` |
| `3x²` | 3/4 | 3/80 | `x³` |

Convenciones del código:

- Los uniformes se generan en `[0, 1)` con `numpy.random.default_rng(semilla)`.
- **Política de semilla:** cada simulación crea su propio generador con la misma semilla
  (42). Por tanto cada `N` es independiente de los demás y toda la ejecución es reproducible.
- La frontera `U = R` se acepta (`U ≤ R`).
- La varianza experimental es **muestral** (divisor `N − 1`).
- Error porcentual: `|experimental − teórico| / |teórico| · 100`.
- `diferencia_pct` = `E − ET`, en puntos porcentuales (con signo).
- Entradas inválidas (`N ≤ 0`, `M ≤ 0` o no finita, `M < max f/g`) lanzan `ValueError` en el
  módulo y terminan con código 2 y un mensaje de uso en la línea de comandos.

## Cómo ejecutar

Todos los comandos se ejecutan desde la carpeta `practica09/`. Requiere Python 3.11+.

```bash
# 1) Entorno virtual y dependencias
uv venv .venv && uv pip install -r requirements.txt --python .venv/bin/python
# alternativa: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 2) Pruebas
.venv/bin/python -m pytest python -q

# 3) Ejecución: imprime las tablas y genera results/ (PNG, CSV y Markdown)
.venv/bin/python python/main.py
.venv/bin/python python/main.py --n 1000 5000 10000 --semilla 42 --m-extra 4   # opciones explícitas
```

## Resultados

Semilla 42. Tablas en `results/resultados_2x.*` y `results/resultados_3x2.*`.

**f(x) = 2x, g(x) = 1, M = 2, ET = 50 %**

| N | Aceptados | Rechazados | Eficiencia (%) | Diferencia vs. teórica (pp) |
|---|---|---|---|---|
| 1 000 | 491 | 509 | 49.1000 | −0.9000 |
| 5 000 | 2 490 | 2 510 | 49.8000 | −0.2000 |
| 10 000 | 4 944 | 5 056 | 49.4400 | −0.5600 |

**f(x) = 3x², g(x) = 1, M = 3, ET = 33.33 %**

| N | Aceptados | Rechazados | Eficiencia (%) | Diferencia vs. teórica (pp) |
|---|---|---|---|---|
| 1 000 | 320 | 680 | 32.0000 | −1.3333 |
| 5 000 | 1 624 | 3 376 | 32.4800 | −0.8533 |
| 10 000 | 3 347 | 6 653 | 33.4700 | 0.1367 |

**Validación de la muestra aceptada** (`results/validacion.*`; la prueba KS compara con la
acumulada teórica y `p > 0.05` indica que no se rechaza el ajuste):

| Densidad | N | Aceptados | Media (teórica / exp.) | Error media (%) | Varianza (teórica / exp.) | Error varianza (%) | KS D | KS p |
|---|---|---|---|---|---|---|---|---|
| 2x | 1 000 | 491 | 0.6667 / 0.6659 | 0.1157 | 0.0556 / 0.0556 | 0.0944 | 0.0265 | 0.8718 |
| 2x | 5 000 | 2 490 | 0.6667 / 0.6613 | 0.8069 | 0.0556 / 0.0566 | 1.8116 | 0.0223 | 0.1649 |
| 2x | 10 000 | 4 944 | 0.6667 / 0.6664 | 0.0457 | 0.0556 / 0.0557 | 0.2119 | 0.0077 | 0.9286 |
| 3x² | 1 000 | 320 | 0.7500 / 0.7670 | 2.2614 | 0.0375 / 0.0313 | 16.4756 | 0.0601 | 0.1899 |
| 3x² | 5 000 | 1 624 | 0.7500 / 0.7516 | 0.2159 | 0.0375 / 0.0371 | 1.0379 | 0.0142 | 0.8960 |
| 3x² | 10 000 | 3 347 | 0.7500 / 0.7472 | 0.3694 | 0.0375 / 0.0370 | 1.3560 | 0.0152 | 0.4161 |

**Eficiencia frente a N** (una simulación por N, misma semilla; `results/eficiencia_vs_n.*`):

| N | E para 2x (%) | ET (%) | E para 3x² (%) | ET (%) |
|---|---|---|---|---|
| 100 | 51.0000 | 50 | 34.0000 | 33.33 |
| 500 | 51.6000 | 50 | 33.4000 | 33.33 |
| 1 000 | 49.1000 | 50 | 32.0000 | 33.33 |
| 5 000 | 49.8000 | 50 | 32.4800 | 33.33 |
| 10 000 | 49.4400 | 50 | 33.4700 | 33.33 |
| 50 000 | 49.9660 | 50 | 33.6300 | 33.33 |
| 100 000 | 50.2290 | 50 | 33.5150 | 33.33 |
| 1 000 000 | 49.9942 | 50 | 33.3337 | 33.33 |

**Experimento extra: efecto de una cota M peor.** Misma densidad `f(x) = 2x` pero con
`M = 4` en lugar de `M = 2` (criterio `U ≤ X/2`, `ET = 25 %`). La muestra aceptada sigue
siendo válida, pero se desperdicia más trabajo (`results/extra_m4_2x.*`):

| N | Aceptados | Rechazados | Eficiencia (%) | Diferencia vs. teórica (pp) |
|---|---|---|---|---|
| 1 000 | 232 | 768 | 23.2000 | −1.8000 |
| 5 000 | 1 221 | 3 779 | 24.4200 | −0.5800 |
| 10 000 | 2 460 | 7 540 | 24.6000 | −0.4000 |

Figuras (en `results/`):

- `histograma_2x.png`, `histograma_3x2.png`: histograma de los aceptados (densidad
  normalizada) con la curva `f(x)`, un panel por cada `N`.
- `dispersion_2x.png`, `dispersion_3x2.png`: candidatos `(x, u·M·g(x))` con `N = 10 000`;
  los aceptados quedan bajo la curva `f(x)` y los rechazados sobre ella.
- `eficiencia_vs_n.png`: eficiencia experimental frente a `N` con las líneas teóricas.
- `extra_m4_dispersion_2x.png`: dispersión del experimento extra (`M = 4`).

## Interpretación

- **Eficiencia y M.** La eficiencia experimental oscila alrededor de `1/M`: 50 % para
  `f = 2x` y 33.33 % para `f = 3x²`. Con `N = 10 000` las diferencias son de 0.56 y 0.14
  puntos porcentuales. Cada candidato se acepta con probabilidad `1/M`, así que el número de
  aceptados es binomial y su desviación típica relativa es del orden de `1/√N`.
- **Precisión y N.** Al aumentar `N` la eficiencia se acerca a la teórica de forma
  irregular (con una sola semilla, `N = 5 000` puede quedar más lejos que `N = 1 000`
  por azar), pero con `N = 1 000 000` la diferencia es de 0.0058 y 0.0004 puntos
  porcentuales. Lo mismo ocurre con media y varianza de la muestra aceptada: con pocos
  aceptados (320 para `3x²` con `N = 1 000`) la varianza se desvía un 16 %, y con miles baja
  a cerca del 1 %. La prueba KS no rechaza el ajuste en ningún caso.
- **Por qué hay rechazos.** El candidato `X` sale de `g` (uniforme), que asigna la misma
  densidad a todo el intervalo, mientras que `f` es pequeña cerca de 0 y grande cerca de 1.
  El criterio `U ≤ f(X)/(M·g(X))` descarta candidatos en las zonas donde `g` sobreestima a
  `f`, y así la muestra aceptada reproduce la forma de `f` (se ve en los histogramas y en las
  dispersiones: los rechazados llenan el área entre la curva y la altura `M`).
- **Efecto de M y de la propuesta.** `M` debe cumplir `f ≤ M·g`; si es menor el método no es
  válido (el programa lo rechaza). Una `M` más grande de lo necesario sigue siendo correcta
  pero cuesta eficiencia: con `M = 4` la eficiencia baja de 50 % a 25 %, es decir, hay que
  generar el doble de candidatos para la misma cantidad de aceptados. Para `f = 3x²` la
  propuesta uniforme exige `M = 3` y rinde solo 33.33 %; cuanto más se parezca `g` a `f`,
  más cerca de 1 estará `M` y más alta será la eficiencia.

## Estructura

```
practica09/
├── python/
│   ├── aceptacion_rechazo.py        # funciones puras: objetivos, criterio, simulación,
│   │                                #   eficiencia, validación de la muestra, tablas CSV/Markdown
│   ├── main.py                      # orquestación, gráficos (matplotlib, Agg) y validación de la CLI
│   └── tests/
│       └── test_aceptacion_rechazo.py   # pruebas pytest (51)
├── results/
│   ├── resultados_2x.*  resultados_3x2.*       # tablas principales (.csv / .md)
│   ├── validacion.*                            # media, varianza y KS
│   ├── eficiencia_vs_n.*                       # tabla y gráfico de eficiencia frente a N
│   ├── extra_m4_2x.*                           # experimento extra con M = 4
│   ├── histograma_2x.png  histograma_3x2.png
│   ├── dispersion_2x.png  dispersion_3x2.png
│   └── eficiencia_vs_n.png  extra_m4_dispersion_2x.png
├── requirements.txt                 # numpy, matplotlib, scipy, pytest
├── .gitignore
└── ape_guia simulacion semana 9.pdf
```
