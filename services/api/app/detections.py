from collections.abc import Mapping, Sequence
from typing import Any

from .domain import Detection


def select_primary_detection(detections: Sequence[Detection]) -> Detection | None:
    if not detections:
        return None
    # Return the highest confidence overall
    return max(detections, key=lambda d: d.confidence)


def get_top_detections(detections: Sequence[Detection], limit: int = 5) -> list[Detection]:
    """
    Returns the primary detection, plus up to (limit - 1) other detections
    that have the SAME class_name as the primary.
    """
    if not detections:
        return []

    # 1. Find the absolute highest confidence detection (the primary)
    primary = max(detections, key=lambda d: d.confidence)
    
    # 2. Filter to only keep detections of the exact same class
    same_class = [d for d in detections if d.class_name == primary.class_name]
    
    # 3. Sort them by confidence (highest first)
    same_class.sort(key=lambda d: d.confidence, reverse=True)
    
    # 4. Return the top N (default 5)
    return same_class[:limit]


def detections_to_json(detections: Sequence[Detection]) -> list[dict[str, Any]]:
    return [
        {
            "class_name": detection.class_name,
            "confidence": detection.confidence,
            "bbox": list(detection.bbox),
        }
        for detection in detections
    ]


def detections_from_json(items: Sequence[Mapping[str, Any]]) -> tuple[Detection, ...]:
    return tuple(detection_from_mapping(item) for item in items)


def detection_from_mapping(item: Mapping[str, Any]) -> Detection:
    x_min, y_min, x_max, y_max = (float(value) for value in item["bbox"])
    return Detection(
        class_name=str(item["class_name"]),
        confidence=float(item["confidence"]),
        bbox=(x_min, y_min, x_max, y_max),
    )