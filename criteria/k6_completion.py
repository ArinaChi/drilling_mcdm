"""K6 — качество вскрытия пласта, балл 1–5. Максимизируется.

Скин-фактор от инвазии бурового раствора (Hawkins [HAW56]):

    s = (k / k_d − 1) · ln(r_d / r_w)

где k — фактическая проницаемость, k_d — проницаемость зоны проникновения,
r_d — радиус инвазии, r_w — полудиаметр ствола.

Для WBM   k_d/k = 0.70  → больший скин (хуже)
Для OBM   k_d/k = 0.90  → меньший скин (лучше)
Для OBM_LCM добавки кольматантов снижают инвазию: k_d/k = 0.95

Балл = 5 (наилучшее качество), если |s| < 1; 4 если < 2; … 1 если ≥ 5.
"""
from __future__ import annotations
import math
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.data.well_profile import WellProfile


def _kd_ratio(mud_type: str) -> float:
    if mud_type == "OBM":
        return C.KD_OVER_K_OBM
    if mud_type == "OBM_LCM":
        return 0.95
    return C.KD_OVER_K_WBM


def skin_factor(profile: WellProfile, mud_type: str) -> float:
    kd_over_k = _kd_ratio(mud_type)
    # s = (1/kd_over_k - 1) * ln(r_d / r_w)
    return (1.0 / kd_over_k - 1.0) * math.log(C.R_INVASION_M / C.R_WELLBORE_M)


def skin_to_score(s: float) -> int:
    abs_s = abs(s)
    if abs_s < 0.05:
        return 5
    if abs_s < 0.15:
        return 4
    if abs_s < 0.30:
        return 3
    if abs_s < 0.50:
        return 2
    return 1


def compute(alts: pd.DataFrame, profile: WellProfile) -> pd.Series:
    vals = [skin_to_score(skin_factor(profile, row.MudType))
            for _, row in alts.iterrows()]
    return pd.Series(vals, index=alts.index, name="K6")
