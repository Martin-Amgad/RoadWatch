import math

import pytest

from ml.clustering.cluster import EARTH_RADIUS_METERS, cluster

BASE_LATITUDE = 30.0444
BASE_LONGITUDE = 31.2357
EPS_METERS = 15.0


def north_of_base(meters: float) -> tuple[float, float]:
    offset = math.degrees(meters / EARTH_RADIUS_METERS)
    return BASE_LATITUDE + offset, BASE_LONGITUDE


def east_of_base(meters: float) -> tuple[float, float]:
    parallel_radius = EARTH_RADIUS_METERS * math.cos(math.radians(BASE_LATITUDE))
    return BASE_LATITUDE, BASE_LONGITUDE + math.degrees(meters / parallel_radius)


def run(points: list[tuple[float, float]]) -> list[int]:
    return cluster(points, eps_meters=EPS_METERS, min_samples=2)


def test_empty_input_returns_empty_list() -> None:
    assert cluster([]) == []


def test_single_report_is_unclustered() -> None:
    assert run([north_of_base(0)]) == [-1]


def test_tight_group_shares_one_label() -> None:
    assert run([north_of_base(0), north_of_base(4), east_of_base(5)]) == [0, 0, 0]


def test_separated_groups_get_different_labels() -> None:
    points = [north_of_base(m) for m in (0, 5, 500, 505)]

    assert run(points) == [0, 0, 1, 1]


def test_isolated_report_is_noise() -> None:
    points = [north_of_base(m) for m in (0, 5, 300)]

    assert run(points) == [0, 0, -1]


@pytest.mark.parametrize("make_point", [north_of_base, east_of_base])
@pytest.mark.parametrize(("distance", "expected"), [(14.9, [0, 0]), (15.1, [-1, -1])])
def test_near_eps_edge(make_point, distance: float, expected: list[int]) -> None:
    assert run([make_point(0), make_point(distance)]) == expected


def test_chain_of_close_reports_joins_one_group() -> None:
    points = [north_of_base(m) for m in (0, 12, 24, 36)]

    assert run(points) == [0, 0, 0, 0]


def test_identical_coordinates_are_grouped() -> None:
    assert run([north_of_base(0), north_of_base(0)]) == [0, 0]


def test_min_samples_is_configurable() -> None:
    points = [north_of_base(0), north_of_base(5)]

    assert cluster(points, eps_meters=EPS_METERS, min_samples=3) == [-1, -1]


def test_defaults_come_from_config_file() -> None:
    assert cluster([north_of_base(0), north_of_base(5)]) == [0, 0]


@pytest.mark.parametrize("point", [(91.0, 31.0), (30.0, 181.0), (float("nan"), 31.0)])
def test_invalid_coordinates_are_rejected(point: tuple[float, float]) -> None:
    with pytest.raises(ValueError):
        cluster([point])
