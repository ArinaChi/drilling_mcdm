"""Fuzzy TOPSIS — Chen (2000).

Реализация по статье:
    Chen C.-T. Extensions of the TOPSIS for group decision-making under
    fuzzy environment // Fuzzy Sets and Systems 114 (2000): 1-9.

Шаги:
1. Каждое значение в матрице решений приводится к треугольному нечёткому
   числу (TFN, ã = (l, m, u)):
      - quantitative: (0.9x, x, 1.1x) — 10% неопределённость;
      - score 1..5:   из CHEN_SCALE (см. config.py).
2. Веса w_j также TFN; в MVP — равные веса 1/n.
3. Нормализация Chen (отдельно для benefit/cost):
      benefit: r̃_ij = (l/u*, m/u*, u/u*)   где u* = max u_ij по столбцу j
      cost:    r̃_ij = (l*/u, l*/m, l*/l)   где l* = min l_ij по столбцу j
4. Взвешенная нормализация: ṽ_ij = r̃_ij ⊗ w̃_j.
5. FPIS A* = ((1,1,1), …, (1,1,1)); FNIS A⁻ = ((0,0,0), …, (0,0,0)).
6. Vertex-distance:
      d(ã, b̃) = sqrt( ((a_l−b_l)² + (a_m−b_m)² + (a_u−b_u)²) / 3 ).
7. d_i* = Σ_j d(ṽ_ij, (1,1,1));   d_i⁻ = Σ_j d(ṽ_ij, (0,0,0)).
8. Коэффициент близости: CC_i = d_i⁻ / (d_i* + d_i⁻).
9. Ранг — по убыванию CC.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
import math
import numpy as np
import pandas as pd

from drilling_mcdm import config as C


@dataclass(frozen=True)
class TFN:
    l: float
    m: float
    u: float

    def __mul__(self, other: "TFN") -> "TFN":
        return TFN(self.l * other.l, self.m * other.m, self.u * other.u)

    def to_tuple(self) -> tuple[float, float, float]:
        return (self.l, self.m, self.u)


def value_to_tfn(value: float, kind: str) -> TFN:
    """Преобразовать значение критерия в TFN.

    kind='quantitative' — (0.9x, x, 1.1x).
    kind='score'        — из CHEN_SCALE по целочисленному баллу 1..5.
    """
    if kind == "score":
        ival = int(round(value))
        ival = max(1, min(5, ival))
        l, m, u = C.CHEN_SCALE[ival]
        return TFN(l, m, u)
    if value < 0:
        # для безопасности — переворачиваем
        return TFN(C.TFN_HIGH_FACTOR * value, value, C.TFN_LOW_FACTOR * value)
    return TFN(C.TFN_LOW_FACTOR * value, value, C.TFN_HIGH_FACTOR * value)


def _vertex_distance(a: TFN, b: TFN) -> float:
    return math.sqrt(((a.l - b.l) ** 2 + (a.m - b.m) ** 2 + (a.u - b.u) ** 2) / 3.0)


def rank(
    K: pd.DataFrame,
    weights: dict[str, float] | pd.Series | None = None,
    directions: dict[str, str] | None = None,
    kinds: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Применить Fuzzy TOPSIS к матрице K (строки — альтернативы, колонки — критерии).

    Возвращает DataFrame с колонками: 'd_plus', 'd_minus', 'CC', 'Rank'.
    """
    if directions is None:
        directions = C.DIRECTIONS
    if kinds is None:
        kinds = C.CRITERION_TYPES
    if weights is None:
        w = {c: 1.0 / len(K.columns) for c in K.columns}
    else:
        w = dict(weights)

    # Шаг 1: значения → TFN
    M = {}
    for crit in K.columns:
        kind = kinds.get(crit, "quantitative")
        M[crit] = [value_to_tfn(float(v), kind) for v in K[crit]]

    # Шаг 3: нормализация Chen по столбцам
    norm: dict[str, list[TFN]] = {}
    for crit, col in M.items():
        if directions[crit] == "+":
            u_star = max(t.u for t in col)
            u_star = u_star if u_star > 0 else 1e-12
            norm[crit] = [TFN(t.l / u_star, t.m / u_star, t.u / u_star) for t in col]
        else:
            l_star = min(t.l for t in col)
            l_star = l_star if l_star > 0 else 1e-12
            norm[crit] = [TFN(l_star / t.u, l_star / t.m, l_star / t.l) for t in col]

    # Шаг 4: взвешивание
    weighted: dict[str, list[TFN]] = {}
    for crit, col in norm.items():
        w_crit = float(w[crit])
        w_tfn = TFN(w_crit, w_crit, w_crit)
        weighted[crit] = [t * w_tfn for t in col]

    # Шаг 5–7: расстояния до FPIS/FNIS
    fpis = TFN(1.0, 1.0, 1.0)
    fnis = TFN(0.0, 0.0, 0.0)
    d_plus = []
    d_minus = []
    for i, code in enumerate(K.index):
        dp = sum(_vertex_distance(weighted[crit][i], fpis) for crit in K.columns)
        dm = sum(_vertex_distance(weighted[crit][i], fnis) for crit in K.columns)
        d_plus.append(dp)
        d_minus.append(dm)

    d_plus = np.array(d_plus)
    d_minus = np.array(d_minus)
    cc = d_minus / (d_plus + d_minus)
    rank_values = pd.Series(cc, index=K.index).rank(ascending=False, method="min").astype(int)

    return pd.DataFrame(
        {"d_plus": d_plus, "d_minus": d_minus, "CC": cc, "Rank": rank_values.values},
        index=K.index,
    )
