"""AHP-ранкинг альтернатив (Saaty 1980).

Реализация работает в двух режимах:

  1. Веса критериев задаются заранее (например, из попарной матрицы 8×8 →
     mcdm.weights.ahp_weights). Это стандартный 2-уровневый AHP.

  2. Приоритеты альтернатив внутри каждого критерия рассчитываются из
     значений K-матрицы автоматически: парная матрица 15×15 заполняется
     отношениями  a_ij = K_i / K_j  (с учётом направления оптимизации и
     ограничения шкалы Саати [1/9, 9]). Это «numeric-AHP» — стандартный
     приём для крупных задач, где попарное сравнение всех альтернатив
     экспертом неподъёмно (см. Saaty 1980 §3).

Итоговый скор альтернативы j:
     S_j = Σ_i  w_i · p_ij
где p_ij — приоритет альтернативы j по критерию i.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.mcdm.weights import ahp_weights, equal_weights


SAATY_MAX = 9.0
SAATY_MIN = 1.0 / 9.0


def _pairwise_from_values(values: np.ndarray, direction: str) -> np.ndarray:
    """Построить парную матрицу из значений одного критерия.

    direction = '+' (benefit): a_ij = K_i / K_j  — больше K_i ⇒ предпочтительнее
    direction = '-' (cost):    a_ij = K_j / K_i  — меньше K_i ⇒ предпочтительнее
    Каждое значение клипуется в [1/9, 9] (шкала Саати).
    """
    n = len(values)
    v = np.asarray(values, dtype=float)
    eps = 1e-12

    # Векторизованный расчёт всех отношений
    if direction == "+":
        ratio = v[:, None] / np.maximum(v[None, :], eps)
    else:
        ratio = v[None, :] / np.maximum(v[:, None], eps)

    return np.clip(ratio, SAATY_MIN, SAATY_MAX)


def rank(
    K: pd.DataFrame,
    weights: pd.Series | None = None,
    directions: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Применить AHP к матрице K (строки — альтернативы, колонки — критерии).

    Возвращает DataFrame с колонками 'Score', 'Rank', 'AvgCR' (средний CR
    по авто-матрицам альтернатив).
    """
    if directions is None:
        directions = C.DIRECTIONS
    if weights is None:
        weights = equal_weights(K.columns)

    # Для каждого критерия — приоритеты альтернатив
    priorities = pd.DataFrame(index=K.index, columns=K.columns, dtype=float)
    cr_per_crit: dict[str, float] = {}

    for crit in K.columns:
        vals = K[crit].values.astype(float)
        M = _pairwise_from_values(vals, directions[crit])
        res = ahp_weights(M, crits=K.index.tolist())
        priorities[crit] = res.weights.values
        cr_per_crit[crit] = res.CR

    # Агрегация: S_j = Σ_i w_i · p_ij
    scores = (priorities * weights).sum(axis=1)
    ranks = scores.rank(ascending=False, method="min").astype(int)

    return pd.DataFrame({
        "Score": scores,
        "Rank": ranks,
        "AvgCR": float(np.mean(list(cr_per_crit.values()))),
    }, index=K.index)
