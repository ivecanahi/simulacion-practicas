# Práctica 10: Análisis y generación computacional de distribuciones de probabilidad

Generación de 10 000 muestras (semilla fija 42) para nueve distribuciones, comparación de
media, varianza y desviación estándar experimentales contra las teóricas, y un gráfico por
distribución (histograma normalizado, PDF/PMF teórica y medias).

## Ejecución

```bash
pip install -r requirements.txt
python python/distribuciones.py
```

Salida en `results/`: nueve PNG y `tabla_comparativa.csv`.

## Parámetros

| Distribución | Parámetros |
|---|---|
| Uniforme | a=0, b=10 |
| Beta | α=2, β=5 |
| Erlang | k=3, λ=0.5 |
| Triangular | mín=0, moda=3, máx=10 |
| Exponencial | λ=0.5 |
| Gamma | k=2.5, θ=2 |
| Poisson | λ=4 |
| Johnson SU | γ=-1, δ=2, ξ=0, λ=1 |
| Normal | μ=50, σ=10 |

## Aceptación-rechazo

Demo con f(x)=2x, g=U(0,1), M=2: 4952/10 000 aceptados → tasa 49.52 % frente al 50 % teórico.

## Reporte

[`Reporte_Practica_10.pdf`](Reporte_Practica_10.pdf): tabla comparativa, nueve gráficos, efecto
del tamaño de muestra (`results/convergencia_n.csv`), aplicaciones y preguntas de control.
Falta completar los prompts en la declaración de uso de IA.
