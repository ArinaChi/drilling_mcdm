"""Тесты AHP: согласованность основной матрицы, эталон Саати, авто-матрицы."""
from __future__ import annotations
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import numpy as np

from drilling_mcdm import config as C
from drilling_mcdm.mcdm.weights import ahp_weights, equal_weights, consistency_ratio
from drilling_mcdm.mcdm.ahp import _pairwise_from_values


def test_main_ahp_matrix_consistent():
    """Основная 8×8 матрица в config должна быть согласованной (CR ≤ 0.10)."""
    res = ahp_weights(C.AHP_MATRIX, crits=C.CRITERION_ORDER)
    assert res.is_consistent, \
        f"CR = {res.CR:.4f} > порог {C.SAATY_CR_THRESHOLD}"


def test_main_ahp_weights_sum_to_one():
    res = ahp_weights(C.AHP_MATRIX, crits=C.CRITERION_ORDER)
    assert abs(res.weights.sum() - 1.0) < 1e-9


def test_main_ahp_priority_order():
    """Топ-3 веса должны быть K2, K4, K5 (по заданной экспертной иерархии)."""
    res = ahp_weights(C.AHP_MATRIX, crits=C.CRITERION_ORDER)
    top3 = res.weights.sort_values(ascending=False).head(3).index.tolist()
    assert set(top3) == {"K2", "K4", "K5"}, f"top-3 = {top3}, ожидалось K2/K4/K5"


def test_perfect_consistency_from_weights():
    """Если матрица построена из весов как a_ij = w_i / w_j, то CR ≈ 0."""
    w = np.array([0.4, 0.3, 0.2, 0.1])
    M = w[:, None] / w[None, :]
    cr = consistency_ratio(M)
    assert cr < 1e-6, f"CR должна быть ≈ 0 для идеально-согласованной матрицы, получено {cr}"


def test_saaty_book_example():
    """Эталонный пример из Saaty 1980: выбор автомобиля по 4 критериям.

    Часто цитируемая матрица для критериев (style, reliability, fuel, price):
        S R F P
      S 1 1/2 3 4
      R 2 1 4 5
      F 1/3 1/4 1 2
      P 1/4 1/5 1/2 1

    Ожидаемые приоритеты (из учебника, ±2-3%): R ≈ 0.49, S ≈ 0.30, F ≈ 0.13, P ≈ 0.08.
    """
    M = np.array([
        [1.0,   0.5,   3.0,   4.0  ],
        [2.0,   1.0,   4.0,   5.0  ],
        [1/3,   1/4,   1.0,   2.0  ],
        [1/4,   1/5,   1/2,   1.0  ],
    ])
    res = ahp_weights(M, crits=["S", "R", "F", "P"])
    expected = {"S": 0.30, "R": 0.49, "F": 0.13, "P": 0.08}
    for k, v in expected.items():
        assert abs(res.weights[k] - v) < 0.03, \
            f"{k}: получено {res.weights[k]:.3f}, ожидалось {v} (±0.03)"
    assert res.CR < 0.10, f"CR в эталонном примере = {res.CR:.3f}"


def test_pairwise_from_values_benefit():
    """Для benefit-критерия: a_ij = K_i / K_j, в пределах [1/9, 9]."""
    vals = np.array([10.0, 5.0, 2.0])
    M = _pairwise_from_values(vals, direction="+")
    # a_01 = 10/5 = 2
    assert abs(M[0, 1] - 2.0) < 1e-9
    # a_02 = 10/2 = 5
    assert abs(M[0, 2] - 5.0) < 1e-9
    # a_21 = 2/5 = 0.4
    assert abs(M[2, 1] - 0.4) < 1e-9
    # Диагональ — 1
    assert (np.diag(M) == 1.0).all()


def test_pairwise_from_values_cost():
    """Для cost-критерия: a_ij = K_j / K_i (меньше — лучше)."""
    vals = np.array([10.0, 5.0, 2.0])
    M = _pairwise_from_values(vals, direction="-")
    # a_01 = 5/10 = 0.5 (потому что K_0=10 хуже, чем K_1=5)
    assert abs(M[0, 1] - 0.5) < 1e-9
    # a_20 = 10/2 = 5 (потому что K_2=2 лучше, чем K_0=10)
    assert abs(M[2, 0] - 5.0) < 1e-9


def test_pairwise_cap_to_saaty_scale():
    """Большие отношения должны клиповаться в [1/9, 9]."""
    vals = np.array([100.0, 0.5, 50.0])
    M = _pairwise_from_values(vals, direction="+")
    assert M.max() <= 9.0 + 1e-9
    assert M.min() >= 1.0 / 9.0 - 1e-9


def test_equal_weights():
    crits = ["A", "B", "C", "D"]
    w = equal_weights(crits)
    assert abs(w.sum() - 1.0) < 1e-12
    assert all(abs(v - 0.25) < 1e-12 for v in w)


if __name__ == "__main__":
    tests = [
        test_main_ahp_matrix_consistent,
        test_main_ahp_weights_sum_to_one,
        test_main_ahp_priority_order,
        test_perfect_consistency_from_weights,
        test_saaty_book_example,
        test_pairwise_from_values_benefit,
        test_pairwise_from_values_cost,
        test_pairwise_cap_to_saaty_scale,
        test_equal_weights,
    ]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  OK  {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  FAIL {t.__name__}: {e}")
            failed += 1
    print(f"\n{passed}/{len(tests)} passed, {failed} failed")
    sys.exit(0 if failed == 0 else 1)
