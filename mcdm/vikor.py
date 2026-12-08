"""VIKOR — компромиссное ранжирование (Opricovic & Tzeng 2004).

Метод сочетает два показателя:
    S_j — групповое утилити (Manhattan-расстояние от идеала по всем критериям),
    R_j — индивидуальное сожаление (макс. взвешенное отклонение по одному критерию).

Затем строится компромиссный индекс:
    Q_j = v · (S_j - S*) / (S- - S*)  +  (1-v) · (R_j - R*) / (R- - R*)

где v ∈ [0, 1] — «коэффициент стратегии большинства критериев»; стандартно v = 0.5.

Лучшие — те, у кого Q минимально. После ранжирования по Q проверяются два условия
Опричовича (Opricovic 2004):

    C1 (acceptable advantage):  Q(A2) - Q(A1) ≥ DQ, где DQ = 1 / (m - 1).
    C2 (acceptable stability):   A1 — также лучший по S или R.

Если выполнены оба — A1 признаётся компромиссным решением;
если только C2 — компромиссное множество {A1, A2};
если только C1 — {A1, ..., A_m} такие, что Q(A_m) - Q(A1) < DQ.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.mcdm.weights import equal_weights


@dataclass(frozen=True)
class VikorMeta:
    """Метаданные диагностики VIKOR."""
    v: float
    DQ: float
    acceptable_advantage: bool
    acceptable_stability: bool
    compromise_set: list[str]  # коды альтернатив


def _best_worst(col: pd.Series, direction: str) -> tuple[float, float]:
    """Вернуть (f*, f-) — идеальное и анти-идеальное по столбцу."""
    if direction == "+":
        return float(col.max()), float(col.min())
    return float(col.min()), float(col.max())


def rank(
    K: pd.DataFrame,
    weights: pd.Series | None = None,
    directions: dict[str, str] | None = None,
    v: float = 0.5,
) -> tuple[pd.DataFrame, VikorMeta]:
    """Применить VIKOR к матрице решений.

    Возвращает:
        DataFrame с колонками S, R, Q, Rank (индекс — альтернативы);
        VikorMeta с диагностикой компромиссного решения.
    """
    if directions is None:
        directions = C.DIRECTIONS
    if weights is None:
        weights = equal_weights(K.columns)

    m = len(K.index)

    # 1. Идеальные/анти-идеальные значения для каждого критерия
    f_star = {}
    f_minus = {}
    for crit in K.columns:
        fs, fm = _best_worst(K[crit], directions[crit])
        f_star[crit], f_minus[crit] = fs, fm

    # 2. Нормированное «расстояние от идеала»: d_ij = w_i (f*_i - f_ij) / (f*_i - f-_i)
    normalized = pd.DataFrame(index=K.index, columns=K.columns, dtype=float)
    for crit in K.columns:
        denom = f_star[crit] - f_minus[crit]
        if abs(denom) < 1e-12:
            normalized[crit] = 0.0
        else:
            normalized[crit] = (
                float(weights[crit])
                * (f_star[crit] - K[crit]) / denom
            )

    # 3. S и R
    S = normalized.sum(axis=1)
    R = normalized.max(axis=1)

    # 4. Q — компромиссный индекс
    S_star, S_minus = S.min(), S.max()
    R_star, R_minus = R.min(), R.max()
    s_part = (S - S_star) / (S_minus - S_star) if (S_minus - S_star) > 1e-12 else 0.0
    r_part = (R - R_star) / (R_minus - R_star) if (R_minus - R_star) > 1e-12 else 0.0
    Q = v * s_part + (1.0 - v) * r_part

    # 5. Ранжирование (меньший Q — лучше)
    ranks = Q.rank(ascending=True, method="min").astype(int)

    # 6. Проверка условий Опричовича
    Q_sorted = Q.sort_values()
    DQ = 1.0 / (m - 1) if m > 1 else 0.0
    A1, A2 = Q_sorted.index[0], (Q_sorted.index[1] if m > 1 else Q_sorted.index[0])
    C1 = (Q_sorted.iloc[1] - Q_sorted.iloc[0]) >= DQ if m > 1 else True
    # C2: A1 также лидер по S или R
    S_best = S.idxmin()
    R_best = R.idxmin()
    C2 = (A1 == S_best) or (A1 == R_best)

    # Компромиссное множество
    if C1 and C2:
        compromise = [A1]
    elif C2 and not C1:
        compromise = list(Q_sorted.index[:2])
    elif C1 and not C2:
        compromise = [A1]
    else:
        compromise = []
        for i in range(m):
            if (Q_sorted.iloc[i] - Q_sorted.iloc[0]) < DQ:
                compromise.append(Q_sorted.index[i])
            else:
                break

    result = pd.DataFrame({
        "S": S, "R": R, "Q": Q, "Rank": ranks,
    }, index=K.index)

    meta = VikorMeta(
        v=v, DQ=DQ,
        acceptable_advantage=bool(C1),
        acceptable_stability=bool(C2),
        compromise_set=list(compromise),
    )

    return result, meta
