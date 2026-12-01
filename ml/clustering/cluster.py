"""Geographic grouping of potential duplicate reports (DBSCAN, haversine)."""

from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml
from sklearn.cluster import DBSCAN

CONFIG_PATH = Path(__file__).with_name("config.yaml")
EARTH_RADIUS_METERS = 6_371_000.0
MAX_LATITUDE = 90.0
MAX_LONGITUDE = 180.0


@lru_cache(maxsize=1)
def _load_config() -> dict:
    return yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))


def cluster(
    coordinates: Sequence[tuple[float, float]],
    eps_meters: float | None = None,
    min_samples: int | None = None,
) -> list[int]:
    """Return one label per (latitude, longitude) pair; -1 means unclustered.

    Labels are regenerated on every call and are not stable identifiers.
    Omitted parameters are read from config.yaml.
    """
    if not coordinates:
        return []
    _validate_coordinates(coordinates)
    config = _load_config()
    radius = config["eps_meters"] if eps_meters is None else eps_meters
    samples = config["min_samples"] if min_samples is None else min_samples
    model = DBSCAN(
        eps=radius / EARTH_RADIUS_METERS,
        min_samples=samples,
        metric="haversine",
        algorithm="ball_tree",
    )
    radians = np.radians(np.asarray(coordinates, dtype=float))
    return [int(label) for label in model.fit_predict(radians)]


def _validate_coordinates(coordinates: Sequence[tuple[float, float]]) -> None:
    for latitude, longitude in coordinates:
        if not -MAX_LATITUDE <= latitude <= MAX_LATITUDE:
            raise ValueError(f"Latitude out of range: {latitude}")
        if not -MAX_LONGITUDE <= longitude <= MAX_LONGITUDE:
            raise ValueError(f"Longitude out of range: {longitude}")
