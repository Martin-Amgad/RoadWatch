"""Shared utilities for configuration, logging, paths, and YOLO parsing."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

load_dotenv(override=True)

def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure standardized UTC logging for the benchmark pipeline."""
    logging.basicConfig(
        level=level,
        format="%(asctime)sZ [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    logging.Formatter.converter = lambda *args: datetime.now(timezone.utc).timetuple()
    return logging.getLogger("roadwatch")


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_config(config_path: str | Path) -> dict[str, Any]:
    """Load and validate basic structure of the YAML configuration file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if not isinstance(config, dict):
        raise ValueError(f"Invalid YAML structure in {path}")
    return config


def resolve_dataset_paths(config: dict[str, Any]) -> tuple[Path, Path, Path]:
    """Resolve data.yaml, images directory, and labels directory from config."""
    ds_cfg = config["dataset"]
    root = Path(ds_cfg["root"])

    data_yaml = Path(ds_cfg["data_yaml"])
    if not data_yaml.is_absolute():
        data_yaml = root / data_yaml

    images_dir = Path(ds_cfg["images_dir"])
    if not images_dir.is_absolute():
        images_dir = root / images_dir

    labels_dir = Path(ds_cfg["labels_dir"])
    if not labels_dir.is_absolute():
        labels_dir = root / labels_dir

    return data_yaml, images_dir, labels_dir


def load_yolo_class_map(data_yaml_path: Path) -> dict[int, str]:
    """Load class ID -> class name mapping from YOLO data.yaml.

    Supports both list-style (`names: ['a', 'b']`) and dict-style (`names: {0: 'a', 1: 'b'}`).
    """
    if not data_yaml_path.exists():
        raise FileNotFoundError(f"Dataset data.yaml not found: {data_yaml_path}")

    with data_yaml_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict) or "names" not in data:
        raise ValueError(f"'names' key missing in {data_yaml_path}")

    names = data["names"]
    if isinstance(names, list):
        return {idx: str(name) for idx, name in enumerate(names)}
    if isinstance(names, dict):
        return {int(idx): str(name) for idx, name in names.items()}

    raise ValueError(f"Unsupported 'names' format in {data_yaml_path}: {type(names)}")


def yolo_to_pixel_bbox(
    x_center: float,
    y_center: float,
    width: float,
    height: float,
    img_width: int,
    img_height: int,
) -> tuple[int, int, int, int]:
    """Convert normalized YOLO (xc, yc, w, h) to clamped pixel (x1, y1, x2, y2)."""
    box_w = width * img_width
    box_h = height * img_height
    x1 = int(round((x_center * img_width) - (box_w / 2.0)))
    y1 = int(round((y_center * img_height) - (box_h / 2.0)))
    x2 = int(round((x_center * img_width) + (box_w / 2.0)))
    y2 = int(round((y_center * img_height) + (box_h / 2.0)))

    x1 = max(0, min(x1, img_width - 1))
    y1 = max(0, min(y1, img_height - 1))
    x2 = max(x1 + 1, min(x2, img_width))
    y2 = max(y1 + 1, min(y2, img_height))

    return x1, y1, x2, y2


def parse_yolo_line_to_pixel_bbox(
    parts: list[str],
    img_width: int,
    img_height: int,
) -> tuple[int, int, int, int] | None:
    """Parse either a 5-value YOLO bbox or a polygon YOLO line into pixel (x1, y1, x2, y2)."""
    coords = [float(v) for v in parts[1:]]

    if len(coords) == 4:
        xc, yc, w, h = coords
        if w <= 0.0 or h <= 0.0:
            return None
        return yolo_to_pixel_bbox(xc, yc, w, h, img_width, img_height)

    # Polygon format: class_id x1 y1 x2 y2 ... xn yn (even number of coordinates >= 6)
    if len(coords) >= 6 and len(coords) % 2 == 0:
        xs = coords[0::2]
        ys = coords[1::2]
        x1 = max(0, min(int(round(min(xs) * img_width)), img_width - 1))
        y1 = max(0, min(int(round(min(ys) * img_height)), img_height - 1))
        x2 = max(x1 + 1, min(int(round(max(xs) * img_width)), img_width))
        y2 = max(y1 + 1, min(int(round(max(ys) * img_height)), img_height))
        if x2 <= x1 or y2 <= y1:
            return None
        return x1, y1, x2, y2

    return None