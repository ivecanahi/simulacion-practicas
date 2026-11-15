# Práctica 7: Estimación de π con el método de Monte Carlo (Python vs. Java)

## Objetivo

Estimar el valor de π generando puntos pseudoaleatorios en el cuadrado unitario
y contando cuántos caen dentro del cuarto de círculo de radio 1. La misma
simulación se implementa en **Python** y en **Java**, con el mismo generador y la
misma semilla, para comparar precisión (error absoluto) y tiempo de ejecución.

Método: se generan `N` puntos `(x, y)` con `x, y ∈ [0, 1)`. Sea `Nc` el número de
puntos con `x² + y² ≤ 1`. Entonces

```
π ≈ 4 · Nc / N
```

Se ejecuta para `N = 1 000, 10 000, 100 000 y 1 000 000`.

## Estructura

```
practica07/
├── python/
│   ├── lcg.py                 # generador congruencial lineal (LCG)
│   ├── monte_carlo_pi.py      # estimación de π (bucle secuencial en Python puro)
│   ├── compare.py             # ejecuta Python y Java, compara y genera resultados
│   ├── stats.py               # estadística pura: media, mediana, desv. est., IC95 %, IQR, ...
│   ├── generate_golden.py     # genera los archivos de golden/
│   ├── plot_points.py         # dispersión ilustrativa de los puntos (results/points_scatter.png)
│   └── tests/                 # pruebas unittest (test_lcg, test_monte_carlo_pi, test_golden,
│                              #   test_compare, test_stats, test_plot_points)
├── java/
│   ├── Lcg.java               # mismo LCG en Java
│   ├── MonteCarloPi.java      # misma estimación; imprime CSV (--seed, --reps, --warmup)
│   └── LcgTests.java          # pruebas sin dependencias (runner con main)
├── golden/                    # valores de referencia compartidos por ambos lenguajes
│   ├── lcg_seed42.json        #   semilla 42 (la de la práctica)
│   ├── lcg_seed2.json         #   semilla 2
│   └── lcg_seed_max_u64.json  #   semilla 2^64-1 (bit alto encendido)
├── results/                   # results.csv, results.md, error_vs_n.png, time_vs_n.png,
│                              #   points_scatter.png, seeds.csv, seeds.md,
│                              #   timings_raw.csv (las 30 repeticiones medidas por N),
│                              #   parity_seeds.csv (Nc Python vs. Java, 10 semillas x 4 N),
│                              #   stats_tiempos / stats_comparacion / stats_error (.csv y .md)
└── requirements.txt           # numpy, pandas, matplotlib
```

## Cómo ejecutar

Todos los comandos se ejecutan desde la carpeta `practica07/`. Requiere Python 3.11+ y
un JDK (se probó con OpenJDK 21).

```bash
# 1) Entorno virtual y dependencias
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2) Pruebas de Python
.venv/bin/python -m unittest discover -s python/tests

# 3) Pruebas de Java
mkdir -p java/out
javac -d java/out java/Lcg.java java/MonteCarloPi.java java/LcgTests.java
java -cp java/out LcgTests

# 4) Comparación completa (compila Java, ejecuta ambos, verifica Nc para cada N y
#    para las semillas 1 a 10 en ambos lenguajes, y genera results/; ~30 s)
.venv/bin/python python/compare.py

# Ejecuciones individuales
.venv/bin/python python/monte_carlo_pi.py
java -cp java/out MonteCarloPi --reps 1
java -cp java/out MonteCarloPi --seed 7 --warmup 5 --reps 15 100000

# Regenerar los archivos de golden y la figura de dispersión (opcional)
.venv/bin/python python/generate_golden.py
.venv/bin/python python/plot_points.py
```

`MonteCarloPi` acepta `--seed S` (de 0 a 2⁶⁴−1), `--reps R` (≥ 1), `--warmup K`
(≥ 0) y una lista de tamaños `N` (≥ 1). Ante argumentos inválidos imprime un
mensaje de uso y termina con código 2, sin traza de pila.

## Generador de números pseudoaleatorios (LCG)

Se escribió a mano un generador congruencial lineal de 64 bits con las
constantes de Knuth (MMIX):

```
estado(k+1) = (6364136223846793005 · estado(k) + 1442695040888963407) mod 2^64
salida      = (estado >>> 11) · 2^-53          →  double en [0, 1)
```

- Semilla por defecto: `42`.
- Por cada punto se consumen dos salidas consecutivas: primero `x`, luego `y`.
- Cada valor de `N` reinicia el generador con la misma semilla, por lo que los
  resultados son reproducibles y los primeros 1 000 puntos de cada corrida son
  los mismos.
- En Java se usa `long` con desbordamiento natural y `>>> 11`; en Python se
  enmascara con `0xFFFFFFFFFFFFFFFF`. Ambas operaciones son aritmética módulo 2⁶⁴
  y las 53 bits superiores se convierten a `double` de forma exacta, por lo que
  **ambos lenguajes producen exactamente la misma secuencia** y, por lo tanto,
  el mismo `Nc` y la misma estimación de π.

Esto se verifica de tres maneras:

1. **Valores fijos escritos en las pruebas (oráculo):** en ambas suites hay
   literales que no se leen de ningún golden: los tres primeros estados y dobles de
   la semilla 42 y el primer estado de las semillas 1, 2 y 2⁶⁴−1. Los primeros
   estados de esas cuatro semillas se comprobaron aparte con aritmética de enteros
   fuera del proyecto (`bc`: `(A·s + C) mod 2^64`; para la semilla 1 es `A + C` y
   para 2⁶⁴−1 es `C − A` módulo 2⁶⁴). Son lo único que respalda que el LCG es
   correcto en términos absolutos, y son pocos: no son una validación estadística
   del generador.
2. **Paridad con archivos de referencia (golden):** `golden/lcg_seed42.json`,
   `golden/lcg_seed2.json` y `golden/lcg_seed_max_u64.json` (semilla 2⁶⁴−1, con el
   bit alto encendido, que en Java es un `long` negativo) guardan los primeros 5
   estados y dobles y el `Nc` de cada `N`. Se generan **desde la implementación de
   Python**, de modo que no demuestran por sí solos que el LCG sea correcto: prueban
   que Java reproduce a Python y que ningún cambio posterior altera las secuencias.
   **Ambas** suites los verifican. En Java la semilla se lee con
   `Long.parseUnsignedLong`, por lo que acepta las mismas semillas (hasta 2⁶⁴−1) que
   Python.
3. **En ejecución:** `compare.py` aborta si `Nc` difiere entre lenguajes para
   cualquier `N` (semilla 42) y también si difiere en alguno de los 40 casos
   (semillas 1 a 10 × 4 valores de `N`), para lo cual ejecuta el programa Java con
   cada semilla (`--seed S --reps 1 --warmup 0`). En la última ejecución los 40
   `Nc` coincidieron; el detalle está en `results/parity_seeds.csv`.

## Metodología de medición

- Tiempos de Python: `time.perf_counter()` alrededor del cálculo.
- Tiempos de Java: `System.nanoTime()` **dentro** del programa, alrededor del
  cálculo, de modo que se excluye el arranque de la JVM.
- Cada combinación (lenguaje, N) se mide **15 veces** y se reporta la **mediana**
  (el mínimo también queda en `results/results.csv`). La mediana resiste valores
  atípicos aislados (una pausa del recolector, otro proceso del sistema). Las 15
  repeticiones de cada lenguaje y N se conservan **sin resumir** en
  `results/timings_raw.csv` (columnas `lang,n,rep,time_ms`; las corridas de
  calentamiento de Java no están, y la corrida en frío está en `java_first_ms`).
  A partir de ellas `python/stats.py` calcula media, mediana, desviación estándar
  muestral (n−1), mínimo, máximo, coeficiente de variación (CV %), rango
  intercuartílico (cuantiles con interpolación lineal) e intervalo de confianza del
  95 % de la media con la t de Student (media ± t·s/√n; t = 2.145 con 14 grados de
  libertad, tabulada a mano, sin scipy). Los tiempos de Java se imprimen con
  resolución de 1 µs (3 decimales en ms).
- **Calentamiento en Java (JIT).** Los N se ejecutan en el orden 1 000, 10 000, …
  dentro de una sola JVM. Para cada N se hacen primero **5 corridas de
  calentamiento que se descartan** (`--warmup 5`) y luego las 15 repeticiones
  medidas, de modo que el compilador JIT ya optimizó el bucle al medir. La primera
  corrida de cada N (la «en frío», anterior al calentamiento) se registra aparte
  en la columna `java_first_ms` del CSV. Sin este paso, la mediana de 7
  repeticiones incluía la fase interpretada y daba un tiempo para N = 10 000
  (1.563 ms) mayor que para N = 100 000 (1.328 ms).
- Python no usa calentamiento: CPython 3.12 interpreta el bucle sin compilación
  JIT, por lo que no hay una fase lenta inicial comparable.
- Aun así, los tiempos de pocos milisegundos o menos son poco fiables como
  medida absoluta, y entre ejecuciones completas varían (ver «Limitaciones»).
- Equipo: Intel Core i7-1255U (12 hilos), Linux, Python 3.12, OpenJDK 21.

## Resultados reales

Semilla 42; tiempos en milisegundos (mediana de 15 repeticiones; Java con 5
corridas de calentamiento descartadas por N).

| N | pi estimado | Error absoluto | Tiempo Python (ms) | Tiempo Java (ms) |
|---|---|---|---|---|
| 1,000 | 3.172000 | 0.030407 | 0.663 | 0.162 |
| 10,000 | 3.137200 | 0.004393 | 8.885 | 0.371 |
| 100,000 | 3.142160 | 0.000567 | 103.502 | 0.990 |
| 1,000,000 | 3.142508 | 0.000915 | 1115.366 | 8.845 |

`Nc` (idéntico en ambos lenguajes): 793, 7 843, 78 554 y 785 627.

Otras columnas de `results/results.csv`: mínimos (Python: 0.626, 7.057, 64.322 y
660.091 ms; Java: 0.157, 0.333, 0.924 y 7.452 ms) y primera corrida en frío de
Java, `java_first_ms` (1.133, 1.621, 1.219 y 8.975 ms). El formato de
`results.csv` y `results.md` no cambió.

Gráfico de error absoluto frente a N (escala log-log; la línea de referencia
1/√N se ancla en el primer punto): `results/error_vs_n.png`. Tiempos:
`results/time_vs_n.png`.

![Error absoluto vs N](results/error_vs_n.png)

### Estudio adicional con varias semillas (Python)

Error absoluto con las semillas 1 a 10 (`results/seeds.md`):

| Semilla | N=1,000 | N=10,000 | N=100,000 | N=1,000,000 |
|---|---|---|---|---|
| 1 | 0.073593 | 0.013593 | 0.008793 | 0.001925 |
| 2 | 0.030407 | 0.028007 | 0.000327 | 0.001125 |
| 3 | 0.078407 | 0.029207 | 0.011353 | 0.002561 |
| 4 | 0.042407 | 0.000007 | 0.002567 | 0.001315 |
| 5 | 0.018407 | 0.003193 | 0.005313 | 0.000039 |
| 6 | 0.005593 | 0.023207 | 0.003153 | 0.001469 |
| 7 | 0.030407 | 0.014393 | 0.000087 | 0.003795 |
| 8 | 0.138407 | 0.026807 | 0.000567 | 0.002477 |
| 9 | 0.022407 | 0.019193 | 0.003153 | 0.003025 |
| 10 | 0.053593 | 0.009193 | 0.012753 | 0.001633 |

Error absoluto medio sobre las 10 semillas: 0.04936 (N=10³), 0.01668 (10⁴),
0.00481 (10⁵) y 0.00194 (10⁶).

### Estadísticos de tiempo y de precisión (Python vs. Java)

`compare.py` genera tres tablas a partir de las repeticiones crudas
(`results/timings_raw.csv`) y del estudio de semillas; cada una está en `.csv` y
`.md` dentro de `results/`. Los números de abajo son los de la última ejecución.

**Tiempos por lenguaje y N** (`results/stats_tiempos.md`; 15 repeticiones cada una):

| Lenguaje | N | Repeticiones | Media (ms) | Mediana (ms) | Desv. est. (ms) | Mín. (ms) | Máx. (ms) | CV (%) | IC 95 % de la media (ms) |
|---|---|---|---|---|---|---|---|---|---|
| Python | 1,000 | 15 | 0.655 | 0.663 | 0.022 | 0.626 | 0.695 | 3.4 | [0.643, 0.668] |
| Python | 10,000 | 15 | 8.932 | 8.885 | 0.764 | 7.057 | 9.959 | 8.6 | [8.509, 9.355] |
| Python | 100,000 | 15 | 103.697 | 103.502 | 33.957 | 64.322 | 172.561 | 32.7 | [84.890, 122.503] |
| Python | 1,000,000 | 15 | 1106.125 | 1115.366 | 349.860 | 660.091 | 1724.954 | 31.6 | [912.360, 1299.890] |
| Java | 1,000 | 15 | 0.167 | 0.162 | 0.015 | 0.157 | 0.217 | 9.1 | [0.159, 0.176] |
| Java | 10,000 | 15 | 0.383 | 0.371 | 0.037 | 0.333 | 0.464 | 9.7 | [0.363, 0.404] |
| Java | 100,000 | 15 | 0.998 | 0.990 | 0.073 | 0.924 | 1.214 | 7.3 | [0.958, 1.038] |
| Java | 1,000,000 | 15 | 8.842 | 8.845 | 0.886 | 7.452 | 10.489 | 10.0 | [8.351, 9.333] |

**Comparación Python vs. Java** (`results/stats_comparacion.md`; razones = Python/Java):

| N | Razón de medianas (Py/Java) | Razón de medias | Razón de mínimos | Diferencia de medianas (ms) | ¿IC 95 % solapados? | Observación |
|---|---|---|---|---|---|---|
| 1,000 | 4.1 | 3.9 | 4.0 | 0.501 | no | Java más rápido; IC disjuntos |
| 10,000 | 24.0 | 23.3 | 21.2 | 8.514 | no | Java más rápido; IC disjuntos |
| 100,000 | 104.5 | 103.9 | 69.6 | 102.512 | no | Java más rápido; IC disjuntos; CV de Python > 20 % |
| 1,000,000 | 126.1 | 125.1 | 88.6 | 1106.521 | no | Java más rápido; IC disjuntos; CV de Python > 20 % |

**Precisión con las semillas 1 a 10** (`results/stats_error.md`); σ teórico =
4·√(p(1−p)/N) con p = π/4, la desviación estándar del estimador 4·Nc/N:

| N | Semillas | Error abs. medio | Desv. est. del error | Mín. | Máx. | Raíz del error cuadrático medio | σ teórico | Nc coincide en ambos lenguajes |
|---|---|---|---|---|---|---|---|---|
| 1,000 | 10 | 0.049363 | 0.039080 | 0.005593 | 0.138407 | 0.061735 | 0.051930 | 10/10 |
| 10,000 | 10 | 0.016680 | 0.010368 | 0.000007 | 0.029207 | 0.019364 | 0.016422 | 10/10 |
| 100,000 | 10 | 0.004807 | 0.004630 | 0.000087 | 0.012753 | 0.006511 | 0.005193 | 10/10 |
| 1,000,000 | 10 | 0.001936 | 0.001069 | 0.000039 | 0.003795 | 0.002186 | 0.001642 | 10/10 |

Lectura de las tablas:

- Los IC 95 % de la media de Python y de Java **no se solapan en ningún N**: Java
  fue más rápido con evidencia estadística en los cuatro tamaños. La razón de
  medianas va de ≈ 4× (N = 10³) a ≈ 126× (N = 10⁶).
- La magnitud exacta de la razón depende del estadístico cuando Python es ruidoso:
  para N ≥ 10⁵ el CV de Python es de ≈ 32 % (IC 95 % de la media de 912 a 1 300 ms
  con N = 10⁶) y la razón de mínimos (≈ 70× y ≈ 89×) es bastante menor que la de
  medianas (≈ 105× y ≈ 126×). Java tiene un CV de 7 a 10 % en todos los N.
- Precisión: el `Nc` de Python y el de Java coincidieron en los 40 casos
  (10 semillas × 4 N). La raíz del error cuadrático medio (0.0617, 0.0194, 0.0065
  y 0.0022) es del mismo orden que σ teórico (0.0519, 0.0164, 0.0052 y 0.0016), entre
  1.18 y 1.33 veces mayor; con solo 10 semillas esa diferencia es compatible con la
  variabilidad de la muestra (y las semillas son las mismas en todos los N, así que
  los cuatro cocientes no son independientes).

## Análisis

**1. ¿Cómo cambia la estimación de π al aumentar los puntos?**
Con N = 1 000 se obtiene 3.1720; con 10 000, 3.1372; con 100 000, 3.14216; con
1 000 000, 3.142508. La estimación oscila alrededor de π = 3.14159… y las
oscilaciones se reducen al crecer N: los valores se acercan a π, aunque no de
forma monótona (ver pregunta 7).

**2. ¿Qué relación hay entre el tamaño de muestra y el error absoluto?**
El error esperado decrece aproximadamente como 1/√N: cada vez que N se multiplica
por 100, el error esperado se divide por unos 10. Con las 10 semillas, el error
medio pasó de 0.0494 (N = 10³) a 0.0048 (N = 10⁵), un factor de ≈ 10.3, y a
0.0019 en N = 10⁶. Con la semilla 42 el comportamiento es ruidoso (0.0304 →
0.0044 → 0.00057 → 0.00092), porque cada corrida es una sola realización
aleatoria. La consecuencia práctica es el costo: ganar un dígito decimal de
precisión exige unas 100 veces más puntos.

**3. ¿Qué tamaño de muestra dio la mejor aproximación?**
Con la semilla 42, el mejor resultado fue **N = 100 000** (error 0.000567), no
N = 1 000 000 (error 0.000915). Es un resultado de esta semilla; en promedio
sobre las 10 semillas, N = 10⁶ tuvo el menor error medio (0.00194).

**4. ¿Qué lenguaje tuvo menor tiempo de ejecución?**
Java fue más rápido en todos los N medidos, y los IC 95 % de la media no se
solapan en ninguno. Con las medianas: ≈ 4× en N = 1 000, ≈ 24× en 10 000, ≈ 105× en
100 000 y ≈ 126× en 1 000 000 (1 115.4 ms en Python frente a 8.8 ms en Java).
Python ejecuta el bucle en el intérprete (≈ 0.6 a 1.1 µs por punto, según
el estadístico y el N: 1.12 µs con la mediana de N = 1 000 000) y Java lo compila a
código máquina con el JIT. Con los mínimos, que son menos sensibles al ruido, las
razones son ≈ 4×, ≈ 21×, ≈ 70× y ≈ 89×. Salvedades: (1) los tiempos de Java para
N ≤ 100 000 son de pocos milisegundos o menos, así que esas razones son
aproximadas; (2) los tiempos de Python para N ≥ 100 000 son ruidosos (CV ≈ 32 %; las
repeticiones de N = 1 000 000 van de 660 a 1 725 ms, y su mediana es ≈ 1.7 veces el
mínimo), por lo que la razón exacta depende del estadístico (≈ 89× con mínimos,
≈ 126× con medianas) aunque la conclusión «Java más rápido» no cambia; (3) la
razón entre lenguajes crece con N porque a N pequeños pesan más los costos fijos
y la fase aún poco optimizada del JIT. Con el calentamiento descartado, el tiempo
de Java crece de forma monótona con N (0.162, 0.371, 0.990 y 8.845 ms), lo que no
ocurría antes (ver «Metodología de medición»); el de Python también. Además, no se
incluyó el arranque de la JVM, que añade un costo fijo: ≈ 0.12–0.20 s medido como
tiempo de pared del proceso completo con N = 1 000 (10 ejecuciones; ver
«Limitaciones»), de modo que para problemas pequeños el proceso completo de Java
puede tardar más que el de Python (≈ 0.06 s en la misma prueba). La diferencia se
debe en parte a que el bucle de Python es puro Python; una versión vectorizada con
NumPy reduciría la brecha, pero aquí el LCG debía ser secuencial e idéntico al de
Java.

**5. ¿Por qué podrían diferir los resultados entre Python y Java?**
En general, porque cada lenguaje usa un generador distinto: Python emplea el
Mersenne Twister (`random`), mientras que `java.util.Random` es un LCG de 48 bits.
Con semillas iguales producirían secuencias distintas, y por tanto distintos `Nc`
y estimaciones de π (diferencias de orden 1/√N, no un error de programación).
Además, la semilla "42" no significa lo mismo en ambos, y pueden variar la forma
de convertir enteros a `double` y la manera de emparejar las salidas del generador
para formar `x` e `y`. En esta
práctica **los resultados coinciden exactamente** (mismo `Nc` para los cuatro N)
porque ambos lenguajes usan el mismo LCG, con la misma semilla y el mismo orden
de uso; lo único que difiere es el tiempo de ejecución.

**6. Importancia de la generación de números pseudoaleatorios en Monte Carlo.**
Monte Carlo supone muestras uniformes e independientes; un generador de mala
calidad (periodo corto, correlaciones entre valores consecutivos) sesga la
estimación y rompe la tasa 1/√N. Ser determinista es una ventaja: fijar la semilla
hace los experimentos reproducibles, depurables y comparables entre
implementaciones, como en esta práctica. También permite técnicas como flujos
independientes por hilo o reducción de varianza con números aleatorios comunes.

**7. ¿Más puntos garantizan que cada ejecución esté más cerca del valor real?**
No. Más puntos reducen el error *esperado* y la varianza, pero una corrida
concreta puede empeorar: con la semilla 42, pasar de 10⁵ a 10⁶ puntos aumentó el
error (0.000567 → 0.000915). En el estudio con 10 semillas, el error aumentó al
pasar de un N al siguiente en 7 de 30 casos; por ejemplo, la semilla 7 tuvo error
0.000087 con 10⁵ puntos y 0.003795 con 10⁶. En cambio, N = 10⁶ superó a N = 10³
en las 10 semillas. La garantía es estadística (en promedio y en probabilidad),
no determinista.

**8. Aplicaciones reales del método de Monte Carlo.**
- Ingeniería: análisis de confiabilidad y tolerancias, transporte de neutrones y
  blindaje en ingeniería nuclear, simulación de tráfico y colas, trazado de rayos
  e iluminación global en gráficos.
- Economía y finanzas: valoración de opciones y derivados, medición de riesgo
  (VaR), análisis de escenarios y proyección de carteras.
- Computación: algoritmos aleatorizados, métodos MCMC en inferencia bayesiana,
  búsqueda en árboles (Monte Carlo Tree Search en juegos), aprendizaje por
  refuerzo.
- Ciencias: física estadística y de partículas, química molecular, estimación de
  integrales de alta dimensión, modelos climáticos y epidemiológicos.

## Limitaciones y notas

- Una sola semilla (42) en la tabla principal: las conclusiones sobre error se
  apoyan en el estudio adicional de 10 semillas. Los errores de ese estudio se
  calculan con el `Nc` de Python, y `compare.py` comprobó que Java produce el mismo
  `Nc` en los 40 casos (`results/parity_seeds.csv`); la coincidencia es un hecho
  verificado en esa ejecución, no una suposición. Los tiempos del estudio de
  semillas no se miden.
- Los tiempos dependen del equipo y de la carga del sistema; repetir la
  ejecución dará cifras distintas (las estimaciones de π y los `Nc` son siempre
  los mismos). Entre dos ejecuciones completas consecutivas de `compare.py` la
  mediana de Java para N = 10⁶ pasó de 13.8 ms a 8.8 ms y la de Python para
  N = 10⁴ de 18.1 ms a 8.9 ms (la tabla actual es la segunda). Dentro de una misma
  ejecución, Python con N ≥ 10⁵ mostró un CV de ≈ 32 %. La tabla corresponde a una
  sola ejecución completa y las razones entre lenguajes son órdenes de magnitud, no
  valores exactos.
- Arranque de la JVM (medición manual y aproximada, no incluida en las tablas):
  tiempo de pared del proceso completo con N = 1 000, que incluye el arranque más
  una corrida de ≈ 0.2 ms. Comando, desde `practica07/` y con `java/out` compilado:
  `bash -c 'TIMEFORMAT=%R; for i in $(seq 10); do time java -cp java/out MonteCarloPi 1000 >/dev/null; done'`.
  Resultado: 0.124–0.201 s en 10 ejecuciones (mediana ≈ 0.15 s). El mismo
  experimento con `.venv/bin/python python/monte_carlo_pi.py --n 1000` dio
  0.045–0.087 s (mediana ≈ 0.06 s). Esta medición es manual, de una sola sesión, y
  solo da el orden de magnitud.
- El LCG es didáctico y no apto para criptografía; para N ≤ 10⁶ es adecuado.
