"""Генератор 15 альтернативных режимов бурения.

Факторный план 3×3×2×2 (WOB × RPM × Bit × Mud) = 36 точек сокращён
до 15 за счёт исключения нерациональных комбинаций (низкий WOB +
высокий RPM на шарошечном долоте и т.п.).
"""
from __future__ import annotations
import pandas as pd

from drilling_mcdm import config as C


def build() -> pd.DataFrame:
    """Вернуть DataFrame альтернатив с индексом A01..A15."""
    alternatives = [
        # (code, WOB_kN, RPM, BitType, MudType)
        ("A01",  60, 90,  "PDC",     "WBM"),
        ("A02",  60, 120, "PDC",     "WBM"),
        ("A03",  60, 150, "PDC",     "OBM"),
        ("A04", 120, 90,  "PDC",     "WBM"),
        ("A05", 120, 120, "PDC",     "WBM"),
        ("A06", 120, 120, "PDC",     "OBM"),
        ("A07", 120, 150, "PDC",     "OBM"),
        ("A08", 180, 90,  "PDC",     "WBM"),
        ("A09", 180, 120, "PDC",     "OBM"),
        ("A10", 180, 150, "PDC",     "OBM"),
        ("A11",  60, 120, "Tricone", "WBM"),
        ("A12", 120, 90,  "Tricone", "WBM"),
        ("A13", 120, 120, "Tricone", "OBM"),
        ("A14", 180, 120, "Tricone", "WBM"),
        ("A15", 120, 120, "PDC",     "OBM_LCM"),  # вариант с кольматантами
    ]
    df = pd.DataFrame(
        alternatives,
        columns=["Code", "WOB_kN", "RPM_rpm", "BitType", "MudType"],
    ).set_index("Code")
    return df
