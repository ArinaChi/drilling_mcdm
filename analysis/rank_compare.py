"""Сравнение ранжирований нескольких ММПР-методов.

Метрики:
    - Spearman ρ — корреляция рангов (попарно между методами);
    - Kendall  τ — корреляция «согласованных пар» (попарно);
    - Kendall  W — общий коэффициент согласия (по всем методам сразу).

Также вычисляется доля совпадений в топ-K (top_k_agreement) — практически
важный показатель: даже при умеренной ρ можно иметь согласованный лидер,
и наоборот.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd
from scipy import stats


@dataclass(frozen=True)
class RankComparison:
    spearman: pd.DataFrame   # m × m, ρ между методами
    kendall_tau: pd.DataFrame  # m × m
    kendall_w: float         # коэффициент согласия Кендалла
    chi2_w: float            # χ²-статистика для W
    p_value_w: float         # p-value согласия
    top3_agreement: pd.DataFrame   # m × m, доля совпадений в top-3
    top5_agreement: pd.DataFrame


def _ranks_dataframe(rankings: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Извлечь столбец 'Rank' каждого метода в общий DataFrame (alts × methods)."""
    out = pd.DataFrame()
    for name, df in rankings.items():
        out[name] = df["Rank"]
    return out


def kendall_w(ranks_matrix: pd.DataFrame) -> tuple[float, float, float]:
    """Kendall's W (coefficient of concordance) для ranks (alts × methods).

    Возвращает (W, chi², p-value). При W = 1 — все методы согласны; при W = 0 —
    случайные ранжирования.

    Формула (без учёта связей):
        W = 12 · S / [m² · (n³ - n)],
        где S = Σ (R_i - mean R)², R_i — сумма рангов i-й альтернативы по m методам,
        n — число альтернатив, m — число методов.
    """
    n, m = ranks_matrix.shape
    R = ranks_matrix.sum(axis=1).values
    mean_R = R.mean()
    S = float(np.sum((R - mean_R) ** 2))
    W = 12.0 * S / (m * m * (n ** 3 - n))
    chi2 = m * (n - 1) * W
    p_value = float(1.0 - stats.chi2.cdf(chi2, df=n - 1))
    return float(W), float(chi2), p_value


def top_k_agreement(rankings: dict[str, pd.DataFrame], k: int) -> pd.DataFrame:
    """Попарная матрица: доля общих альтернатив в топ-K между методами."""
    methods = list(rankings.keys())
    top_sets = {
        name: set(df.sort_values("Rank").head(k).index.tolist())
        for name, df in rankings.items()
    }
    out = pd.DataFrame(0.0, index=methods, columns=methods)
    for a in methods:
        for b in methods:
            inter = len(top_sets[a] & top_sets[b])
            out.loc[a, b] = inter / k
    return out


def compare(rankings: dict[str, pd.DataFrame]) -> RankComparison:
    """Полный набор статистик согласованности ранжирований."""
    ranks = _ranks_dataframe(rankings)
    methods = list(rankings.keys())

    # Попарные Spearman и Kendall
    sp = pd.DataFrame(1.0, index=methods, columns=methods)
    kt = pd.DataFrame(1.0, index=methods, columns=methods)
    for i, a in enumerate(methods):
        for j, b in enumerate(methods):
            if i >= j:
                continue
            rho, _ = stats.spearmanr(ranks[a], ranks[b])
            tau, _ = stats.kendalltau(ranks[a], ranks[b])
            sp.loc[a, b] = sp.loc[b, a] = float(rho)
            kt.loc[a, b] = kt.loc[b, a] = float(tau)

    W, chi2, p = kendall_w(ranks)
    top3 = top_k_agreement(rankings, 3)
    top5 = top_k_agreement(rankings, 5)

    return RankComparison(
        spearman=sp, kendall_tau=kt,
        kendall_w=W, chi2_w=chi2, p_value_w=p,
        top3_agreement=top3, top5_agreement=top5,
    )
