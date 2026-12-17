"""Proiecție locală simplă (lat/lon <-> metri) pentru un oraș.

Pentru o zonă de ~20 km (Timișoara) eroarea față de o proiecție oficială e
neglijabilă, iar nu depinde de pyproj/geopandas.
"""
from __future__ import annotations

import math

import numpy as np

EARTH_R = 6371008.8


class LocalProjection:
    def __init__(self, lat0: float, lon0: float):
        self.lat0, self.lon0 = lat0, lon0
        self._ky = math.radians(1.0) * EARTH_R
        self._kx = self._ky * math.cos(math.radians(lat0))

    def forward(self, lat, lon):
        """(lat, lon) -> (x, y) în metri. Acceptă numere sau array-uri."""
        return ((np.asarray(lon, dtype=float) - self.lon0) * self._kx,
                (np.asarray(lat, dtype=float) - self.lat0) * self._ky)

    def inverse(self, x, y):
        """(x, y) în metri -> (lat, lon)."""
        return (self.lat0 + np.asarray(y, dtype=float) / self._ky,
                self.lon0 + np.asarray(x, dtype=float) / self._kx)
