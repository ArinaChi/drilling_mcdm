"""Sanity-проверки физических диапазонов критериев K1..K8.

Запуск через `python -m drilling_mcdm.tests.test_sanity_k`.
Все проверки — обычные assert; либо `python -m pytest drilling_mcdm/tests/`.
"""
from __future__ import annotations
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd

from drilling_mcdm.data.load import load_clean_csv
from drilling_mcdm.data.well_profile import aggregate
from drilling_mcdm.alternatives.generator import build as build_alts
from drilling_mcdm.criteria import (
    k1_rop, k2_cost, k3_bit_life, k4_risk, k5_stability,
    k6_completion, k7_ecology, k8_energy,
)
from drilling_mcdm.criteria.k8_energy import mse_pascal


def _setup():
    df = load_clean_csv()
    prof = aggregate(df)
    alts = build_alts()
    k1 = k1_rop.compute(alts, prof)
    k3 = k3_bit_life.compute(alts, prof, k1)
    k2 = k2_cost.compute(alts, prof, k1, k3)
    k4 = k4_risk.compute(alts, prof, k1)
    k5 = k5_stability.compute(alts, prof)
    k6 = k6_completion.compute(alts, prof)
    k7 = k7_ecology.compute(alts)
    k8 = k8_energy.compute(alts, prof, k1)
    return alts, prof, dict(k1=k1, k2=k2, k3=k3, k4=k4, k5=k5, k6=k6, k7=k7, k8=k8)


def test_csv_median_rop():
    df = load_clean_csv()
    median = df["ROP_mph"].median()
    assert 20.0 <= median <= 40.0, f"ROP медиана {median:.1f} м/ч вне 20-40"


def test_k1_range():
    _, _, K = _setup()
    assert K["k1"].between(5, 50).all(), f"K1 ВНЕ 5-50 м/ч: {K['k1'].tolist()}"


def test_k2_range():
    _, _, K = _setup()
    assert K["k2"].between(5_000, 200_000).all(), \
        f"K2 ВНЕ 5k-200k ₽/м: {K['k2'].min()} .. {K['k2'].max()}"


def test_k3_range_pdc():
    alts, _, K = _setup()
    pdc_mask = alts["BitType"] == "PDC"
    pdc_k3 = K["k3"][pdc_mask]
    assert pdc_k3.between(500, 3000).all(), \
        f"K3 PDC ВНЕ 500-3000 м: {pdc_k3.min()} .. {pdc_k3.max()}"


def test_k4_k5_k6_k7_scores_1_to_5():
    _, _, K = _setup()
    for k in ("k4", "k5", "k6", "k7"):
        assert K[k].between(1, 5).all(), f"{k} вне 1-5"


def test_k8_mse_at_pdc_typical():
    """MSE на типовой PDC точке должно быть в диапазоне 100-700 МПа."""
    _, prof, K = _setup()
    rop_a05 = K["k1"].loc["A05"]
    mse_mpa = mse_pascal(120.0, 120.0, rop_a05, "PDC") / 1e6
    assert 80.0 <= mse_mpa <= 800.0, f"MSE {mse_mpa:.0f} МПа вне 80-800 МПа"


def test_calibration_factor_positive():
    _, prof, _ = _setup()
    cal = k1_rop.calibration_factor(prof)
    assert cal > 0, "Калибровочный множитель должен быть положителен"


def test_ranking_uniqueness():
    """Каждый ранг в [1..15] встречается ровно один раз."""
    from drilling_mcdm.mcdm.fuzzy_topsis import rank
    _, _, K = _setup()
    Kdf = pd.DataFrame(K).rename(columns={f"k{i}": f"K{i}" for i in range(1, 9)})
    r = rank(Kdf)
    assert sorted(r["Rank"].tolist()) == list(range(1, 16)), \
        f"Ранги не уникальны: {sorted(r['Rank'].tolist())}"


if __name__ == "__main__":
    tests = [
        test_csv_median_rop,
        test_k1_range,
        test_k2_range,
        test_k3_range_pdc,
        test_k4_k5_k6_k7_scores_1_to_5,
        test_k8_mse_at_pdc_typical,
        test_calibration_factor_positive,
        test_ranking_uniqueness,
    ]
    passed = 0
    failed = 0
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
