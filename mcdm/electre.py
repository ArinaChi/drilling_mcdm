"""ELECTRE I (Roy 1968) — упрощённая outranking-схема.

Для каждой пары альтернатив (a, b) вычисляются:

  Индекс согласия:
    c(a, b) = Σ {w_i : g_i(a) лучше или равно g_i(b)} / Σ w_i

  Индекс несогласия:
    d(a, b) = max_i [(g_i(b) - g_i(a)) / range(g_i)]   для критериев,
                                                       где b строго лучше a;
    d(a, b) = 0 если таких критериев нет.

Соотношение «a outranks b» при заданных порогах c* и d*:
    a S b ⇔ c(a, b) ≥ c* и d(a, b) ≤ d*

Для ранжирования (а не только выбора kernel) используется чистый поток
согласия:
    φ⁺(a) = Σ_b c(a, b),
    φ⁻(a) = Σ_b c(b, a),
    net_score(a) = φ⁺(a) − φ⁻(a).

Альтернатива с максимальным net_score — лидер.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.mcdm.weights import equal_weights


def _better_or_equal(g_a: float, g_b: float, direction: str) -> bool:
    """g_a ≥ g_b в направлении critерия (для benefit — больше лучше)."""
    if direction == "+":
        return g_a >= g_b
    return g_a <= g_b


def _strictly_better(g_a: float, g_b: float, direction: str) -> bool:
    if direction == "+":
        return g_a > g_b
    return g_a < g_b


def compute_concordance_discordance(
    K: pd.DataFrame,
    weights: pd.Series,
    directions: dict[str, str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Построить полные матрицы согласия и несогласия (m × m)."""
    alts = K.index.tolist()
    m = len(alts)
    crits = K.columns.tolist()
    w_total = float(weights.sum())

    # Размах каждого критерия (для нормировки несогласия)
    ranges = {c: float(K[c].max() - K[c].min()) for c in crits}

    Cm = pd.DataFrame(0.0, index=alts, columns=alts)
    Dm = pd.DataFrame(0.0, index=alts, columns=alts)

    for i, a in enumerate(alts):
        for j, b in enumerate(alts):
            if i == j:
                Cm.iloc[i, j] = np.nan
                Dm.iloc[i, j] = np.nan
                continue
            # Согласие: сумма весов критериев, где a не хуже b
            c_sum = 0.0
            d_max = 0.0
            for crit in crits:
                ga = K.at[a, crit]
                gb = K.at[b, crit]
                direction = directions[crit]
                if _better_or_equal(ga, gb, direction):
                    c_sum += float(weights[crit])
                if _strictly_better(gb, ga, direction):
                    rng = ranges[crit]
                    if rng > 1e-12:
                        diff = (gb - ga) if direction == "+" else (ga - gb)
                        d_max = max(d_max, diff / rng)
            Cm.iloc[i, j] = c_sum / w_total
            Dm.iloc[i, j] = d_max

    return Cm, Dm


def rank(
    K: pd.DataFrame,
    weights: pd.Series | None = None,
    directions: dict[str, str] | None = None,
    c_star: float = 0.65,
    d_star: float = 0.35,
) -> tuple[pd.DataFrame, dict]:
    """Ранжирование ELECTRE I через net concordance flow.

    Дополнительно возвращает диагностические сведения:
        'outranking_pairs' — список пар (a, b), где a outranks b при порогах;
        'kernel'           — множество не-доминируемых альтернатив.
    """
    if directions is None:
        directions = C.DIRECTIONS
    if weights is None:
        weights = equal_weights(K.columns)

    Cm, Dm = compute_concordance_discordance(K, weights, directions)

    # Чистые потоки согласия (без учёта порогов)
    phi_plus = Cm.sum(axis=1)        # сумма по строке — за исключением NaN
    phi_minus = Cm.sum(axis=0)       # сумма по столбцу
    net_score = phi_plus - phi_minus
    ranks = net_score.rank(ascending=False, method="min").astype(int)

    # Outranking-отношения при заданных порогах (для kernel и диагностики)
    outranks: dict[str, list[str]] = {a: [] for a in K.index}
    for a in K.index:
        for b in K.index:
            if a == b:
                continue
            if Cm.at[a, b] >= c_star and Dm.at[a, b] <= d_star:
                outranks[a].append(b)
    is_dominated = {a: False for a in K.index}
    for a, lst in outranks.items():
        for b in lst:
            is_dominated[b] = True
    kernel = [a for a in K.index if not is_dominated[a]]

    out = pd.DataFrame({
        "phi_plus": phi_plus,
        "phi_minus": phi_minus,
        "NetScore": net_score,
        "Rank": ranks,
    }, index=K.index)

    diag = {
        "c_star": c_star,
        "d_star": d_star,
        "kernel_size": len(kernel),
        "kernel": kernel,
        "concordance_matrix": Cm,
        "discordance_matrix": Dm,
    }
    return out, diag
