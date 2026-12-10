import pytest

from ml.severity.severity import severity

IMAGE_SIZE = (1000, 1000)


def detection(
    class_name: str = "pothole", confidence: float = 1.0, area: float = 0.20
) -> dict:
    height = area * IMAGE_SIZE[1]
    return {
        "class_name": class_name,
        "confidence": confidence,
        "bbox": [0.0, 0.0, float(IMAGE_SIZE[0]), height],
    }


def test_no_detection_is_none_with_zero_score() -> None:
    assert severity([], *IMAGE_SIZE) == {"label": "None", "score": 0.0}


@pytest.mark.parametrize(
    ("class_name", "expected"),
    [
        ("pothole", {"label": "High", "score": 1.0}),
        ("alligator_crack", {"label": "High", "score": 0.9}),
        ("transverse_crack", {"label": "High", "score": 0.6}),
        ("longitudinal_crack", {"label": "Medium", "score": 0.5}),
    ],
)
def test_category_weights(class_name: str, expected: dict) -> None:
    assert severity([detection(class_name)], *IMAGE_SIZE) == expected


@pytest.mark.parametrize(
    ("area", "score"),
    [(0.049, 0.5), (0.05, 0.75), (0.149, 0.75), (0.15, 1.0)],
)
def test_area_band_boundaries(area: float, score: float) -> None:
    assert severity([detection(area=area)], *IMAGE_SIZE)["score"] == score


@pytest.mark.parametrize(
    ("confidence", "label"),
    [(0.55, "High"), (0.549, "Medium"), (0.30, "Medium"), (0.299, "Low")],
)
def test_label_thresholds(confidence: float, label: str) -> None:
    result = severity([detection(confidence=confidence)], *IMAGE_SIZE)

    assert result["label"] == label


def test_highest_scoring_detection_decides() -> None:
    items = [
        detection("longitudinal_crack", 0.9, 0.01),
        detection("alligator_crack", 0.8, 0.30),
        detection("pothole", 0.4, 0.01),
    ]

    result = severity(items, *IMAGE_SIZE)

    assert result == {"label": "High", "score": pytest.approx(0.72)}


def test_many_small_detections_do_not_add_up() -> None:
    one = detection(confidence=0.5, area=0.01)

    assert severity([one] * 10, *IMAGE_SIZE) == severity([one], *IMAGE_SIZE)


def test_box_outside_image_is_clipped() -> None:
    item = {"class_name": "pothole", "confidence": 1.0, "bbox": [960, 0, 3000, 1000]}

    assert severity([item], *IMAGE_SIZE)["score"] == 0.5


@pytest.mark.parametrize(
    "item",
    [
        detection(confidence=1.2),
        {"class_name": "pothole", "confidence": 0.5, "bbox": [10, 10, 5, 20]},
    ],
)
def test_invalid_detection_is_rejected(item: dict) -> None:
    with pytest.raises(ValueError):
        severity([item], *IMAGE_SIZE)

def test_unknown_class_is_unsupported_not_rejected() -> None:
    result = severity([detection("D40")], 1000, 500)
    assert result == {"label": "None", "score": 0.0}
    

@pytest.mark.parametrize("size", [(0, 100), (100, -1)])
def test_invalid_image_size_is_rejected(size: tuple[int, int]) -> None:
    with pytest.raises(ValueError):
        severity([], *size)
