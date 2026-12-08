"""Графики для технологической главы диссертации.

Все функции сохраняют PNG в указанную папку и возвращают полный путь.
Стиль соответствует существующему `_npv_chart.png`: одинаковая палитра,
TimesNewRoman/DejaVu Serif, dpi=180, минимум визуального шума.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


ACCENT = "#1a4f8b"
ACCENT_LIGHT = "#7fa6cf"
WARN = "#b8421a"
GREEN = "#2e7d32"


def _setup_axis(ax, title: str | None = None, xlabel: str | None = None,
                ylabel: str | None = None):
    ax.grid(True, alpha=0.3, linestyle="--", linewidth=0.5)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, fontsize=12, pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=11)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=11)


def fig_ranks_bars(
    rankings: dict[str, pd.DataFrame],
    alts: pd.DataFrame,
    top_k: int = 8,
    out_path: Path | str = "fig_ranks_bars.png",
) -> Path:
    """Сгруппированные бар-чарты рангов топ-K альтернатив по каждому методу."""
    # Выбираем топ-K по сумме рангов
    ranks_df = pd.DataFrame({name: r["Rank"] for name, r in rankings.items()})
    rank_sum = ranks_df.sum(axis=1)
    top_codes = rank_sum.nsmallest(top_k).index.tolist()

    methods = list(rankings.keys())
    n_methods = len(methods)
    width = 0.8 / n_methods

    fig, ax = plt.subplots(figsize=(9.0, 4.5), dpi=180)
    x = np.arange(len(top_codes))
    colors = [ACCENT, ACCENT_LIGHT, GREEN, WARN, "#777777"][:n_methods]

    for j, method in enumerate(methods):
        ranks = ranks_df.loc[top_codes, method].values
        bars = ax.bar(x + (j - n_methods / 2 + 0.5) * width, ranks, width,
                      label=method, color=colors[j], edgecolor="black", linewidth=0.5)

    ax.set_xticks(x)
    ax.set_xticklabels(top_codes)
    ax.invert_yaxis()  # ранг 1 наверху
    ax.set_ylim(top=0.5, bottom=ranks_df.max().max() + 0.5)
    _setup_axis(ax,
                title="Ранги топ-альтернатив по методам ММПР",
                xlabel="Альтернатива",
                ylabel="Ранг (1 = лучший)")
    ax.legend(loc="lower right", fontsize=9, framealpha=0.95, ncol=2)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return Path(out_path)


def fig_spearman_heatmap(spearman: pd.DataFrame,
                        out_path: Path | str = "fig_spearman.png") -> Path:
    """Тепловая карта попарной корреляции Спирмена 5×5."""
    fig, ax = plt.subplots(figsize=(6.0, 5.0), dpi=180)
    cmap = LinearSegmentedColormap.from_list(
        "spear", ["#ffffff", ACCENT_LIGHT, ACCENT], N=100,
    )
    im = ax.imshow(spearman.values, cmap=cmap, vmin=0.5, vmax=1.0, aspect="auto")
    ax.set_xticks(range(len(spearman.columns)))
    ax.set_yticks(range(len(spearman.index)))
    ax.set_xticklabels(spearman.columns, rotation=30, ha="right")
    ax.set_yticklabels(spearman.index)
    # Числовые подписи
    for i in range(len(spearman.index)):
        for j in range(len(spearman.columns)):
            v = spearman.iloc[i, j]
            color = "white" if v >= 0.85 else "black"
            ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                    color=color, fontsize=10)
    ax.set_title("Корреляция Спирмена ρ между методами ММПР", fontsize=12, pad=10)
    fig.colorbar(im, ax=ax, shrink=0.8, label="ρ")
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return Path(out_path)


def fig_weight_tornado(
    tornado: pd.DataFrame,
    base_leader: str,
    out_path: Path | str = "fig_tornado.png",
) -> Path:
    """Tornado-plot: изменение ранга базового лидера при ±20% по каждому весу.

    Положительная δ = ранг увеличился (хуже); отрицательная = улучшение.
    """
    crits = tornado.index.tolist()
    delta_minus = tornado["delta_rank_at_minus"].values
    delta_plus  = tornado["delta_rank_at_plus"].values

    fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=180)
    y = np.arange(len(crits))
    ax.barh(y, -delta_minus, color=GREEN, alpha=0.7,
            label="−20 % веса (лидер улучшается влево)", edgecolor="black", linewidth=0.5)
    ax.barh(y, delta_plus, color=WARN, alpha=0.7,
            label="+20 % веса (лидер ухудшается вправо)", edgecolor="black", linewidth=0.5)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels(crits)
    _setup_axis(ax,
                title=f"Чувствительность лидера ({base_leader}) к изменению весов",
                xlabel="Изменение ранга лидера (положительное = ухудшение)")
    ax.legend(loc="lower right", fontsize=9, framealpha=0.95)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return Path(out_path)


def fig_mc_boxplot(mc_stats: pd.DataFrame,
                   top_k: int = 8,
                   out_path: Path | str = "fig_mc.png") -> Path:
    """Распределение среднего ранга при Monte-Carlo (top-K по среднему рангу)."""
    top = mc_stats.head(top_k)
    fig, ax = plt.subplots(figsize=(8.0, 4.5), dpi=180)
    x = np.arange(len(top))

    # Бар = mean rank, errorbar = ±std
    ax.bar(x, top["rank_mean"].values, yerr=top["rank_std"].values,
           color=ACCENT, alpha=0.8, edgecolor="black", linewidth=0.5,
           error_kw={"ecolor": "black", "capsize": 4})

    # Числовые подписи: p_top3 и p_top1
    for i, (code, row) in enumerate(top.iterrows()):
        ax.text(i, row["rank_mean"] + row["rank_std"] + 0.2,
                f"p₁={row['p_top1']:.2f}\np₃={row['p_top3']:.2f}",
                ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x)
    ax.set_xticklabels(top.index)
    ax.invert_yaxis()
    _setup_axis(ax,
                title="Устойчивость ранга при шуме ±5 % (1000 Monte-Carlo прогонов)",
                xlabel="Альтернатива",
                ylabel="Средний ранг ± σ")
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return Path(out_path)
