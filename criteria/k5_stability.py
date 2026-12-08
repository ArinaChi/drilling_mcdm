"""K5 — устойчивость ствола скважины, балл 1–5. Максимизируется.

Использует упрощённую модель Мора-Кулона: индекс безопасности по
сравнению эффективного горизонтального напряжения с прочностью породы.

    σ_v   = 0.024 · D      МПа
    σ_h   = 0.80 · σ_v     МПа
    P_p   = g_p · D / 1000 МПа
    σ'_h  = σ_h − P_p      МПа
    K_p   = tan²(45° + φ/2)
    S     = σ'_h / (UCS + K_p · σ'_h)   — индекс устойчивости ∈ (0, 1)

Бонус за тип раствора (OBM стабилизирует ствол лучше WBM): +0.10/+0.05.

Балл 1..5 = квинтили по итоговому индексу среди всех альтернатив.
"""
from __future__ import annotations
import math
import numpy as np
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.data.well_profile import WellProfile


def stability_index(profile: WellProfile, mud_type: str) -> float:
    D = profile.depth_mid_m
    sigma_v = C.VERTICAL_STRESS_GRADIENT_MPA_PER_M * D
    sigma_h = C.HORIZONTAL_STRESS_RATIO * sigma_v
    P_p = C.PORE_PRESSURE_GRADIENT_MPA_PER_KM * D / 1000.0
    sigma_h_eff = sigma_h - P_p
    K_p = math.tan(math.radians(45.0 + C.FRICTION_ANGLE_DEG / 2.0)) ** 2
    S = sigma_h_eff / (C.UCS_AVG_MPA + K_p * sigma_h_eff)
    bonus = C.MUD_STABILITY_BONUS.get(mud_type, 0.0)
    if mud_type == "OBM_LCM":
        bonus = 0.15  # доп. бонус кольматации
    return min(1.0, S + bonus)


def _index_to_score(s: float) -> int:
    """Перевести индекс стабильности (0..1) в балл 1..5."""
    if s >= 0.70: return 5
    if s >= 0.55: return 4
    if s >= 0.40: return 3
    if s >= 0.25: return 2
    return 1


def compute(alts: pd.DataFrame, profile: WellProfile) -> pd.Series:
    """K5 — балл 1..5 по пороговой шкале индекса стабильности."""
    vals = [
        _index_to_score(stability_index(profile, row.MudType))
        for code, row in alts.iterrows()
    ]
    return pd.Series(vals, index=alts.index, name="K5")
