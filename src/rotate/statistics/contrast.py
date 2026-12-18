"""Exploratory H1. All fits use the B5 C1 design, including the same game coding."""

import numpy as np

from rotate.measurement.screens import THIRD
from rotate.screens import models as m
from rotate.screens.summary import Rows

NAMES = ["HELP_per_5ft", "RELOC_per_5ft"]
FEATURES = m.base_features(5, True) + m.measure_features(("HELP", "RELOC"), 5)
RIDGE = 0.001  # Frozen explanatory model penalty


def fit(rows: Rows) -> list[float]:
    co = m.point_coefficients(rows, THIRD, FEATURES, NAMES, RIDGE)
    h, r = (co[k] for k in NAMES)
    if not np.isfinite([h, r]).all():
        raise FloatingPointError("nonfinite")
    return [h, r, r - h]
