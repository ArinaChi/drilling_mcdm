"""Тесты модулей анализа iter 4: rank_compare и sensitivity."""
from __future__ import annotations
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import numpy as np
import pandas as pd

from drilling_mcdm.analysis.rank_compare import compare, kendall_w, top_k_agreement
from drilling_mcdm.analysis.sensitivity import (
    tornado_weights, monte_carlo, _renormalize_with_perturb,
    fuzzy_topsis_rank_fn,
)


# ============== rank_compare ==============
def _mk_rk(ranks: list[int], codes: list[str] | None = None) -> pd.DataFrame:
    if codes is None:
        codes = [f"A{i+1:02d}" for i in range(len(ranks))]
    return pd.DataFrame({"Rank": ranks}, index=codes)


def test_spearman_identity():
    """Спирмен ρ для идентичных ранжирований = 1.0."""
    rk = _mk_rk([1, 2, 3, 4, 5])
    rankings = {"A": rk, "B": rk.copy()}
    res = compare(rankings)
    assert abs(res.spearman.loc["A", "B"] - 1.0) < 1e-9


def test_spearman_reversed():
    """Спирмен ρ для противоположных ранжирований = -1.0."""
    rankings = {
        "A": _mk_rk([1, 2, 3, 4, 5]),
        "B": _mk_rk([5, 4, 3, 2, 1]),
    }
    res = compare(rankings)
    assert abs(res.spearman.loc["A", "B"] - (-1.0)) < 1e-9


def test_kendall_w_perfect_agreement():
    """Когда все методы дают одинаковый ранг — W = 1."""
    rk = _mk_rk([1, 2, 3, 4, 5])
    rankings = {f"M{i}": rk.copy() for i in range(4)}
    res = compare(rankings)
    assert abs(res.kendall_w - 1.0) < 1e-9


def test_kendall_w_in_unit_range():
    """W должна быть в [0, 1] для случайных рангов."""
    rng = np.random.default_rng(0)
    codes = [f"A{i:02d}" for i in range(10)]
    rankings = {}
    for k in range(5):
        perm = list(rng.permutation(10) + 1)
        rankings[f"M{k}"] = pd.DataFrame({"Rank": perm}, index=codes)
    res = compare(rankings)
    assert 0.0 <= res.kendall_w <= 1.0 + 1e-9


def test_top_k_agreement_self():
    """Совпадение методa с самим собой в top-K = 1."""
    rk = _mk_rk([1, 2, 3, 4, 5])
    out = top_k_agreement({"A": rk, "B": rk.copy()}, k=3)
    assert abs(out.loc["A", "B"] - 1.0) < 1e-9


def test_top_k_agreement_disjoint():
    """Совпадение в top-K для несвязанных топов = 0."""
    rk1 = _mk_rk([1, 2, 3, 4, 5], codes=["A", "B", "C", "D", "E"])
    rk2 = _mk_rk([5, 4, 3, 2, 1], codes=["A", "B", "C", "D", "E"])
    # top-2 первого = {A, B}, top-2 второго = {E, D} — пересечение пусто
    out = top_k_agreement({"R1": rk1, "R2": rk2}, k=2)
    assert abs(out.loc["R1", "R2"] - 0.0) < 1e-9


# ============== sensitivity ==============
def test_renormalize_preserves_sum():
    """После пертурбации одного веса сумма должна оставаться 1."""
    w = pd.Series([0.4, 0.3, 0.2, 0.1], index=["A", "B", "C", "D"])
    w_new = _renormalize_with_perturb(w, "A", 1.2)
    assert abs(w_new.sum() - 1.0) < 1e-9


def test_renormalize_increases_target_weight():
    """Если factor > 1 — целевой вес увеличивается."""
    w = pd.Series([0.4, 0.3, 0.2, 0.1], index=["A", "B", "C", "D"])
    w_new = _renormalize_with_perturb(w, "A", 1.2)
    assert w_new["A"] > w["A"]
    # остальные пропорционально уменьшаются
    for k in ["B", "C", "D"]:
        assert w_new[k] < w[k]


def test_monte_carlo_reproducible_with_seed():
    """Одинаковый seed → одинаковые результаты."""
    K = pd.DataFrame({
        "K1": [10.0, 20.0, 30.0, 40.0, 50.0],
        "K2": [5.0,  4.0,  3.0,  2.0,  1.0],
    }, index=[f"A{i}" for i in range(5)])
    w = pd.Series([0.5, 0.5], index=["K1", "K2"])
    # Заплатка под Fuzzy TOPSIS rank_fn: нужно поддержать directions
    from drilling_mcdm.mcdm.fuzzy_topsis import rank as ft_rank
    rank_fn = lambda k, weights: ft_rank(
        k, weights=weights,
        directions={"K1": "+", "K2": "-"},
        kinds={"K1": "quantitative", "K2": "quantitative"},
    )
    a = monte_carlo(K, w, rank_fn, n_iter=50, sigma=0.05, seed=123)
    b = monte_carlo(K, w, rank_fn, n_iter=50, sigma=0.05, seed=123)
    assert (a["rank_mean"].values == b["rank_mean"].values).all()


def test_monte_carlo_top1_prob_in_unit_range():
    """p_top1 ∈ [0, 1]."""
    K = pd.DataFrame({
        "K1": [10.0, 20.0, 30.0],
        "K2": [3.0, 2.0, 1.0],
    }, index=["A", "B", "C"])
    w = pd.Series([0.5, 0.5], index=["K1", "K2"])
    from drilling_mcdm.mcdm.fuzzy_topsis import rank as ft_rank
    rank_fn = lambda k, weights: ft_rank(
        k, weights=weights,
        directions={"K1": "+", "K2": "-"},
        kinds={"K1": "quantitative", "K2": "quantitative"},
    )
    mc = monte_carlo(K, w, rank_fn, n_iter=100, sigma=0.1, seed=0)
    assert (mc["p_top1"] >= 0.0).all() and (mc["p_top1"] <= 1.0).all()


if __name__ == "__main__":
    tests = [
        test_spearman_identity,
        test_spearman_reversed,
        test_kendall_w_perfect_agreement,
        test_kendall_w_in_unit_range,
        test_top_k_agreement_self,
        test_top_k_agreement_disjoint,
        test_renormalize_preserves_sum,
        test_renormalize_increases_target_weight,
        test_monte_carlo_reproducible_with_seed,
        test_monte_carlo_top1_prob_in_unit_range,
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
