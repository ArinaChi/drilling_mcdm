"""K2 — стоимость метра проходки, ₽/м. Минимизируется.

Классическая инженерная формула стоимости метра:

    CPM = (C_bit + C_rig · (t_bur + t_СПО)) / H_bit

где
    C_bit  — стоимость долота, ₽ (зависит от типа)
    C_rig  — часовая ставка БУ, ₽/ч (хардкод в config)
    t_bur  = H_bit / ROP  — время чистого бурения, ч
    t_СПО  = 8 + 2·D/1000 ч — корреляция round-trip [HAB23]
    H_bit  — проходка на долото, м (берётся из K3)
"""
from __future__ import annotations
import pandas as pd

from drilling_mcdm import config as C
from drilling_mcdm.data.well_profile import WellProfile


def _bit_cost(bit_type: str) -> float:
    return C.C_BIT_PDC_RUB if bit_type == "PDC" else C.C_BIT_TRICONE_RUB


def cost_per_meter(
    bit_type: str,
    rop_mph: float,
    h_bit_m: float,
    depth_m: float,
) -> float:
    """Стоимость одного метра проходки, ₽."""
    if h_bit_m <= 0 or rop_mph <= 0:
        return float("inf")
    c_bit = _bit_cost(bit_type)
    t_bur = h_bit_m / rop_mph
    t_trip = C.t_trip_hours(depth_m)
    return (c_bit + C.C_RIG_RUB_PER_HOUR * (t_bur + t_trip)) / h_bit_m


def compute(
    alts: pd.DataFrame,
    profile: WellProfile,
    k1: pd.Series,
    k3: pd.Series,
) -> pd.Series:
    """K2 для всех альтернатив."""
    vals = []
    for code, row in alts.iterrows():
        vals.append(
            cost_per_meter(
                row.BitType, k1.loc[code], k3.loc[code], profile.depth_mid_m
            )
        )
    return pd.Series(vals, index=alts.index, name="K2")
