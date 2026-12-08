"""K7 — экологичность бурового раствора, балл 1–5. Максимизируется.

Балльная шкала по категории OSPAR Decision 2000/3 + CEFAS HOCNF.
Логика прямая: lookup по типу раствора.
"""
from __future__ import annotations
import pandas as pd

from drilling_mcdm import config as C


def compute(alts: pd.DataFrame) -> pd.Series:
    vals = [C.OSPAR_SCORE.get(row.MudType, 3) for _, row in alts.iterrows()]
    return pd.Series(vals, index=alts.index, name="K7")
