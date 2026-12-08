"""Загрузка и очистка CSV-датасета Volve.

Допущения по единицам зафиксированы и подтверждены sanity-проверкой на медианах
(см. R1 в плане). При необходимости пересмотра — править только тут.

Исходный CSV (151 строка):
    Depth, WOB, SURF_RPM, ROP_AVG, PHIF, VSH, SW, KLOGH

После очистки добавляются столбцы в SI/практических единицах:
    WOB_kN, RPM_rpm, ROP_mph
а также Section (категория интервала по глубине).
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path

from drilling_mcdm import config as C


def load_clean_csv(path: Path | str | None = None) -> pd.DataFrame:
    """Прочитать CSV, преобразовать единицы, очистить выбросы.

    Допущения по единицам:
      - WOB  в lbf       → WOB_kN  (× 0.004448)
      - SURF_RPM в об/с  → RPM_rpm (× 60)
      - ROP_AVG в м/с    → ROP_mph (× 3600)
    Все допущения подтверждены тем, что медианы после конверсии физичны:
    WOB ≈ 197 кН, RPM ≈ 120 rpm, ROP ≈ 29 м/ч (типично для PDC 12¼" на 3300-4100 м).

    Очистка:
      - SW клипуется в [0, 1] (петрофиз. интерполяция иногда даёт > 1);
      - KLOGH винзоризуется в [0.001, p95];
      - добавляется Section по интервалам глубины.
    """
    path = Path(path) if path else C.CSV_PATH
    df = pd.read_csv(path)

    # Конверсии
    df["WOB_kN"]  = df["WOB"]      * C.LBF_TO_KN
    df["RPM_rpm"] = df["SURF_RPM"] * C.REVPS_TO_RPM
    df["ROP_mph"] = df["ROP_AVG"]  * C.MPS_TO_MPH

    # Очистка
    df["SW"] = df["SW"].clip(0.0, 1.0)
    klogh_p95 = np.percentile(df["KLOGH"], 95)
    df["KLOGH"] = df["KLOGH"].clip(lower=0.001, upper=klogh_p95)

    # Категория интервала по глубине (для well_profile)
    df["Section"] = pd.cut(
        df["Depth"],
        bins=[0, 3500, 3800, 5000],
        labels=["Upper", "Target", "Lower"],
    )

    return df


def summarize(df: pd.DataFrame) -> dict:
    """Сводные статистики для отчёта pipeline."""
    return {
        "n_rows": len(df),
        "depth_min": float(df["Depth"].min()),
        "depth_max": float(df["Depth"].max()),
        "wob_kN_median": float(df["WOB_kN"].median()),
        "rpm_median": float(df["RPM_rpm"].median()),
        "rop_mph_median": float(df["ROP_mph"].median()),
        "vsh_median": float(df["VSH"].median()),
        "phif_median": float(df["PHIF"].median()),
        "klogh_median_mD": float(df["KLOGH"].median()),
    }
