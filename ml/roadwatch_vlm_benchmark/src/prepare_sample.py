"""Select a balanced, visually diverse benchmark sample across multiple YOLO datasets."""

from __future__ import annotations

import argparse
import random
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image

from utils import (
    load_config,
    load_yolo_class_map,
    parse_yolo_line_to_pixel_bbox,
    setup_logging,
)


@dataclass
class CandidateObject:
    """Represents a single detected object parsed from a source YOLO dataset."""

    source_dataset: str
    image_path: str
    label_path: str
    label_line_index: int
    class_id: int
    class_name: str
    bbox_x1: int
    bbox_y1: int
    bbox_x2: int
    bbox_y2: int
    image_width: int
    image_height: int
    relative_area: float


def resolve_single_dataset_paths(ds_cfg: dict[str, Any]) -> tuple[Path, Path, Path]:
    """Resolve data.yaml, images_dir, and labels_dir for one dataset entry."""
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


def find_image_for_label(
    label_path: Path, images_dir: Path, valid_extensions: set[str]
) -> Path | None:
    """Locate the matching image file for a given YOLO label file stem."""
    stem = label_path.stem
    for ext in valid_extensions:
        for variant in (ext, ext.upper()):
            candidate = images_dir / f"{stem}{variant}"
            if candidate.exists():
                return candidate
    return None


def collect_dataset_candidates(
    ds_cfg: dict[str, Any],
    target_classes: set[str],
    valid_extensions: set[str],
    logger: Any,
) -> dict[str, list[CandidateObject]]:
    """Scan one YOLO dataset and map its local classes to canonical target classes."""
    ds_name = str(ds_cfg["name"])
    class_mapping: dict[str, str] = ds_cfg.get("class_mapping") or {}
    if not class_mapping:
        logger.info("Skipping '%s' (empty class_mapping).", ds_name)
        return {}

    data_yaml, images_dir, labels_dir = resolve_single_dataset_paths(ds_cfg)
    raw_class_map = load_yolo_class_map(data_yaml)

    if not labels_dir.exists():
        logger.warning("[%s] Skipping - labels directory not found: %s", ds_name, labels_dir)
        return {}
    if not images_dir.exists():
        logger.warning("[%s] Skipping - images directory not found: %s", ds_name, images_dir)
        return {}

    candidates_by_class: dict[str, list[CandidateObject]] = defaultdict(list)
    label_files = sorted(labels_dir.glob("*.txt"))
    logger.info(
        "[%s] Scanning %d YOLO label files in %s", ds_name, len(label_files), labels_dir
    )

    for label_path in label_files:
        image_path = find_image_for_label(label_path, images_dir, valid_extensions)
        if image_path is None:
            continue

        try:
            with Image.open(image_path) as img:
                img_width, img_height = img.size
        except Exception as exc:
            logger.warning("[%s] Could not open image %s: %s", ds_name, image_path, exc)
            continue

        if img_width <= 0 or img_height <= 0:
            continue

        for line_idx, raw_line in enumerate(
            label_path.read_text(encoding="utf-8").splitlines()
        ):
            line = raw_line.strip()
            if not line:
                continue

            parts = line.split()
            if len(parts) < 5:
                continue

            try:
                class_id = int(float(parts[0]))
            except ValueError:
                logger.warning(
                    "[%s] Non-numeric class ID at line %d in %s",
                    ds_name,
                    line_idx,
                    label_path.name,
                )
                continue

            raw_name = raw_class_map.get(class_id)
            if raw_name is None:
                continue

            canonical_name = class_mapping.get(raw_name)
            if canonical_name not in target_classes:
                continue

            try:
                bbox = parse_yolo_line_to_pixel_bbox(parts, img_width, img_height)
            except ValueError:
                logger.warning(
                    "[%s] Non-numeric coordinates at line %d in %s",
                    ds_name,
                    line_idx,
                    label_path.name,
                )
                continue

            if bbox is None:
                logger.warning(
                    "[%s] Invalid/zero box dimensions at line %d in %s",
                    ds_name,
                    line_idx,
                    label_path.name,
                )
                continue

            x1, y1, x2, y2 = bbox
            rel_area = ((x2 - x1) * (y2 - y1)) / float(img_width * img_height)
            candidates_by_class[canonical_name].append(
                CandidateObject(
                    source_dataset=ds_name,
                    image_path=str(image_path),
                    label_path=str(label_path),
                    label_line_index=line_idx,
                    class_id=class_id,
                    class_name=canonical_name,
                    bbox_x1=x1,
                    bbox_y1=y1,
                    bbox_x2=x2,
                    bbox_y2=y2,
                    image_width=img_width,
                    image_height=img_height,
                    relative_area=rel_area,
                )
            )

    return candidates_by_class


def stratified_diverse_sample(
    candidates: list[CandidateObject],
    target_count: int,
    max_per_image: int,
    rng: random.Random,
) -> list[CandidateObject]:
    """Sample objects across source datasets and bounding-box scale quantiles."""
    shuffled = list(candidates)
    rng.shuffle(shuffled)

    sorted_by_area = sorted(shuffled, key=lambda c: c.relative_area)
    num_strata = min(5, max(1, len(sorted_by_area)))
    strata: list[list[CandidateObject]] = [
        list(chunk) for chunk in np.array_split(sorted_by_area, num_strata) if len(chunk) > 0
    ]
    for stratum in strata:
        rng.shuffle(stratum)

    selected: list[CandidateObject] = []
    image_counts: dict[str, int] = defaultdict(int)

    while len(selected) < target_count and any(strata):
        for stratum in strata:
            if len(selected) >= target_count:
                break
            while stratum:
                candidate = stratum.pop()
                if image_counts[candidate.image_path] < max_per_image:
                    selected.append(candidate)
                    image_counts[candidate.image_path] += 1
                    break

    return selected


def run_prepare_sample(config_path: str | Path) -> None:
    """Execute multi-dataset sampling and save sample_manifest.csv."""
    logger = setup_logging()
    config = load_config(config_path)

    target_classes: list[str] = config["target_classes"]
    target_set = set(target_classes)
    valid_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

    sampling_cfg = config["sampling"]
    seed = int(sampling_cfg["seed"])
    objects_per_class = int(sampling_cfg["objects_per_class"])
    max_per_image = int(sampling_cfg["max_objects_per_image_per_class"])

    rng = random.Random(seed)
    combined_candidates: dict[str, list[CandidateObject]] = defaultdict(list)

    for ds_cfg in config["datasets"]:
        ds_candidates = collect_dataset_candidates(
            ds_cfg=ds_cfg,
            target_classes=target_set,
            valid_extensions=valid_extensions,
            logger=logger,
        )
        for cls_name, items in ds_candidates.items():
            combined_candidates[cls_name].extend(items)

    records: list[dict[str, Any]] = []
    shortages: list[str] = []

    for class_name in target_classes:
        pool = combined_candidates.get(class_name, [])
        selected = stratified_diverse_sample(
            candidates=pool,
            target_count=objects_per_class,
            max_per_image=max_per_image,
            rng=rng,
        )

        by_ds = defaultdict(int)
        for obj in selected:
            by_ds[obj.source_dataset] += 1

        logger.info(
            "Class '%s': %d eligible -> %d selected (target: %d) | breakdown: %s",
            class_name,
            len(pool),
            len(selected),
            objects_per_class,
            dict(by_ds),
        )

        if len(selected) < objects_per_class:
            shortages.append(
                f"{class_name}: selected {len(selected)}/{objects_per_class} "
                f"(eligible pool: {len(pool)}, max_per_image: {max_per_image})"
            )

        selected.sort(key=lambda c: (c.source_dataset, c.image_path, c.label_line_index))
        for idx, obj in enumerate(selected, start=1):
            row = asdict(obj)
            row.pop("relative_area", None)
            row["object_id"] = f"{class_name}_{idx:04d}"
            records.append(row)

    manifest_path = Path(config["paths"]["manifest_file"])
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    columns = [
        "object_id",
        "source_dataset",
        "image_path",
        "label_path",
        "label_line_index",
        "class_id",
        "class_name",
        "bbox_x1",
        "bbox_y1",
        "bbox_x2",
        "bbox_y2",
        "image_width",
        "image_height",
    ]
    df = pd.DataFrame(records, columns=columns)
    df.to_csv(manifest_path, index=False)
    logger.info("Saved %d total objects to %s", len(df), manifest_path)

    if shortages:
        logger.error("SHORTAGE REPORT - Fewer than %d objects selected:", objects_per_class)
        for msg in shortages:
            logger.error("  - %s", msg)
        raise RuntimeError(
            "Sampling completed with class shortages. Check class_mapping or folder paths."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare balanced multi-dataset sample.")
    parser.add_argument(
        "--config", type=str, default="config.yaml", help="Path to config.yaml"
    )
    args = parser.parse_args()
    run_prepare_sample(args.config)


if __name__ == "__main__":
    main()