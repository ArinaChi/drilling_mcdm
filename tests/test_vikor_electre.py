"""Тесты VIKOR и ELECTRE I."""
from __future__ import annotations
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import numpy as np
import pandas as pd

from drilling_mcdm.mcdm.vikor import rank as vikor_rank
from drilling_mcdm.mcdm.electre import rank as electre_rank, compute_concordance_discordance


# =========================== VIKOR ============================
def test_vikor_dominance():
    """Доминирующая альтернатива должна получить минимальный Q и быть №1."""
    K = pd.DataFrame({
        "K1": [50.0, 30.0, 20.0],   # benefit
        "K2": [10.0, 20.0, 30.0],   # cost
    }, index=["A1", "A2", "A3"])
    directions = {"K1": "+", "K2": "-"}
    w = pd.Series([0.5, 0.5], index=["K1", "K2"])
    res, meta = vikor_rank(K, weights=w, directions=directions)
    assert res.loc["A1", "Rank"] == 1, f"A1 не №1: {res}"
    assert res.loc["A1", "Q"] == 0.0, f"Q(A1) должно быть 0, получено {res.loc['A1','Q']}"
    assert res.loc["A3", "Rank"] == 3


def test_vikor_q_in_unit_range():
    """Q всех альтернатив должна быть в [0, 1]."""
    K = pd.DataFrame({
        "K1": [10, 20, 30, 40, 50],
        "K2": [100, 80, 60, 40, 20],
    }, index=["A", "B", "C", "D", "E"])
    directions = {"K1": "+", "K2": "-"}
    w = pd.Series([0.6, 0.4], index=["K1", "K2"])
    res, _ = vikor_rank(K, weights=w, directions=directions)
    assert (res["Q"] >= -1e-12).all() and (res["Q"] <= 1.0 + 1e-12).all(), \
        f"Q вне [0,1]: {res['Q']}"


def test_vikor_reproducibility():
    K = pd.DataFrame({
        "K1": [10, 20, 30],
        "K2": [3, 2, 1],
    }, index=["A1", "A2", "A3"])
    directions = {"K1": "+", "K2": "-"}
    w = pd.Series([0.7, 0.3], index=["K1", "K2"])
    r1, _ = vikor_rank(K, weights=w, directions=directions)
    r2, _ = vikor_rank(K, weights=w, directions=directions)
    assert (r1["Q"].values == r2["Q"].values).all()


def test_vikor_perfect_dominance_compromise_set():
    """Когда A1 доминирует — должно выполняться C1 (advantage) и C2 (stability)."""
    K = pd.DataFrame({
        "K1": [100.0, 50.0, 25.0],
        "K2": [5.0,   10.0, 20.0],
    }, index=["A1", "A2", "A3"])
    directions = {"K1": "+", "K2": "-"}
    w = pd.Series([0.5, 0.5], index=["K1", "K2"])
    _, meta = vikor_rank(K, weights=w, directions=directions)
    assert meta.acceptable_stability, "A1 должна быть лидером по S/R при доминировании"
    assert "A1" in meta.compromise_set


# =========================== ELECTRE I ============================
def test_electre_dominance():
    """Доминирующая альтернатива — максимальный NetScore, ранг 1."""
    K = pd.DataFrame({
        "K1": [50.0, 30.0, 20.0],
        "K2": [10.0, 20.0, 30.0],
    }, index=["A1", "A2", "A3"])
    directions = {"K1": "+", "K2": "-"}
    w = pd.Series([0.5, 0.5], index=["K1", "K2"])
    res, _ = electre_rank(K, weights=w, directions=directions)
    assert res.loc["A1", "Rank"] == 1
    assert res.loc["A3", "Rank"] == 3


def test_electre_concordance_complement():
    """Согласие: для доминирующей альтернативы c(A1, A2) = 1, c(A2, A1) = 0."""
    K = pd.DataFrame({
        "K1": [50.0, 30.0],
        "K2": [10.0, 20.0],
    }, index=["A1", "A2"])
    directions = {"K1": "+", "K2": "-"}
    w = pd.Series([0.5, 0.5], index=["K1", "K2"])
    Cm, Dm = compute_concordance_discordance(K, w, directions)
    assert abs(Cm.at["A1", "A2"] - 1.0) < 1e-9, \
        f"c(A1,A2) должно быть 1, получено {Cm.at['A1','A2']}"
    assert abs(Cm.at["A2", "A1"] - 0.0) < 1e-9


def test_electre_discordance_no_self():
    """d(a,a) пуст; для доминирующего нет несогласий: d(A1, A2) = 0."""
    K = pd.DataFrame({
        "K1": [50.0, 30.0],
        "K2": [10.0, 20.0],
    }, index=["A1", "A2"])
    directions = {"K1": "+", "K2": "-"}
    w = pd.Series([0.5, 0.5], index=["K1", "K2"])
    _, Dm = compute_concordance_discordance(K, w, directions)
    assert abs(Dm.at["A1", "A2"] - 0.0) < 1e-9, \
        f"d(A1,A2) должно быть 0, получено {Dm.at['A1','A2']}"


def test_electre_concordance_in_unit_range():
    """Все значения матрицы согласия в [0, 1]."""
    K = pd.DataFrame(
        np.random.RandomState(0).randn(5, 3) + 5.0,
        columns=["K1", "K2", "K3"],
        index=[f"A{i}" for i in range(5)],
    )
    directions = {"K1": "+", "K2": "-", "K3": "+"}
    w = pd.Series([0.3, 0.4, 0.3], index=["K1", "K2", "K3"])
    Cm, _ = compute_concordance_discordance(K, w, directions)
    # NaN на диагонали; остальные значения в [0, 1]
    vals = Cm.values
    off_diag = vals[~np.isnan(vals)]
    assert (off_diag >= -1e-9).all() and (off_diag <= 1.0 + 1e-9).all()


if __name__ == "__main__":
    tests = [
        test_vikor_dominance,
        test_vikor_q_in_unit_range,
        test_vikor_reproducibility,
        test_vikor_perfect_dominance_compromise_set,
        test_electre_dominance,
        test_electre_concordance_complement,
        test_electre_discordance_no_self,
        test_electre_concordance_in_unit_range,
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
