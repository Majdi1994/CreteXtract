"""Lossless-enough serialization helpers for scientific extraction outputs."""

from __future__ import annotations

from pathlib import Path
from typing import Union

import pandas as pd


# pandas permits at most 15 significant decimal digits for ``to_json``.
# The former default of 10 rounded diffusion coefficients such as 3.77e-12
# to zero, even though the companion CSV retained the correct value.
SCIENTIFIC_JSON_DOUBLE_PRECISION = 15


def write_records_json(
    dataframe: pd.DataFrame,
    path: Union[str, Path],
    *,
    indent: int = 2,
) -> None:
    """Write record-oriented JSON without erasing small scientific values."""
    dataframe.to_json(
        path,
        orient="records",
        indent=indent,
        double_precision=SCIENTIFIC_JSON_DOUBLE_PRECISION,
    )
