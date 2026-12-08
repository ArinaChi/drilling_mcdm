"""Агрегирование свойств целевого интервала пласта.

Профиль пласта используется в моделях критериев (K1, K5, K6) как «средние
характеристики целевого пласта», для которого выбирается режим бурения.
"""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd

from drilling_mcdm import config as C


@dataclass(frozen=True)
class WellProfile:
    """Усреднённые свойства целевого интервала."""
    depth_mid_m: float       # средняя глубина интервала
    section_length_m: float  # мощность
    vsh_mean: float
    phif_mean: float
    sw_mean: float
    klogh_mean_mD: float
    # Медианы фактического режима (для калибровки и sanity)
    wob_p50_kN: float
    rpm_p50: float
    rop_p50_mph: float


def aggregate(
    df: pd.DataFrame,
    depth_from: float = C.TARGET_DEPTH_FROM_M,
    depth_to: float = C.TARGET_DEPTH_TO_M,
) -> WellProfile:
    """Усреднить параметры по выбранному интервалу глубины."""
    sub = df[(df["Depth"] >= depth_from) & (df["Depth"] <= depth_to)]
    if sub.empty:
        raise ValueError(
            f"В выбранном интервале {depth_from}-{depth_to} м нет данных. "
            f"Доступная глубина: {df['Depth'].min()}–{df['Depth'].max()}"
        )

    return WellProfile(
        depth_mid_m=float((depth_from + depth_to) / 2),
        section_length_m=float(depth_to - depth_from),
        vsh_mean=float(sub["VSH"].mean()),
        phif_mean=float(sub["PHIF"].mean()),
        sw_mean=float(sub["SW"].mean()),
        klogh_mean_mD=float(sub["KLOGH"].mean()),
        wob_p50_kN=float(sub["WOB_kN"].median()),
        rpm_p50=float(sub["RPM_rpm"].median()),
        rop_p50_mph=float(sub["ROP_mph"].median()),
    )
