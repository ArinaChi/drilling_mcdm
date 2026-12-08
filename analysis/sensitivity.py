"""Анализ чувствительности ранжирования к весам и к значениям K.

Реализованы два подхода:

  1. Tornado по весам — каждый вес w_i варьируется на ±20 % (с пропорциональной
     ренормировкой остальных весов), пересчитывается ранкинг, фиксируется
     смена лидера и изменение ранга топ-3.

  2. Monte-Carlo по значениям K — каждое значение K_ij умножается на случайный
     множитель ~N(1, σ) (σ = 0.05), пересчитывается ранкинг. Статистика по
     1000 прогонам показывает, насколько ранг устойчив к шуму данных.

Оба анализа применяются к выбранному методу (по умолчанию Fuzzy TOPSIS с
AHP-весами — основной кандидат на защите).
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable
import numpy as np
import pandas as pd

from drilling_mcdm.mcdm.fuzzy_topsis import rank as fuzzy_topsis_rank


# Тип функции ранжирования: (K, weights) -> DataFrame с колонкой 'Rank'
RankFn = Callable[[pd.DataFrame, pd.Series], pd.DataFrame]


@dataclass(frozen=True)
class TornadoRow:
    criterion: str
    base_weight: float
    new_top1_at_minus: str
    new_top1_at_plus: str
    delta_rank_leader_at_minus: int
    delta_rank_leader_at_plus: int
    leader_changes: int  # 0, 1, or 2 — сколько раз сменился лидер


def _renormalize_with_perturb(weights: pd.Series, crit: str, factor: float) -> pd.Series:
    """Увеличить вес crit на (factor − 1)·w_crit, пропорционально уменьшить
    остальные так, чтобы сумма осталась 1."""
    w_new = weights.copy().astype(float)
    delta = w_new[crit] * (factor - 1.0)
    w_new[crit] = w_new[crit] + delta
    # пропорциональное уменьшение остальных
    others = w_new.index.drop(crit)
    total_others = w_new[others].sum()
    if total_others > 1e-12:
        w_new[others] = w_new[others] * (1.0 - w_new[crit]) / total_others
    return w_new


def tornado_weights(
    K: pd.DataFrame,
    base_weights: pd.Series,
    rank_fn: RankFn,
    delta: float = 0.20,
) -> pd.DataFrame:
    """Изменить каждый вес на ±delta·w_i и зафиксировать, как меняется ранг.

    Возвращает DataFrame с одной строкой на критерий:
        base_leader, leader_at_minus, leader_at_plus,
        delta_rank_leader_at_minus, delta_rank_leader_at_plus.
    """
    base_rank = rank_fn(K, base_weights)
    base_leader = base_rank["Rank"].idxmin()
    base_leader_pos = 1   # по определению

    rows = []
    for crit in base_weights.index:
        w_low = _renormalize_with_perturb(base_weights, crit, 1.0 - delta)
        w_high = _renormalize_with_perturb(base_weights, crit, 1.0 + delta)

        rk_low = rank_fn(K, w_low)
        rk_high = rank_fn(K, w_high)

        leader_low = rk_low["Rank"].idxmin()
        leader_high = rk_high["Rank"].idxmin()
        rank_base_leader_low = int(rk_low.loc[base_leader, "Rank"])
        rank_base_leader_high = int(rk_high.loc[base_leader, "Rank"])

        rows.append({
            "criterion": crit,
            "base_weight": float(base_weights[crit]),
            "leader_at_minus": leader_low,
            "leader_at_plus": leader_high,
            "delta_rank_at_minus": rank_base_leader_low - base_leader_pos,
            "delta_rank_at_plus": rank_base_leader_high - base_leader_pos,
            "leader_changes_at_minus": int(leader_low != base_leader),
            "leader_changes_at_plus": int(leader_high != base_leader),
        })
    return pd.DataFrame(rows).set_index("criterion")


def monte_carlo(
    K: pd.DataFrame,
    weights: pd.Series,
    rank_fn: RankFn,
    n_iter: int = 1000,
    sigma: float = 0.05,
    seed: int = 42,
) -> pd.DataFrame:
    """Прогнать ранжирование под мультипликативным шумом и собрать статистику.

    Возвращает DataFrame со статистикой по каждой альтернативе:
        rank_mean, rank_median, rank_std,
        p_top1, p_top3, p_top5 — вероятность попадания в топ-K.
    """
    rng = np.random.default_rng(seed)
    alts = K.index.tolist()
    n = len(alts)
    ranks_arr = np.zeros((n_iter, n), dtype=float)
    for i in range(n_iter):
        noise = rng.normal(loc=1.0, scale=sigma, size=K.shape)
        K_noisy = pd.DataFrame(K.values * noise, index=K.index, columns=K.columns)
        # Сохраняем целочисленность для балльных критериев — round + clip 1..5
        for crit in K.columns:
            if K[crit].dtype.kind in "iu" or K[crit].between(1, 5).all():
                K_noisy[crit] = K_noisy[crit].round().clip(1, 5)
        rk = rank_fn(K_noisy, weights)
        ranks_arr[i] = rk["Rank"].values

    df = pd.DataFrame({
        "rank_mean":   ranks_arr.mean(axis=0),
        "rank_median": np.median(ranks_arr, axis=0),
        "rank_std":    ranks_arr.std(axis=0),
        "p_top1":      (ranks_arr <= 1.0001).mean(axis=0),
        "p_top3":      (ranks_arr <= 3.0001).mean(axis=0),
        "p_top5":      (ranks_arr <= 5.0001).mean(axis=0),
    }, index=alts)
    return df.sort_values("rank_mean")


def fuzzy_topsis_rank_fn(K: pd.DataFrame, w: pd.Series) -> pd.DataFrame:
    """Адаптер Fuzzy TOPSIS под сигнатуру RankFn."""
    return fuzzy_topsis_rank(K, weights=w)
