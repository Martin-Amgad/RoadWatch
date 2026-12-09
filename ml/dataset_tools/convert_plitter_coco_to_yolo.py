"""Convert pLitterStreet COCO JSON annotations into YOLO .txt labels + data.yaml."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import yaml


def main() -> None:
    root = Path("data/datasets/raw/pLitterStreet")
    labels_dir = root / "yolo_labels"
    labels_dir.mkdir(parents=True, exist_ok=True)

    json_files = [root / "annotations" / "10_class_splits" / "annotations_all.json"]
    if not json_files:
        raise FileNotFoundError(f"No COCO JSON files found anywhere under {root}")

    print(f"Found {len(json_files)} JSON files:")
    for jf in json_files:
        print(f"  - {jf}")

    cat_id_to_idx: dict[int, int] = {}
    class_names: list[str] = []
    image_meta: dict[int, tuple[str, int, int]] = {}
    anns_by_image: dict[int, list[tuple[int, list[float]]]] = defaultdict(list)

    for jf in json_files:
        data = json.loads(jf.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "annotations" not in data or "images" not in data:
            print(f"  [Skipping non-COCO JSON: {jf.name}]")
            continue

        for cat in data.get("categories", []):
            name = str(cat["name"])
            if name not in class_names:
                class_names.append(name)
            cat_id_to_idx[int(cat["id"])] = class_names.index(name)

        for img in data.get("images", []):
            image_meta[int(img["id"])] = (
                Path(str(img["file_name"])).name,
                int(img["width"]),
                int(img["height"]),
            )

        for ann in data.get("annotations", []):
            if ann.get("iscrowd", 0) == 1:
                continue
            bbox = ann.get("bbox")
            if not bbox or len(bbox) != 4:
                continue
            anns_by_image[int(ann["image_id"])].append(
                (int(ann["category_id"]), [float(v) for v in bbox])
            )

    written = 0
    for img_id, (file_name, img_w, img_h) in image_meta.items():
        if img_w <= 0 or img_h <= 0:
            continue
        lines: list[str] = []
        for cat_id, (x, y, w, h) in anns_by_image.get(img_id, []):
            if w <= 0 or h <= 0 or cat_id not in cat_id_to_idx:
                continue
            cls_idx = cat_id_to_idx[cat_id]
            xc = max(0.0, min(1.0, (x + w / 2.0) / img_w))
            yc = max(0.0, min(1.0, (y + h / 2.0) / img_h))
            wn = max(0.0, min(1.0, w / img_w))
            hn = max(0.0, min(1.0, h / img_h))
            lines.append(f"{cls_idx} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}")

        if lines:
            stem = Path(file_name).stem
            (labels_dir / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            written += 1

    data_yaml = root / "data.yaml"
    data_yaml.write_text(
        yaml.safe_dump({"nc": len(class_names), "names": class_names}, sort_keys=False),
        encoding="utf-8",
    )
    print(f"Converted {written} labeled images -> {labels_dir}")
    print(f"Detected pLitterStreet classes: {class_names}")


if __name__ == "__main__":
    main()