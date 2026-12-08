"""K8 — энергоёмкость процесса бурения, кВт·ч/м. Минимизируется.

Формула Teale [TE65]:

    MSE = WOB / A_b  +  (120 π · N · T) / (A_b · ROP)            [Н/м² = Па]

где
    A_b   — площадь сечения долота, м²
    N     — частота вращения, об/мин
    T     — крутящий момент, Н·м
    ROP   — м/ч (Teale исходно — фт/ч)

Крутящий момент в CSV не измерен, поэтому используется упрощённая модель
эффективного трения долота: T = μ · WOB · d_b / 3 (Bourgoyne ADE §5).

Перевод MSE [Па] в удельную энергию [кВт·ч/м]:
    E_m = MSE * A_b * 1 [м] / 3.6e6
    (механическая работа MSE×A_b на 1 м проходки, далее Дж → кВт·ч)
"""
from __future__ import annotations
import math
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.data.well_profile import WellProfile
from drilling_mcdm.criteria.k1_rop import compute as k1_compute


def _mu(bit_type: str) -> float:
    return C.MU_PDC if bit_type == "PDC" else C.MU_TRICONE


def mse_pascal(wob_kN: float, rpm: float, rop_mph: float, bit_type: str) -> float:
    """Mechanical Specific Energy в [Па].

    Возвращает MSE по формуле Teale. Все величины в SI.
    """
    if rop_mph <= 0:
        return float("inf")
    A_b = C.BIT_AREA_M2
    wob_N = wob_kN * 1000.0                       # кН → Н
    mu = _mu(bit_type)
    torque_Nm = mu * wob_N * C.BIT_DIAMETER_M / 3.0   # Н·м
    rop_mps = rop_mph / 3600.0                        # м/ч → м/с
    rotation_term = (2.0 * math.pi * rpm / 60.0) * torque_Nm / (A_b * rop_mps)
    return wob_N / A_b + rotation_term


def energy_per_meter_kwhpm(mse_pa: float) -> float:
    """MSE в кВт·ч/м: работа MSE×A_b×1м в джоулях, переведённая в кВт·ч."""
    work_J_per_m = mse_pa * C.BIT_AREA_M2  # Н на м² × м² = Дж/м
    return work_J_per_m / 3.6e6


def compute(alts: pd.DataFrame, profile: WellProfile, k1: pd.Series | None = None) -> pd.Series:
    """Расчёт K8 для всех альтернатив. Зависит от K1 (ROP)."""
    if k1 is None:
        k1 = k1_compute(alts, profile)
    vals = []
    for code, row in alts.iterrows():
        mse = mse_pascal(row.WOB_kN, row.RPM_rpm, k1.loc[code], row.BitType)
        vals.append(energy_per_meter_kwhpm(mse))
    return pd.Series(vals, index=alts.index, name="K8")
