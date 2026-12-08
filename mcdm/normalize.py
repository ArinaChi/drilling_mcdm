"""Базовые операции нормализации, не специфичные для конкретного метода ММПР."""
from __future__ import annotations
import numpy as np
import pandas as pd


def minmax(series: pd.Series, direction: str) -> pd.Series:
    """Min-max нормализация. direction = '+' для max, '-' для min."""
    lo, hi = series.min(), series.max()
    if hi == lo:
        return pd.Series(0.5, index=series.index)
    if direction == "+":
        return (series - lo) / (hi - lo)
    return (hi - series) / (hi - lo)
