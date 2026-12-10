"""Preliminary, rule-based severity estimate for one analyzed image."""

from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path

import yaml

RULES_PATH = Path(__file__).with_name("rules.yaml")
LABEL_HIGH = "High"
LABEL_MEDIUM = "Medium"
LABEL_LOW = "Low"
LABEL_NONE = "None"
NO_DETECTION_SCORE = 0.0


@lru_cache(maxsize=1)
def _load_rules() -> dict:
    return yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))


def severity(
    detections: Sequence[Mapping], image_width: int, image_height: int
) -> dict:
    """Return {"label", "score"}; the highest-scoring detection decides both.

    Each detection is {class_name, confidence, bbox}, with bbox given as
    [x_min, y_min, x_max, y_max] in pixels of the original image.
    """
    if image_width <= 0 or image_height <= 0:
        raise ValueError("Image width and height must be positive")
    if not detections:
        return {"label": LABEL_NONE, "score": NO_DETECTION_SCORE}
    rules = _load_rules()
    scored = [
        _score_detection(detection, image_width, image_height, rules)
        for detection in detections
        if detection["class_name"] in rules["category_weights"]
    ]
    if not scored:
        # No detection belongs to a class the rules cover.
        # Preliminary severity is undefined -> "None", never a 500.
        return {"label": LABEL_NONE, "score": NO_DETECTION_SCORE}
    score = max(scored)
    return {"label": _label_for(score, rules), "score": score}


def _score_detection(
    detection: Mapping, image_width: int, image_height: int, rules: Mapping
) -> float:
    class_name = detection["class_name"]
    if class_name not in rules["category_weights"]:
        raise ValueError(f"Unknown damage category: {class_name}")
    confidence = detection["confidence"]
    if not 0.0 <= confidence <= 1.0:
        raise ValueError(f"Confidence out of range: {confidence}")
    area_fraction = _area_fraction(detection["bbox"], image_width, image_height)
    weight = rules["category_weights"][class_name]
    return weight * _area_factor(area_fraction, rules) * confidence


def _area_fraction(bbox: Sequence[float], image_width: int, image_height: int) -> float:
    x_min, y_min, x_max, y_max = bbox
    if x_max < x_min or y_max < y_min:
        raise ValueError(f"Bounding box corners are inverted: {list(bbox)}")
    width = max(0.0, min(x_max, image_width) - max(x_min, 0.0))
    height = max(0.0, min(y_max, image_height) - max(y_min, 0.0))
    return (width * height) / (image_width * image_height)


def _area_factor(area_fraction: float, rules: Mapping) -> float:
    for band in rules["area_bands"]:
        if area_fraction < band["below"]:
            return band["factor"]
    return rules["largest_area_factor"]


def _label_for(score: float, rules: Mapping) -> str:
    thresholds = rules["label_thresholds"]
    if score >= thresholds["high"]:
        return LABEL_HIGH
    if score >= thresholds["medium"]:
        return LABEL_MEDIUM
    return LABEL_LOW
