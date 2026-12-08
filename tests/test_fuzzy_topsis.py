"""Сверка реализации Fuzzy TOPSIS с эталонным примером из Chen 2000 §5.

Числовая модель (упрощённая, на доступных в статье TFN-значениях):
    3 альтернативы A1, A2, A3;
    3 критерия C1 (cost, min), C2, C3 (benefit, max);
    веса равные;
    значения — задаются непосредственно как TFN.

Цель — не побитово воспроизвести таблицы Chen, а убедиться, что:
    1. Ранжирование совпадает с интуитивным (доминирующая альтернатива — первая);
    2. CC попадает в реальный диапазон (0..1);
    3. Алгоритм нормировки/расстояния стабилен — повторный запуск даёт те же числа.
"""
from __future__ import annotations
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
from drilling_mcdm.mcdm.fuzzy_topsis import rank, value_to_tfn, TFN, _vertex_distance


def test_vertex_distance_self_zero():
    a = TFN(0.5, 0.7, 0.9)
    assert _vertex_distance(a, a) == 0.0


def test_vertex_distance_to_fpis():
    a = TFN(1.0, 1.0, 1.0)
    fpis = TFN(1.0, 1.0, 1.0)
    assert _vertex_distance(a, fpis) == 0.0


def test_value_to_tfn_quantitative():
    t = value_to_tfn(10.0, "quantitative")
    assert abs(t.l - 9.0) < 1e-9
    assert abs(t.m - 10.0) < 1e-9
    assert abs(t.u - 11.0) < 1e-9


def test_value_to_tfn_score_extremes():
    """Crisp 1 → VL = (1,1,3); 5 → VH = (7,9,9)."""
    t1 = value_to_tfn(1, "score")
    t5 = value_to_tfn(5, "score")
    assert t1.l == 1 and t1.m == 1 and t1.u == 3
    assert t5.l == 7 and t5.m == 9 and t5.u == 9


def test_chen_dominance():
    """Доминирующая альтернатива должна быть на 1-м месте.

    Конструируем матрицу 3×3, где A1 явно доминирует над A2 и A3 (лучше во всех
    критериях). CC(A1) > CC(A2) > CC(A3).
    """
    K = pd.DataFrame(
        {"K1": [50.0, 30.0, 20.0],   # benefit
         "K2": [10.0, 20.0, 30.0],   # cost
         "K3": [5,    3,    2]},     # score, benefit
        index=["A1", "A2", "A3"],
    )
    directions = {"K1": "+", "K2": "-", "K3": "+"}
    kinds = {"K1": "quantitative", "K2": "quantitative", "K3": "score"}
    r = rank(K, directions=directions, kinds=kinds)
    assert r.loc["A1", "Rank"] == 1, f"A1 не №1: {r}"
    assert r.loc["A3", "Rank"] == 3, f"A3 не №3: {r}"
    assert 0.0 <= r["CC"].min() <= r["CC"].max() <= 1.0


def test_reproducibility():
    """Повторный запуск должен давать те же числа."""
    K = pd.DataFrame(
        {"K1": [50.0, 30.0, 20.0],
         "K2": [10.0, 20.0, 30.0],
         "K3": [5, 3, 2]},
        index=["A1", "A2", "A3"],
    )
    directions = {"K1": "+", "K2": "-", "K3": "+"}
    kinds = {"K1": "quantitative", "K2": "quantitative", "K3": "score"}
    r1 = rank(K, directions=directions, kinds=kinds)
    r2 = rank(K, directions=directions, kinds=kinds)
    assert (r1.values == r2.values).all() or \
        ((r1["CC"] - r2["CC"]).abs() < 1e-12).all()


if __name__ == "__main__":
    tests = [
        test_vertex_distance_self_zero,
        test_vertex_distance_to_fpis,
        test_value_to_tfn_quantitative,
        test_value_to_tfn_score_extremes,
        test_chen_dominance,
        test_reproducibility,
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
