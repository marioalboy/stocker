"""Utilidades comuns às estratégias."""

from __future__ import annotations

from datetime import time

import numpy as np
import pandas as pd


def parse_time(value: str | time) -> time:
    if isinstance(value, time):
        return value
    hh, mm = str(value).split(":")
    return time(int(hh), int(mm))


def day_starts(index: pd.DatetimeIndex) -> np.ndarray:
    """True na primeira barra de cada dia."""
    days = index.normalize()
    first = np.ones(len(index), dtype=bool)
    first[1:] = days[1:] != days[:-1]
    return first


def minutes_of_day(index: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray(index.hour * 60 + index.minute)


def as_minutes(t: time) -> int:
    return t.hour * 60 + t.minute
