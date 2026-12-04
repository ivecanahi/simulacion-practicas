# Práctica 8: Generación de variables aleatorias con la Transformada Inversa (Python y Java)

## Objetivo

Implementar el método de la Transformada Inversa para generar variables aleatorias
exponenciales a partir de números uniformes U(0,1), y comparar la muestra obtenida con
la distribución teórica (histograma frente a la densidad, media y varianza). La misma
lógica se implementa en **Python** y en **Java**, con semilla fija (42) y `N = 10 000`.

## Teoría

Si `U ~ U(0,1)` y `F` es la función de distribución acumulada de la variable que se
quiere generar, entonces `X = F⁻¹(U)` tiene distribución `F`:

```
X = F_X⁻¹(U)
```

Distribución exponencial de parámetro `λ > 0` (tasa de ocurrencia):

```
f(x) = λ · e^(−λx),   x ≥ 0          (densidad)
F(x) = 1 − e^(−λx)                   (acumulada)
F⁻¹(u) = −ln(1 − u) / λ              (inversa)

Media teórica     E[X]   = 1 / λ
Varianza teórica  Var[X] = 1 / λ²
```

Convenciones del código:

- Los uniformes están en `[0, 1)`, por lo que `1 − U ∈ (0, 1]` y `ln(1 − U)` siempre es finito.
- La varianza experimental es **muestral** (divisor `N − 1`).
- Error porcentual: `|experimental − teórico| / |teórico| · 100`.
- `λ ≤ 0` lanza `ValueError` (Python) o `IllegalArgumentException` (Java).

## Cómo ejecutar

Todos los comandos se ejecutan desde la carpeta `practica08/`. Requiere Python 3.11+ y un
JDK (se probó con OpenJDK 21).

```bash
# 1) Entorno virtual y dependencias
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2) Pruebas de Python
.venv/bin/python -m pytest python -q

# 3) Ejecución de Python: imprime los pasos y genera results/ (PNG, CSV y Markdown)
.venv/bin/python python/main.py
.venv/bin/python python/main.py --n 10000 --semilla 42 --lambda 0.5   # opciones explícitas

# 4) Pruebas de Java
mkdir -p java/out
javac -d java/out java/TransformadaInversa.java java/TransformadaInversaTests.java
java -cp java/out TransformadaInversaTests

# 5) Ejecución de Java: imprime los pasos y escribe results/resultados_java.csv
java -cp java/out TransformadaInversa
java -cp java/out TransformadaInversa --n 10000 --semilla 42 --lambda 0.5
```

Los gráficos solo se generan en Python. Python usa `numpy.random.default_rng(42)` y Java
usa `java.util.Random(42)`: son generadores distintos, por lo que las muestras no
coinciden valor a valor, aunque ambas siguen la misma distribución. Por eso las
columnas experimentales de `resultados.csv` y `resultados_java.csv` difieren ligeramente,
mientras que las columnas teóricas son idénticas.

## Resultados

Para cada ejecución se usa la misma muestra U para los tres valores de λ, de modo que
solo cambia la escala de X.

Salida de Python (semilla 42, `N = 10 000`):

- Uniformes: media = 0.497122 (teórica 0.5), varianza = 0.083071 (teórica 0.083333).
- Primeros 10 valores de X (λ = 0.5): 2.9741, 1.1556, 3.9123, 2.3905, 0.1978, 7.4282, 2.8638, 3.0842, 0.2742, 1.1971. Datos generados: 10 000.

Tabla final (Python, `results/resultados.csv`):

| λ | Media teórica | Media experimental | Error media (%) | Varianza teórica | Varianza experimental | Error varianza (%) |
|---|---|---|---|---|---|---|
| 0.5 | 2.000000 | 1.987719 | 0.614071 | 4.000000 | 4.065129 | 1.628231 |
| 1.0 | 1.000000 | 0.993859 | 0.614071 | 1.000000 | 1.016282 | 1.628231 |
| 2.0 | 0.500000 | 0.496930 | 0.614071 | 0.250000 | 0.254071 | 1.628231 |

Tabla equivalente generada con Java (`results/resultados_java.csv`, mismo formato):

| λ | Media teórica | Media experimental | Error media (%) | Varianza teórica | Varianza experimental | Error varianza (%) |
|---|---|---|---|---|---|---|
| 0.5 | 2.000000 | 2.011358 | 0.567924 | 4.000000 | 3.962858 | 0.928552 |
| 1.0 | 1.000000 | 1.005679 | 0.567924 | 1.000000 | 0.990714 | 0.928552 |
| 2.0 | 0.500000 | 0.502840 | 0.567924 | 0.250000 | 0.247679 | 0.928552 |

Error porcentual medio frente al tamaño de la muestra (λ = 0.5, promedio de 30 semillas
por cada N; `results/error_vs_n.csv`):

| N | Error de la media (%) | Error de la varianza (%) |
|---|---|---|
| 100 | 6.532820 | 23.071653 |
| 1 000 | 2.321908 | 7.370216 |
| 10 000 | 0.825827 | 1.908160 |
| 100 000 | 0.275278 | 0.830422 |
| 1 000 000 | 0.070329 | 0.210047 |

Figuras (en `results/`): `histograma_uniformes.png`, `histograma_exponencial.png`
(histograma de X con la densidad teórica), `comparacion_lambdas.png` y `error_vs_n.png`.

## Interpretación

- **Concordancia con la teoría.** Con `N = 10 000` la media experimental difiere de `1/λ`
  menos del 1 % y la varianza menos del 2 %. El histograma de X sigue la curva
  `λ·e^(−λx)`, lo que confirma que la Transformada Inversa genera la distribución buscada.
- **Error y tamaño de la muestra.** Las diferencias no son errores del método sino
  variabilidad del muestreo: el error de la media decrece aproximadamente como `1/√N`
  (al multiplicar N por 100, el error se divide por cerca de 10: 6.5 % → 0.8 % → 0.07 %).
  La varianza converge más despacio porque depende de los valores extremos de la cola.
- **Efecto de λ.** Al aumentar λ la densidad inicial `f(0) = λ` crece y la cola cae más
  rápido: la media (`1/λ`) y la varianza (`1/λ²`) disminuyen. Como `X = −ln(1 − U)/λ`, al
  usar los mismos U, cambiar λ solo reescala X; por eso el error porcentual es idéntico
  para los tres λ dentro de cada lenguaje. Los valores de las tablas de Python y Java
  difieren porque sus generadores producen muestras U distintas.

## Estructura

```
practica08/
├── python/
│   ├── inversa.py             # funciones puras: uniformes, transformada inversa, media,
│   │                          #   varianza, error porcentual, tablas CSV/Markdown
│   ├── main.py                # orquestación de los pasos de la guía y gráficos (matplotlib, Agg)
│   └── tests/
│       └── test_inversa.py    # pruebas pytest (34)
├── java/
│   ├── TransformadaInversa.java        # misma lógica; escribe results/resultados_java.csv
│   └── TransformadaInversaTests.java   # pruebas sin dependencias (runner con main, 18)
├── results/
│   ├── histograma_uniformes.png
│   ├── histograma_exponencial.png
│   ├── comparacion_lambdas.png
│   ├── error_vs_n.png / .csv / .md
│   ├── resultados.csv / resultados.md   # tabla de Python
│   └── resultados_java.csv              # tabla de Java (mismas columnas)
├── requirements.txt           # numpy, matplotlib, pandas, pytest
└── ape_guia simulacion semana 8 (Repaired).pdf
```
