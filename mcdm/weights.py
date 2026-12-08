"""Расчёт весов критериев.

Два способа:
    - equal_weights(crits)  — равные веса w_i = 1/n
    - ahp_weights(matrix)   — метод Саати: главный собственный вектор
                              нормированной попарной матрицы; CR ≤ 0.10
                              признаётся приемлемым [Saaty 1980].

Согласованность матрицы вычисляется по:
    CI = (λ_max − n) / (n − 1)
    CR = CI / RI(n)
где RI(n) — Random Index из Saaty 1980 (см. config.SAATY_RI).
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable, Sequence
import numpy as np
import pandas as pd

from drilling_mcdm import config as C


@dataclass(frozen=True)
class AHPResult:
    """Результат расчёта весов методом AHP."""
    weights: pd.Series   # нормированные приоритеты, sum = 1
    lambda_max: float    # главное собственное значение
    CI: float            # consistency index
    CR: float            # consistency ratio (= CI / RI)
    is_consistent: bool  # CR ≤ SAATY_CR_THRESHOLD


def equal_weights(crits: Sequence[str]) -> pd.Series:
    """Равные веса для перечня критериев."""
    n = len(crits)
    return pd.Series([1.0 / n] * n, index=list(crits), name="weights_equal")


def _principal_eigen(matrix: np.ndarray) -> tuple[float, np.ndarray]:
    """Вернуть (λ_max, v) — главное собственное значение и собственный вектор.

    Принципиальный собственный вектор соответствует максимальному
    действительному собственному значению (теорема Перрона-Фробениуса
    для положительной матрицы).
    """
    eigvals, eigvecs = np.linalg.eig(matrix)
    # Выбираем максимальное по действительной части
    idx = int(np.argmax(eigvals.real))
    lam = float(eigvals[idx].real)
    v = np.abs(eigvecs[:, idx].real)  # знаки могут быть переключены
    return lam, v


def ahp_weights(
    matrix: np.ndarray,
    crits: Sequence[str] | None = None,
) -> AHPResult:
    """Веса по методу AHP (главный собственный вектор + CR-проверка).

    matrix — квадратная попарная матрица (Saaty 1..9 шкала).
    crits  — имена критериев для индексации Series; по умолчанию K1..Kn.
    """
    n = matrix.shape[0]
    assert matrix.shape == (n, n), "AHP-матрица должна быть квадратной"

    lam_max, v = _principal_eigen(matrix)
    weights_arr = v / v.sum()

    # Индекс согласованности
    CI = (lam_max - n) / (n - 1) if n > 1 else 0.0
    RI = C.SAATY_RI.get(n, 1.5)
    CR = CI / RI if RI > 0 else 0.0

    if crits is None:
        crits = [f"K{i + 1}" for i in range(n)]
    weights = pd.Series(weights_arr, index=list(crits), name="weights_ahp")

    return AHPResult(
        weights=weights,
        lambda_max=lam_max,
        CI=float(CI),
        CR=float(CR),
        is_consistent=bool(CR <= C.SAATY_CR_THRESHOLD),
    )


def consistency_ratio(matrix: np.ndarray) -> float:
    """Только CR матрицы (без расчёта весов)."""
    return ahp_weights(matrix).CR
