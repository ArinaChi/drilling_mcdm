"""K3 — стойкость долота (накопленная проходка до полного износа), м. Максимизируется.

Используется упрощённая интегральная форма IADC tooth wear из [BY74] §4:

    t_bit_h = TAU_H · (1 - WOB/WOB_max) / (RPM/60)^H2

то есть: чем больше WOB и RPM, тем быстрее износ; время до полного износа
прямо умножается на ROP, чтобы получить проходку.

    H_bit = t_bit_h · ROP

Это даёт правдоподобную монотонность: «жёсткие» режимы (180 кН, 150 об/мин)
дают меньшую стойкость, мягкие — большую.
"""
from __future__ import annotations
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.data.well_profile import WellProfile


def _tau_h(bit_type: str) -> float:
    return C.TAU_H_PDC if bit_type == "PDC" else C.TAU_H_TRICONE


def _h2(bit_type: str) -> float:
    return C.WEAR_H2_PDC if bit_type == "PDC" else C.WEAR_H2_TRICONE


def bit_life_hours(wob_kN: float, rpm: float, bit_type: str) -> float:
    """Часов работы долота до критического износа."""
    tau = _tau_h(bit_type)
    h2 = _h2(bit_type)
    load_factor = max(0.05, 1.0 - wob_kN / C.WOB_MAX_KN)
    rpm_factor = (rpm / 60.0) ** h2
    return tau * load_factor / rpm_factor


def compute(alts: pd.DataFrame, profile: WellProfile, k1: pd.Series) -> pd.Series:
    """K3 = bit_life * ROP. Возвращает проходку на долото в метрах."""
    vals = []
    for code, row in alts.iterrows():
        t = bit_life_hours(row.WOB_kN, row.RPM_rpm, row.BitType)
        vals.append(t * k1.loc[code])
    return pd.Series(vals, index=alts.index, name="K3")
