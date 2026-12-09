"""Convert pLitterStreet COCO JSON annotations into canonical 7-class RoadWatch YOLO labels.

Reads ONLY `annotations/10_class_splits/annotations_all.json` by default, filters
exclusively for accumulated `pile` annotations mapped to RoadWatch canonical class ID 4
(`trash_pile`), discards individual litter and unrelated classes, writes clean YOLO
`.txt` labels, and generates a canonical `data.yaml`.
"""

from __future__ import annotations

import argparse
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import yaml

CANONICAL_CLASSES: dict[int, str] = {
    0: "longitudinal_crack",
    1: "transverse_crack",
    2: "alligator_crack",
    3: "pothole",
    4: "trash_pile",
    5: "drainage_issues",
    6: "damaged_infrastructure",
}

# Explicit source category name (normalized lowercase) -> canonical target class name.
# Only categories listed here are retained; all other categories are discarded.
EXPLICIT_SOURCE_TO_TARGET: dict[str, str] = {
    "pile": "trash_pile",
}


def load_canonical_taxonomy(classes_yaml: Path | None) -> dict[int, str]:
    """Load and validate canonical 7-class ID -> name mapping from classes.yaml if present."""
    if classes_yaml is not None and classes_yaml.exists():
        raw = yaml.safe_load(classes_yaml.read_text(encoding="utf-8"))
        names = raw.get("names") if isinstance(raw, dict) else None
        if isinstance(names, dict):
            loaded = {int(k): str(v) for k, v in names.items()}
        elif isinstance(names, list):
            loaded = {i: str(v) for i, v in enumerate(names)}
        else:
            raise ValueError(f"Invalid 'names' structure in {classes_yaml}")

        if loaded != CANONICAL_CLASSES:
            raise ValueError(
                f"Taxonomy mismatch in {classes_yaml}.\n"
                f"  Expected: {CANONICAL_CLASSES}\n"
                f"  Found:    {loaded}"
            )
        return loaded
    return dict(CANONICAL_CLASSES)


def coco_bbox_to_yolo(
    bbox: list[float], img_w: int, img_h: int, min_box_norm: float = 1e-4
) -> tuple[float, float, float, float] | None:
    """Convert COCO [x_min, y_min, width, height] pixels to clamped YOLO [xc, yc, wn, hn]."""
    x, y, w, h = bbox
    if w <= 0.0 or h <= 0.0 or img_w <= 0 or img_h <= 0:
        return None

    x1 = max(0.0, min(float(img_w), x))
    y1 = max(0.0, min(float(img_h), y))
    x2 = max(0.0, min(float(img_w), x + w))
    y2 = max(0.0, min(float(img_h), y + h))

    clipped_w = x2 - x1
    clipped_h = y2 - y1
    if clipped_w <= 0.0 or clipped_h <= 0.0:
        return None

    wn = clipped_w / float(img_w)
    hn = clipped_h / float(img_h)
    if wn < min_box_norm or hn < min_box_norm:
        return None

    xc = (x1 + clipped_w / 2.0) / float(img_w)
    yc = (y1 + clipped_h / 2.0) / float(img_h)
    return (xc, yc, wn, hn)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert pLitterStreet 10-class COCO JSON to canonical RoadWatch YOLO labels."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("data/datasets/raw/pLitterStreet"),
        help="Root directory of pLitterStreet dataset.",
    )
    parser.add_argument(
        "--coco-json",
        type=Path,
        default=None,
        help="Path to single authoritative COCO JSON (defaults to <root>/annotations/10_class_splits/annotations_all.json).",
    )
    parser.add_argument(
        "--classes-yaml",
        type=Path,
        default=Path("data/datasets/raw/classes.yaml"),
        help="Path to project classes.yaml for canonical ID verification.",
    )
    parser.add_argument(
        "--out-labels-dir",
        type=Path,
        default=None,
        help="Output directory for YOLO .txt files (defaults to <root>/yolo_labels).",
    )
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="Fail instead of clearing an existing non-empty output labels directory.",
    )
    args = parser.parse_args()

    root: Path = args.root
    coco_json: Path = args.coco_json or (
        root / "annotations" / "10_class_splits" / "annotations_all.json"
    )
    labels_dir: Path = args.out_labels_dir or (root / "yolo_labels")

    if not coco_json.exists():
        raise FileNotFoundError(
            f"Authoritative COCO JSON not found: {coco_json}\n"
            "Refusing to fall back to rglob('*.json') to avoid mixing 4-class and 10-class schemas."
        )

    canonical_id_to_name = load_canonical_taxonomy(args.classes_yaml)
    canonical_name_to_id = {name: cid for cid, name in canonical_id_to_name.items()}

    # Prevent silently mixing stale labels from prior unfiltered runs
    if labels_dir.exists() and any(labels_dir.iterdir()):
        if args.no_clean:
            raise FileExistsError(
                f"Output directory {labels_dir} is not empty. Remove it or omit --no-clean."
            )
        shutil.rmtree(labels_dir)
    labels_dir.mkdir(parents=True, exist_ok=True)

    print(f"Reading authoritative COCO JSON: {coco_json}")
    data = json.loads(coco_json.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "annotations" not in data or "images" not in data:
        raise ValueError(f"File is not a valid COCO detection dataset: {coco_json}")

    # 1. Build explicit source category_id -> canonical target class_id mapping
    original_categories: dict[int, str] = {}
    retained_cat_map: dict[int, tuple[str, int, str]] = {}
    excluded_categories: list[tuple[int, str]] = []

    for cat in sorted(data.get("categories", []), key=lambda c: int(c["id"])):
        src_id = int(cat["id"])
        src_name = str(cat["name"]).strip()
        original_categories[src_id] = src_name

        norm_key = src_name.lower()
        if norm_key in EXPLICIT_SOURCE_TO_TARGET:
            target_name = EXPLICIT_SOURCE_TO_TARGET[norm_key]
            if target_name not in canonical_name_to_id:
                raise KeyError(f"Mapped target '{target_name}' missing from canonical taxonomy.")
            target_id = canonical_name_to_id[target_name]
            retained_cat_map[src_id] = (src_name, target_id, target_name)
        else:
            excluded_categories.append((src_id, src_name))

    if not retained_cat_map:
        raise RuntimeError(
            f"None of the configured source classes {list(EXPLICIT_SOURCE_TO_TARGET)} "
            f"matched COCO categories: {original_categories}"
        )

    # 2. Index image metadata (detecting any duplicate image IDs or file stems)
    image_meta: dict[int, tuple[str, int, int]] = {}
    seen_stems: set[str] = set()
    for img in data.get("images", []):
        img_id = int(img["id"])
        file_name = Path(str(img["file_name"])).name
        stem = Path(file_name).stem
        if stem in seen_stems:
            raise ValueError(f"Duplicate image stem detected in COCO JSON: '{stem}'")
        seen_stems.add(stem)
        image_meta[img_id] = (file_name, int(img["width"]), int(img["height"]))

    # 3. Filter annotations strictly to retained categories
    raw_ann_counts: Counter[str] = Counter()
    retained_ann_counts: Counter[str] = Counter()
    skipped_crowd = 0
    skipped_unmapped = 0
    skipped_invalid_bbox = 0
    anns_by_image: dict[int, list[tuple[int, str, list[float]]]] = defaultdict(list)

    for ann in data.get("annotations", []):
        src_id = int(ann["category_id"])
        src_name = original_categories.get(src_id, f"unknown_{src_id}")
        raw_ann_counts[src_name] += 1

        if ann.get("iscrowd", 0) == 1:
            skipped_crowd += 1
            continue

        if src_id not in retained_cat_map:
            skipped_unmapped += 1
            continue

        bbox = ann.get("bbox")
        if not isinstance(bbox, list) or len(bbox) != 4:
            skipped_invalid_bbox += 1
            continue

        _, target_id, target_name = retained_cat_map[src_id]
        anns_by_image[int(ann["image_id"])].append(
            (target_id, target_name, [float(v) for v in bbox])
        )

    # 4. Write YOLO .txt labels ONLY for images with >= 1 retained annotation
    images_written = 0
    for img_id, (file_name, img_w, img_h) in sorted(image_meta.items()):
        img_anns = anns_by_image.get(img_id)
        if not img_anns:
            continue

        lines: list[str] = []
        for target_id, target_name, bbox in img_anns:
            yolo_box = coco_bbox_to_yolo(bbox, img_w, img_h)
            if yolo_box is None:
                skipped_invalid_bbox += 1
                continue
            xc, yc, wn, hn = yolo_box
            lines.append(f"{target_id} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}")
            retained_ann_counts[target_name] += 1

        if lines:
            stem = Path(file_name).stem
            (labels_dir / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            images_written += 1

    # 5. Write canonical 7-class data.yaml consistent with RoadWatch taxonomy
    data_yaml_path = root / "data.yaml"
    data_yaml_payload = {
        "path": root.as_posix(),
        "train": "images/images",
        "val": "images/images",
        "nc": len(canonical_id_to_name),
        "names": canonical_id_to_name,
    }
    data_yaml_path.write_text(
        yaml.safe_dump(data_yaml_payload, sort_keys=False), encoding="utf-8"
    )

    # 6. Validation & audit summary
    print("\n=== pLitterStreet Conversion Audit Report ===")
    print("Original categories found:")
    for src_id, src_name in original_categories.items():
        print(f"  - [{src_id}] {src_name} (raw annotations: {raw_ann_counts[src_name]})")

    print("\nCategories RETAINED (source -> target):")
    for src_id, (src_name, target_id, target_name) in retained_cat_map.items():
        print(f"  - [{src_id}] '{src_name}' -> [{target_id}] '{target_name}'")

    print("\nCategories EXCLUDED:")
    for src_id, src_name in excluded_categories:
        print(f"  - [{src_id}] '{src_name}' (excluded {raw_ann_counts[src_name]} annotations)")

    print("\nRetained annotations per target class:")
    for target_name, count in sorted(retained_ann_counts.items()):
        print(f"  - {target_name} (id={canonical_name_to_id[target_name]}): {count}")

    print(f"\nTotal COCO images scanned:                 {len(image_meta)}")
    print(f"Images written (>=1 retained annotation):  {images_written}")
    print(f"Skipped annotations (unmapped categories): {skipped_unmapped}")
    print(f"Skipped annotations (iscrowd=1):           {skipped_crowd}")
    print(f"Skipped annotations (invalid/zero bbox):   {skipped_invalid_bbox}")
    print(f"Output labels directory:                   {labels_dir}")
    print(f"Updated canonical YAML:                    {data_yaml_path}")


if __name__ == "__main__":
    main()