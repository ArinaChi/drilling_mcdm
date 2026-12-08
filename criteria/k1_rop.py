"""K1 — механическая скорость бурения (ROP), м/ч. Максимизируется.

Используется упрощённая 4-факторная форма Bourgoyne–Young [BY74]:

    ROP = a1 * f_depth * f_wob * f_rpm * f_vsh

где
    f_depth = exp(a2 * (10000 - D))              — глубинная компакция
    f_wob   = (W_norm / W_norm_t)^a5             — функция нагрузки
    f_rpm   = (N / 60)^a6                        — функция частоты вращения
    f_vsh   = exp(-VSH_FADE_COEF * vsh_mean)     — снижение в глинистых

При новом долоте износ h = 0, поэтому фактор f_wear не учитывается на старте
интервала; стойкость считается отдельно в k3_bit_life.

Параметр W_norm = WOB / d_b (кН/мм) — удельная нагрузка на долото.
"""
from __future__ import annotations
import math
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.data.well_profile import WellProfile


def _by_a5(bit_type: str) -> float:
    return C.BY_A5_PDC if bit_type == "PDC" else C.BY_A5_TRICONE


def _raw_rop(wob_kN: float, rpm: float, bit_type: str, profile: WellProfile) -> float:
    """Сырое значение модели B-Y до калибровки. Безразмерно."""
    d_b_mm = C.BIT_DIAMETER_M * 1000.0
    w_norm = wob_kN / d_b_mm  # удельная нагрузка на долото, кН/мм
    a5 = _by_a5(bit_type)
    f_depth = math.exp(C.BY_A2 * (10000.0 - profile.depth_mid_m))
    f_wob   = (w_norm / C.BY_WDB_T) ** a5
    f_rpm   = (rpm / 60.0) ** C.BY_A6
    f_vsh   = math.exp(-C.VSH_FADE_COEF * profile.vsh_mean)
    return C.BY_A1 * f_depth * f_wob * f_rpm * f_vsh


def calibration_factor(profile: WellProfile) -> float:
    """Множитель, при котором модель B-Y совпадает с фактической медианой ROP
    при фактической медиане режима (WOB и RPM из CSV).

    Это превращает B-Y из абсолютной модели в относительную: коэффициенты
    управляют формой отклика на WOB/RPM/VSH, а абсолютная скорость берётся
    из фактического медианного значения по интервалу. Защитный аргумент:
    «модель калибрована к реальным данным Volve».
    """
    # Калибруем по фактической медиане в режиме PDC (стандартное долото Volve)
    raw_at_median = _raw_rop(
        profile.wob_p50_kN, profile.rpm_p50, "PDC", profile
    )
    if raw_at_median <= 0:
        return 1.0
    return profile.rop_p50_mph / raw_at_median


def rop_single(
    wob_kN: float,
    rpm: float,
    bit_type: str,
    profile: WellProfile,
    cal: float | None = None,
) -> float:
    """ROP для одной альтернативы, м/ч. cal — калибровочный множитель."""
    if cal is None:
        cal = calibration_factor(profile)
    return cal * _raw_rop(wob_kN, rpm, bit_type, profile)


def compute(alts: pd.DataFrame, profile: WellProfile) -> pd.Series:
    """Расчёт K1 для всех альтернатив. Возвращает Series индексом совпадающим с alts."""
    cal = calibration_factor(profile)
    vals = [
        rop_single(row.WOB_kN, row.RPM_rpm, row.BitType, profile, cal=cal)
        for row in alts.itertuples()
    ]
    return pd.Series(vals, index=alts.index, name="K1")
