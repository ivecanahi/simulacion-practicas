"""Practica 10: generation and analysis of probability distributions.

Generates 10 000 samples for nine distributions (fixed seed), compares
experimental vs theoretical mean/variance/std, saves one plot per
distribution and a comparison table. Also runs the acceptance-rejection
demo (f(x)=2x, g=U(0,1), M=2) to compare the acceptance rate with the
theoretical efficiency of 50 %.

Usage: python distribuciones.py   (from this folder)
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

SEED = 42
N = 10_000
OUT = Path(__file__).resolve().parent.parent / "results"

# name -> (frozen scipy distribution, parameter description)
DISTS = {
    "Uniforme": (stats.uniform(loc=0, scale=10), "a=0, b=10"),
    "Beta": (stats.beta(a=2, b=5), "alpha=2, beta=5"),
    "Erlang": (stats.erlang(a=3, scale=2), "k=3, lambda=0.5 (scale=2)"),
    "Triangular": (stats.triang(c=0.3, loc=0, scale=10), "min=0, moda=3, max=10"),
    "Exponencial": (stats.expon(scale=2), "lambda=0.5 (scale=2)"),
    "Gamma": (stats.gamma(a=2.5, scale=2), "k=2.5, theta=2"),
    "Poisson": (stats.poisson(mu=4), "lambda=4"),
    "Johnson": (stats.johnsonsu(a=-1, b=2), "SU: gamma=-1, delta=2, xi=0, lambda=1"),
    "Normal": (stats.norm(loc=50, scale=10), "mu=50, sigma=10"),
}


def plot(name, dist, x, path):
    """Histogram + theoretical pdf/pmf + experimental and theoretical means."""
    fig, ax = plt.subplots(figsize=(7, 4))
    if name == "Poisson":
        ks = np.arange(x.min(), x.max() + 1)
        ax.hist(x, bins=np.arange(x.min() - 0.5, x.max() + 1.5), density=True,
                alpha=0.6, label="Histograma")
        ax.plot(ks, dist.pmf(ks), "ro-", label="PMF teorica")
    else:
        ax.hist(x, bins=50, density=True, alpha=0.6, label="Histograma")
        xs = np.linspace(x.min(), x.max(), 400)
        ax.plot(xs, dist.pdf(xs), "r-", label="PDF teorica")
    ax.axvline(x.mean(), color="green", ls="--", label=f"Media exp. = {x.mean():.3f}")
    ax.axvline(dist.mean(), color="black", ls=":", label=f"Media teo. = {dist.mean():.3f}")
    ax.set(title=f"{name} (n={len(x):,})", xlabel="x", ylabel="Densidad / probabilidad")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def acceptance_rejection(rng, n):
    """Von Neumann method for f(x)=2x on [0,1], g=U(0,1), M=2. Returns (accepted, rate)."""
    x = rng.random(n)
    u = rng.random(n)
    accepted = x[u <= x]  # R = f(x)/(M g(x)) = x
    return accepted, len(accepted) / n


SIZES = [100, 1_000, 10_000, 100_000]


def convergence(seed=SEED):
    """Relative error (%) of the experimental mean and variance for growing n."""
    rows = []
    for name, (dist, _) in DISTS.items():
        for n in SIZES:
            x = dist.rvs(size=n, random_state=np.random.default_rng(seed))
            rows.append({
                "Distribucion": name, "n": n,
                "Error media (%)": abs(x.mean() - dist.mean()) / abs(dist.mean()) * 100,
                "Error varianza (%)": abs(x.var(ddof=1) - dist.var()) / dist.var() * 100,
            })
    df = pd.DataFrame(rows).round(4)
    df.to_csv(OUT / "convergencia_n.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, col in zip(axes, ["Error media (%)", "Error varianza (%)"]):
        for name, g in df.groupby("Distribucion", sort=False):
            ax.plot(g["n"], g[col].clip(lower=1e-4), marker="o", ms=3, label=name)
        ax.set(xscale="log", yscale="log", title=col, xlabel="n", ylabel="Error relativo (%)")
        ax.grid(alpha=0.3)
    axes[1].legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "convergencia_n.png", dpi=120)
    plt.close(fig)
    return df


def main():
    OUT.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)
    rows = []
    for name, (dist, params) in DISTS.items():
        x = dist.rvs(size=N, random_state=rng)
        rows.append({
            "Distribucion": name, "Parametros": params,
            "Media teorica": dist.mean(), "Media experimental": x.mean(),
            "Varianza teorica": dist.var(), "Varianza experimental": x.var(ddof=1),
            "Desv. teorica": dist.std(), "Desv. experimental": x.std(ddof=1),
        })
        plot(name, dist, x, OUT / f"{name.lower()}.png")

    table = pd.DataFrame(rows).round(4)
    table.to_csv(OUT / "tabla_comparativa.csv", index=False)
    print(table.drop(columns="Parametros").to_string(index=False))

    convergence()

    acc, rate = acceptance_rejection(rng, N)
    print(f"\nAceptacion-rechazo: {len(acc)}/{N} aceptados, "
          f"tasa = {rate:.2%} (teorica 50 %), media = {acc.mean():.4f} (teorica 0.6667)")


if __name__ == "__main__":
    main()
