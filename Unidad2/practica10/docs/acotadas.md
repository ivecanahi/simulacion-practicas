# Distribuciones acotadas de APE 010

> Código: [`simulacion/acotadas.py`](../simulacion/acotadas.py).

`acotadas.DISTRIBUCIONES` expone Uniforme, Beta y Triangular como pares
`(modelo_scipy, muestrear)`. Cada estrategia conserva
`muestrear(rng, n) -> (muestras, intentos)` y utiliza exclusivamente el RNG
recibido. El consumidor fija la semilla; el modulo no crea generadores.

## Decision del equipo y modelos

Jaime y Martina aprobaron Uniforme directa y aceptacion-rechazo explicita para
Beta y Triangular con propuesta uniforme y M=2. Las constantes se entregaran
al comparador desde el programa principal. La observacion academica queda
resuelta. El 50 % se debe a elegir M=2, no es una propiedad universal del metodo.

| Nombre del catalogo | Modelo SciPy | Soporte de muestras | Media | Varianza | Desviacion |
| --- | --- | --- | --- | --- | --- |
| `Uniforme(0, 1)` | `stats.uniform(loc=0, scale=1)` | `[0,1)` | `1/2` | `1/12` | `sqrt(1/12)` |
| `Beta(2, 3)` | `stats.beta(a=2, b=3)` | `[0,1]` | `2/5` | `1/25` | `1/5` |
| `Triangular(0, 0.5, 1)` | `stats.triang(c=0.5, loc=0, scale=1)` | `[0,1]` | `1/2` | `1/24` | `sqrt(1/24)` |

Las densidades son cero fuera de `[0,1]`. Uniforme tiene `f(x)=1` en el
intervalo; su densidad en un extremo no cambia las probabilidades. Triangular
usa `f(x)=4x` hasta 0.5 y `f(x)=4(1-x)` despues; ambas expresiones valen 2 en la
moda. En SciPy, `c=(moda-minimo)/(maximo-minimo)=0.5`.

Para Beta, `B(2,3)=Gamma(2)Gamma(3)/Gamma(5)=1/12`, por lo que
`f(x)=x^(2-1)(1-x)^(3-1)/B(2,3)=12x(1-x)^2`.
Su derivada es `12(1-x)(1-3x)`: la densidad crece hasta `x=1/3` y decrece
posteriormente, con `f(1/3)=16/9`. Los extremos tienen densidad cero.

## Generacion y envolventes

Uniforme llama a `rng.uniform(0.0, 1.0, size=n)` y devuelve `intentos=None`.
Beta y Triangular llaman al auxiliar privado `_muestrear_aceptacion_rechazo`,
con sus respectivas densidades privadas y constantes:

```python
M_BETA = 2.0
M_TRIANGULAR = 2.0
```

Por cada propuesta `X=rng.uniform(0.0,1.0)` se incrementa el contador y se
genera `U=rng.random()`. Se acepta estrictamente si `U < f(X)/M`.
La propuesta tiene densidad `g(x)=1`, asi que `f(x)<=M*g(x)` con ambas
constantes. El algoritmo termina al aceptar exactamente n observaciones;
no genera lotes sobrantes y cuenta propuestas aceptadas y rechazadas.
No usa `rng.beta()`, `rng.triangular()` ni `rvs()` para generar estas muestras.

Como las densidades estan normalizadas:

```text
P(aceptar) = integral [f(x)/(M*g(x))] g(x) dx = (1/M) integral f(x) dx = 1/M.
```

Para ambas estrategias se obtiene `1/2=50 %`. En Beta, **M=2 es valida pero
no minima**: el minimo seria `16/9`, con aceptacion `9/16=56.25 %`.
Se conserva M=2 para la comparacion experimental aprobada. En Triangular,
el maximo es 2, por lo que esa envolvente si es minima para esta propuesta.
Para n positivo, la tasa experimental es `n/intentos` y el numero esperado
de propuestas es `2n`. Para n=0 se devuelven arreglo vacio y cero intentos;
la tasa experimental no se calcula porque seria 0/0.

## Integracion y aplicaciones

Las entradas del catalogo siguen teniendo dos elementos, nunca un tercero.
Los modelos congelados ofrecen `pdf()`, `mean()`, `var()` y `std()`.
El consumidor entrega un entero n no negativo y recibe un arreglo NumPy
unidimensional de forma `(n,)`. Para Uniforme no corresponde una tasa de
aceptacion. T5 creara el RNG con semilla 12345, reutilizara las muestras y
entregara las constantes a T4 sin cambiar su interfaz:

```python
import numpy as np
from acotadas import DISTRIBUCIONES, M_BETA, M_TRIANGULAR
from salida import comparar  # Disponible cuando se integre T4.

envolventes = {'Beta(2, 3)': M_BETA, 'Triangular(0, 0.5, 1)': M_TRIANGULAR}
rng = np.random.default_rng(12345)
resultados = {}
for nombre, (modelo, muestrear) in DISTRIBUCIONES.items():
    muestras, intentos = muestrear(rng, 10_000)
    registro = dict(modelo=modelo, muestras=muestras, intentos=intentos)
    if intentos is not None:
        registro['M'] = envolventes[nombre]
    resultados[nombre] = registro
tabla = comparar(resultados)
```

Se ejecuto la implementacion disponible de T4 en memoria: acepta los tres
registros, calcula seis medidas y dos tasas por fila y conserva las muestras.
No se modificaron `salida.py`, `main.py` ni `graficas.py`; la integracion final
con las nueve distribuciones corresponde a T5.

Aplicaciones: Uniforme permite simular posiciones horizontales normalizadas de
clics; Beta(2,3), fracciones de CPU usadas por tareas con media 0.4;
Triangular, duraciones de tareas con minimo 0 s, moda 0.5 s y maximo 1 s.

## Pruebas y evidencia TDD

Entorno validado: CPython 3.13.14, NumPy 2.5.5 y SciPy 1.18.1. Las pruebas usan
solo biblioteca estandar adicional. Pandas 3.1.2 se instalo exclusivamente en
el entorno virtual para verificar T4; no es dependencia de `acotadas.py`.
El entorno queda fuera del repositorio. En PowerShell, desde su raiz:

```powershell
$venv = Join-Path $env:TEMP 'ape10-issue1-20261203\venv'
# Solo para recrearlo: python -m venv $venv
$py = Join-Path $venv 'Scripts\python.exe'
& $py -m pip install numpy==2.5.5 scipy==1.18.1
& $py -B -m unittest test_acotadas -v
& $py -B -m unittest discover -v
& $py -m pip check
git diff --check
# Opcional para el consumidor de T4: & $py -m pip install pandas==3.1.2
```

| Fase ejecutada | Evidencia |
| --- | --- |
| Referencia inicial | 38 pruebas correctas; las 12 mutaciones previas detectadas |
| RED, antes de cambiar Beta | 36 pruebas de acotadas ejecutadas: 4 fallos y 62 errores/subcasos esperados por metodo, intentos y constante ausentes; sin fallo de infraestructura |
| GREEN, Beta explicita | 36 pruebas de acotadas correctas |
| REFACTOR, bucle privado comun | 44 pruebas totales correctas; 21 muestras y sus conteos identicos al GREEN con siete semillas |

Se conserva la cobertura de Uniforme y Triangular. La comprobacion obsoleta
de parametros de `rng.beta()` se sustituye por casos deterministas del nuevo
algoritmo: siete propuestas con cuatro rechazos y tres aceptaciones, umbrales
a ambos lados de 1/3 y sus vecinos representables, rechazo por igualdad,
extremos de densidad cero y prohibicion de generacion delegada. x=1 se usa
como frontera sintetica aunque la propuesta ordinaria opera en `[0,1)`.
Las secuencias controladas son finitas y fallan ante solicitudes sobrantes.
Se verifican catalogo, modelos, firmas, n=0 sin avance del RNG, n=1, 10 000
muestras finitas, soportes, reproducibilidad, avance del RNG, ausencia de
semillas internas y aceptacion en `[0.48,0.52]` con semilla 12345.

## Resultados experimentales

Cada fila usa 10 000 muestras y un RNG nuevo con semilla 12345. Se emplea
`ddof=0` tanto para varianza como para desviacion experimental. Para Uniforme,
propuestas, aceptaciones y rechazos de aceptacion-rechazo son no aplicables.

| Distribucion | Minimo | Maximo | Media exp./teor. | Varianza exp./teor. | Desviacion exp./teor. |
| --- | --- | --- | --- | --- | --- |
| Uniforme(0, 1) | 0.000040221192 | 0.999728822342 | 0.495945131033 / 0.500000000000 | 0.081983845164 / 0.083333333333 | 0.286328212309 / 0.288675134595 |
| Beta(2, 3) | 0.003009227819 | 0.974949818408 | 0.399777432196 / 0.400000000000 | 0.039440488253 / 0.040000000000 | 0.198596294660 / 0.200000000000 |
| Triangular(0, 0.5, 1) | 0.008966029047 | 0.999335769499 | 0.500697562003 / 0.500000000000 | 0.041253966765 / 0.041666666667 | 0.203110725382 / 0.204124145232 |

| Distribucion | Propuestas | Aceptaciones | Rechazos | Tasa experimental | Teorica |
| --- | --- | --- | --- | --- | --- |
| Uniforme | no aplica | no aplica | no aplica | no aplica | no aplica |
| Beta(2, 3) | 19959 | 10000 | 9959 | 0.501027105566 | 0.5 |
| Triangular(0, 0.5, 1) | 19944 | 10000 | 9944 | 0.501403931007 | 0.5 |

Variacion de propuestas/tasas con las otras semillas (10 000 aceptaciones):

| Semilla | Beta propuestas / tasa | Triangular propuestas / tasa |
| --- | --- | --- |
| 0 | 20095 / 0.497636228 | 20079 / 0.498032771 |
| 1 | 19857 / 0.503600745 | 19890 / 0.502765209 |
| 2 | 19985 / 0.500375281 | 20178 / 0.495589256 |
| 7 | 20249 / 0.493851548 | 20128 / 0.496820350 |
| 42 | 20043 / 0.498927306 | 19994 / 0.500150045 |
| 2026 | 19690 / 0.507872016 | 20005 / 0.499875031 |

Con un unico RNG compartido, semilla 12345 y orden Uniforme, Beta, Triangular:

| Distribucion | Media | Varianza | Desviacion | Propuestas | Rechazos | Tasa |
| --- | --- | --- | --- | --- | --- | --- |
| Uniforme(0, 1) | 0.495945131033 | 0.081983845164 | 0.286328212309 | no aplica | no aplica | no aplica |
| Beta(2, 3) | 0.398091661998 | 0.039130923150 | 0.197815376425 | 20214 | 10214 | 0.494706639 |
| Triangular(0, 0.5, 1) | 0.496307551691 | 0.043042471065 | 0.207466795091 | 20326 | 10326 | 0.491980714 |

Las 24 combinaciones se repitieron exactamente, incluidos arreglos y conteos.
En las siete semillas independientes, el mayor error de media fue 1.861
errores estandar y el mayor error relativo de varianza fue 2.021 %. Son
diagnosticos experimentales, no una prueba universal de ajuste.

Este comando reproduce todas las medidas, extremos y conteos, ademas de
verificar la igualdad entre repeticiones. No implementa el CSV definitivo.

```powershell
@'
import hashlib
import json
import numpy as np
from acotadas import DISTRIBUCIONES, M_BETA, M_TRIANGULAR

envolventes = {'Beta(2, 3)': M_BETA, 'Triangular(0, 0.5, 1)': M_TRIANGULAR}
records = []
for compartido in (False, True):
    semillas = (12345,) if compartido else (12345, 0, 1, 2, 7, 42, 2026)
    for semilla in semillas:
        repeticiones = []
        for _ in range(2):
            rng_compartido = np.random.default_rng(semilla)
            corrida = []
            for nombre, (modelo, muestrear) in DISTRIBUCIONES.items():
                rng = rng_compartido if compartido else np.random.default_rng(semilla)
                x, intentos = muestrear(rng, 10_000)
                assert x.shape == (10_000,) and np.isfinite(x).all()
                assert (x >= 0).all() and (x <= 1).all()
                if intentos is None:
                    assert (x < 1).all()
                else:
                    assert isinstance(intentos, int) and intentos >= len(x)
                    assert 0.48 <= len(x) / intentos <= 0.52
                registro = dict(
                    compartido=compartido, semilla=semilla, nombre=nombre, n=len(x),
                    minimo=float(x.min()), maximo=float(x.max()),
                    media=float(x.mean()), media_teorica=float(modelo.mean()),
                    varianza=float(x.var(ddof=0)), varianza_teorica=float(modelo.var()),
                    desviacion=float(x.std(ddof=0)), desviacion_teorica=float(modelo.std()),
                    propuestas=intentos, aceptaciones=None if intentos is None else len(x),
                    rechazos=None if intentos is None else intentos-len(x),
                    tasa=None if intentos is None else len(x)/intentos,
                    tasa_teorica=None if intentos is None else 1/envolventes[nombre],
                    sha256=hashlib.sha256(x.tobytes()).hexdigest(),
                )
                corrida.append(registro)
            repeticiones.append(corrida)
        assert repeticiones[0] == repeticiones[1]
        records.extend(repeticiones[0])
        for registro in repeticiones[0]:
            print(json.dumps(registro), flush=True)
print('24 resultados reproducidos exactamente; ddof=0 en varianza y desviacion.')
'@ | & $py -B -
```

## Mutaciones reproducibles

Se conservan once mutaciones anteriores adaptadas al auxiliar comun. La
inversion de parametros de `rng.beta()` deja de ser aplicable y se sustituye
por densidad Beta(3,2), conservando el modelo teorico. Siete variantes adicionales
especificas de Beta completan **19 mutaciones aplicables y 19 detectadas**.
La semilla interna de Beta ya esta incluida entre las doce adaptadas.

Cada variante se ejecuta en memoria, aislada y con limite de 15 segundos.
Primero pasa el original; cada variante ejecuta las mismas 36 pruebas y debe
producir fallos de asercion. Importaciones fallidas, tiempos agotados u otros
problemas de infraestructura abortan la comprobacion y no cuentan como
mutaciones detectadas. Los hashes SHA-256 de los tres archivos permanecen
intactos. Los StopIteration adicionales proceden de secuencias finitas de
mocks y no son el unico detector de ninguna variante.

T=TestTriangular, B=TestBeta, U=TestUniforme. Detectores representativos:

| Mutacion | Detector |
| --- | --- |
| Contador comun +1 | B/T.test_cuenta_todas_las_propuestas_hasta_la_ultima_aceptacion |
| Contar solo aceptadas | B/T.test_cuenta_todas_las_propuestas_hasta_la_ultima_aceptacion |
| Propuesta comun sobrante | B/T.test_una_muestra_cuenta_rechazo_y_aceptacion_sin_sobrantes |
| Aceptacion comun invertida | B/T.test_casos_controlados_de_aceptacion |
| M_TRIANGULAR=1.5 | T.test_envolvente_y_tasa_teorica |
| Densidad Beta(3,2) | B.test_casos_controlados_de_aceptacion |
| Uniforme restringida a 0.9 | U.test_parametros_y_muestras_del_generador |
| Modelo teorico Beta(3,2) | B.test_modelo_teorico |
| Semilla interna en Beta | B.test_no_crea_generadores_ni_fija_semillas |
| Extremos triangulares incorrectos | T.test_casos_controlados_de_aceptacion |
| Perturbacion senoidal triangular | T.test_casos_controlados_de_aceptacion |
| Denominador comun 2.01 | B/T.test_umbrales_estrictos_y_vecinos |
| Normalizacion Beta incorrecta | B.test_casos_controlados_de_aceptacion |
| M_BETA=1.5 | B.test_envolvente_y_tasa_teorica |
| Denominador Beta 2.01 | B.test_umbrales_estrictos_y_vecinos |
| Aceptacion Beta invertida | B.test_casos_controlados_de_aceptacion |
| Contar solo aceptadas en Beta | B.test_cuenta_todas_las_propuestas_hasta_la_ultima_aceptacion |
| Propuesta Beta sobrante | B.test_una_muestra_cuenta_rechazo_y_aceptacion_sin_sobrantes |
| Extremos Beta incorrectos | B.test_casos_controlados_de_aceptacion |

Desde la raiz y con `$py` definido como antes:

```powershell
@'
import hashlib
import json
from pathlib import Path
import subprocess
import sys

files = ('acotadas.py', 'test_acotadas.py', 'acotadas.md')


def hashes():
    return {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files}


before = hashes()
source = Path('acotadas.py').read_text(encoding='utf-8')
beta = '12.0 * x * (1.0 - x) ** 2'
tri = '4.0 * x if x <= 0.5 else 4.0 * (1.0 - x)'
b = 'return _muestrear_aceptacion_rechazo(rng, n, _densidad_beta, M_BETA)'
condition = 'if rng.random() < densidad(x) / envolvente:'
mutations = [
    ('contador_mas_uno', 'return muestras, intentos', 'return muestras, intentos + 1'),
    ('cuenta_solo_aceptadas', 'return muestras, intentos', 'return muestras, aceptadas'),
    ('propuesta_sobrante', 'return muestras, intentos', 'rng.uniform(0.0, 1.0)\n    rng.random()\n    return muestras, intentos'),
    ('aceptacion_invertida', condition, condition.replace(' < ', ' > ')),
    ('M_triangular_incorrecta', 'M_TRIANGULAR = 2.0', 'M_TRIANGULAR = 1.5'),
    ('densidad_Beta_3_2', 'return ' + beta, 'return 12.0 * x ** 2 * (1.0 - x)'),
    ('uniforme_truncada', 'rng.uniform(0.0, 1.0, size=n)', 'rng.uniform(0.0, 0.9, size=n)'),
    ('modelo_beta_incorrecto', 'stats.beta(a=2.0, b=3.0)', 'stats.beta(a=3.0, b=2.0)'),
    ('semilla_beta_interna', b, b.replace('(rng,', '(np.random.default_rng(12345),')),
    ('extremos_triangular', 'return ' + tri, 'return 0.1 if x in (0.0, 1.0) else (' + tri + ')'),
    ('perturbacion_triangular', 'return ' + tri, 'return (' + tri + ') + 0.2 * np.sin(4.0 * np.pi * x)'),
    ('denominador_comun_2_01', 'densidad(x) / envolvente', 'densidad(x) / (envolvente + 0.01)'),
    ('densidad_beta_incorrecta', 'return ' + beta, 'return ' + beta.replace('12.0', '10.0')),
    ('M_beta_incorrecta', 'M_BETA = 2.0', 'M_BETA = 1.5'),
    ('denominador_beta_2_01', b, b.replace('M_BETA)', '(M_BETA + 0.01))')),
    ('aceptacion_beta_invertida', condition, 'if (rng.random() > densidad(x) / envolvente if densidad is _densidad_beta else rng.random() < densidad(x) / envolvente):'),
    ('cuenta_beta_solo_aceptadas', 'return muestras, intentos', 'return muestras, (aceptadas if densidad is _densidad_beta else intentos)'),
    ('propuesta_beta_sobrante', 'return muestras, intentos', 'if densidad is _densidad_beta:\n        rng.uniform(0.0, 1.0)\n        rng.random()\n    return muestras, intentos'),
    ('extremos_beta', 'return ' + beta, 'return 0.1 if x in (0.0, 1.0) else (' + beta + ')'),
]
runner = '''import io, json, sys, types, unittest
mod = types.ModuleType('acotadas')
sys.modules['acotadas'] = mod
exec(compile(sys.stdin.read(), '<mutacion-en-memoria>', 'exec'), mod.__dict__)
import test_acotadas
suite = unittest.defaultTestLoader.loadTestsFromModule(test_acotadas)
r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
print(json.dumps({'tests': r.testsRun, 'failures': len(r.failures), 'errors': len(r.errors), 'detectors': sorted({t.id().split(' (')[0] for t, _ in r.failures + r.errors}), 'error_types': [tb.strip().splitlines()[-1] for _, tb in r.errors], 'detected': not r.wasSuccessful()}))
'''


def evaluate(text):
    r = subprocess.run([sys.executable, '-B', '-c', runner], input=text,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=15)
    if r.returncode:
        raise RuntimeError('Infraestructura/importacion: ' + r.stdout)
    return json.loads(r.stdout)


baseline = evaluate(source)
assert baseline['tests'] == 36 and not baseline['detected'], baseline
print('Original:', json.dumps(baseline), flush=True)
for name, old, new in mutations:
    assert source.count(old) == 1, name
    result = evaluate(source.replace(old, new))
    assert result['tests'] == baseline['tests'], result
    assert not any('_FailedTest' in t for t in result['detectors']), result
    # Los StopIteration solo provienen de secuencias finitas de mocks.
    assert all(e == 'StopIteration' for e in result['error_types']), result
    assert result['detected'] and result['failures'] > 0, (name, result)
    assert hashes() == before
    print(name, json.dumps(result), flush=True)
assert len(mutations) == 19
print('19/19 detectadas; hashes de los tres archivos intactos.')
'@ | & $py -B -
```

Requisitos: [Issue #1](https://github.com/Jaimewww/ape10-simulacion/issues/1), contrato de `esperas.py` y acuerdo del equipo comunicado para esta fase.
