"""K4 — вероятность осложнений, балл 1–5. Минимизируется.

Композитный риск из трёх независимых индикаторов:

    R_wash  — размыв ствола: высокая ROP в мягких/пористых коллекторах
    R_stuck — прихват КНБК: растёт с WOB > 60 кН
    R_dp    — дифференциальный прихват: тип бурового раствора (WBM > OBM)

Итог:  risk = 0.4 R_wash + 0.4 R_stuck + 0.2 R_dp   ∈ [0, 1]
Балл = 1 + round(risk × 4)   ∈ {1..5}
"""
from __future__ import annotations
import pandas as pd

from drilling_mcdm.data.well_profile import WellProfile


def risk_score(
    wob_kN: float,
    rop_mph: float,
    mud_type: str,
    profile: WellProfile,
) -> int:
    # 1. Размыв ствола
    r_wash = 1.0 if (rop_mph > 25.0 and profile.phif_mean > 0.18) else 0.0

    # 2. Прихват КНБК (линейно растёт с превышением 60 кН до 200 кН)
    r_stuck = max(0.0, min(1.0, (wob_kN - 60.0) / (200.0 - 60.0)))

    # 3. Дифф. прихват
    if mud_type == "OBM_LCM":
        r_dp = 0.5   # масляный + кольматанты — повышенный риск липкой корки
    elif mud_type == "OBM":
        r_dp = 0.1
    else:  # WBM
        r_dp = 0.3

    risk = 0.4 * r_wash + 0.4 * r_stuck + 0.2 * r_dp
    return 1 + int(round(risk * 4.0))   # 1..5


def compute(alts: pd.DataFrame, profile: WellProfile, k1: pd.Series) -> pd.Series:
    vals = [
        risk_score(row.WOB_kN, k1.loc[code], row.MudType, profile)
        for code, row in alts.iterrows()
    ]
    return pd.Series(vals, index=alts.index, name="K4")
