"""Build the full 7-class RoadWatch YOLO dataset with a leak-free 3-way train/val/test split.

Features:
- Scans all split folders (`train`, `valid`, `val`, `test`, and root `Images`/`Labels`)
- Parses both YOLO `.txt` and Pascal VOC `.xml` annotations automatically
- Excludes held-out benchmark images (sample_manifest.csv) to prevent evaluation leakage
- Deduplicates identical image files via SHA-256
- Caps Roboflow `.rf.<hash>` augmented copies (`--max-rf-per-image`, default: 1) while
  keeping sequential video/dashcam frames grouped together in the same split
- Sanitizes and clamps normalized YOLO boxes to [0.0, 1.0]
- Supports `--dry-run` to preview exact per-dataset and per-class counts before copying
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import yaml
from PIL import Image

CANONICAL_CLASSES = [
    "longitudinal_crack",      # 0
    "transverse_crack",        # 1
    "alligator_crack",         # 2
    "pothole",                 # 3
    "trash_pile",              # 4
    "drainage_issues",         # 5
    "damaged_infrastructure",  # 6
]
CLASS_TO_ID = {name: idx for idx, name in enumerate(CANONICAL_CLASSES)}
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def load_source_names(data_yaml_path: Path) -> dict[int, str]:
    raw = yaml.safe_load(data_yaml_path.read_text(encoding="utf-8"))
    names = raw.get("names", {})
    if isinstance(names, list):
        return {i: str(n) for i, n in enumerate(names)}
    if isinstance(names, dict):
        return {int(k): str(v) for k, v in names.items()}
    raise ValueError(f"Unsupported 'names' format in {data_yaml_path}")


def load_excluded_images(manifest_path: Path | None) -> set[str]:
    """Return normalized source image paths from benchmark manifest to prevent leakage."""
    if manifest_path is None or not manifest_path.exists():
        return set()
    df = pd.read_csv(manifest_path)
    if "image_path" not in df.columns:
        return set()
    return {
        str(Path(p).resolve()).lower()
        for p in df["image_path"].dropna().astype(str)
    }


def discover_image_label_pairs(
    root: Path, cfg_images_dir: str, cfg_labels_dir: str
) -> list[tuple[Path, Path]]:
    """Find all valid (images_dir, labels_dir) split pairs under a dataset root."""
    pairs: list[tuple[Path, Path]] = []
    seen_pairs: set[tuple[str, str]] = set()

    def _add_pair(img_d: Path, lbl_d: Path) -> None:
        if img_d.exists() and lbl_d.exists():
            key = (img_d.resolve().as_posix(), lbl_d.resolve().as_posix())
            if key not in seen_pairs:
                seen_pairs.add(key)
                pairs.append((img_d, lbl_d))

    _add_pair(root / cfg_images_dir, root / cfg_labels_dir)

    for split in ("train", "valid", "val", "test"):
        _add_pair(root / split / "images", root / split / "labels")

    _add_pair(root / "Images", root / "Labels")
    _add_pair(root / "images", root / "labels")

    return pairs


def find_image(images_dir: Path, stem: str) -> Path | None:
    for ext in IMAGE_EXTS:
        cand = images_dir / f"{stem}{ext}"
        if cand.exists():
            return cand
    return None


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_rf_base_key(ds_name: str, stem: str) -> str:
    """Exact base image key before Roboflow `.rf.<hash>` augmentation suffix."""
    base = re.split(r"\.rf\.", stem, maxsplit=1)[0]
    return f"{ds_name}::{base}"


def extract_sequence_group(ds_name: str, stem: str) -> str:
    """Group Roboflow `.rf.<hash>` variants and burst/video frames sharing a sequence prefix."""
    base = re.split(r"\.rf\.", stem, maxsplit=1)[0]
    cleaned = re.sub(
        r"([_-](?:frame|img|seq|clip|aug|rot))?[_-]?\d+$", "", base, flags=re.IGNORECASE
    )
    return f"{ds_name}::{cleaned or base or stem}"


def _clamp_and_format(
    canon_id: int,
    xc: float,
    yc: float,
    w: float,
    h: float,
    min_box_size: float,
) -> str | None:
    x1 = max(0.0, min(1.0, xc - w / 2.0))
    y1 = max(0.0, min(1.0, yc - h / 2.0))
    x2 = max(0.0, min(1.0, xc + w / 2.0))
    y2 = max(0.0, min(1.0, yc + h / 2.0))
    nw, nh = x2 - x1, y2 - y1
    if nw < min_box_size or nh < min_box_size:
        return None
    return f"{canon_id} {(x1 + x2) / 2.0:.6f} {(y1 + y2) / 2.0:.6f} {nw:.6f} {nh:.6f}"


def parse_yolo_txt(
    txt_path: Path,
    src_id_to_canon_id: dict[int, int],
    min_box_size: float = 0.005,
) -> tuple[list[str], set[str]]:
    clean_lines: list[str] = []
    present: set[str] = set()
    for line in txt_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        try:
            src_cls = int(float(parts[0]))
            xc, yc, w, h = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
        except ValueError:
            continue

        if src_cls not in src_id_to_canon_id:
            continue

        canon_id = src_id_to_canon_id[src_cls]
        formatted = _clamp_and_format(canon_id, xc, yc, w, h, min_box_size)
        if formatted is not None:
            clean_lines.append(formatted)
            present.add(CANONICAL_CLASSES[canon_id])
    return clean_lines, present


def parse_voc_xml(
    xml_path: Path,
    img_path: Path,
    raw_label_to_canon_id: dict[str, int],
    min_box_size: float = 0.005,
) -> tuple[list[str], set[str]]:
    """Parse Pascal VOC `.xml` bounding boxes and normalize into YOLO format."""
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        return [], set()

    img_w = 0.0
    img_h = 0.0
    size_node = root.find("size")
    if size_node is not None:
        w_text = size_node.findtext("width")
        h_text = size_node.findtext("height")
        if w_text and h_text:
            img_w = float(w_text)
            img_h = float(h_text)

    if img_w <= 0 or img_h <= 0:
        with Image.open(img_path) as im:
            img_w, img_h = float(im.width), float(im.height)

    clean_lines: list[str] = []
    present: set[str] = set()

    for obj in root.findall("object"):
        raw_name = (obj.findtext("name") or "").strip()
        if raw_name not in raw_label_to_canon_id:
            continue

        bndbox = obj.find("bndbox")
        if bndbox is None:
            continue
        try:
            xmin = float(bndbox.findtext("xmin") or 0.0)
            ymin = float(bndbox.findtext("ymin") or 0.0)
            xmax = float(bndbox.findtext("xmax") or 0.0)
            ymax = float(bndbox.findtext("ymax") or 0.0)
        except ValueError:
            continue

        if xmax <= xmin or ymax <= ymin:
            continue

        xc = ((xmin + xmax) / 2.0) / img_w
        yc = ((ymin + ymax) / 2.0) / img_h
        w = (xmax - xmin) / img_w
        h = (ymax - ymin) / img_h

        canon_id = raw_label_to_canon_id[raw_name]
        formatted = _clamp_and_format(canon_id, xc, yc, w, h, min_box_size)
        if formatted is not None:
            clean_lines.append(formatted)
            present.add(CANONICAL_CLASSES[canon_id])

    return clean_lines, present


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the full 7-class RoadWatch YOLO dataset (train/val/test)."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("ml/roadwatch_vlm_benchmark/config.yaml"),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("ml/data/yolo_full_7class_v2"),
    )
    parser.add_argument(
        "--exclude-manifest",
        type=Path,
        default=None,
        help="Optional benchmark sample_manifest.csv to exclude (defaults to paths.manifest_file in config.yaml).",
    )
    parser.add_argument(
        "--max-rf-per-image",
        type=int,
        default=1,
        help="Max Roboflow `.rf.` augmented copies to keep per source image (default: 1; 0 = keep all).",
    )
    parser.add_argument(
        "--max-images-per-class",
        type=int,
        default=None,
        help="Optional cap per class (e.g. 6000) to prevent large classes from dominating; omit for 100%% uncapped.",
    )
    parser.add_argument(
        "--val-ratio",
        type=float,
        default=0.10,
        help="Fraction of dataset for validation (default: 0.10).",
    )
    parser.add_argument(
        "--test-ratio",
        type=float,
        default=0.10,
        help="Fraction of dataset for held-out testing (default: 0.10).",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan, deduplicate, and print split/class counts without writing files.",
    )
    parser.add_argument(
        "--zip",
        action="store_true",
        help="Also archive output directory into a .zip file.",
    )
    args = parser.parse_args()

    if args.val_ratio + args.test_ratio >= 1.0:
        raise ValueError("--val-ratio + --test-ratio must be less than 1.0")

    rng = random.Random(args.seed)
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))

    manifest_path = args.exclude_manifest
    if manifest_path is None and "paths" in cfg and "manifest_file" in cfg["paths"]:
        manifest_path = Path(cfg["paths"]["manifest_file"])
    excluded_images = load_excluded_images(manifest_path)
    if excluded_images:
        print(f"Loaded {len(excluded_images)} benchmark images to exclude from {manifest_path}")

    all_records: list[dict] = []
    seen_hashes: set[str] = set()
    rf_base_counts: Counter[str] = Counter()
    ds_stats: dict[str, int] = {}
    excluded_benchmark_hits = 0
    excluded_dup_hits = 0

    for ds in cfg.get("datasets", []):
        ds_name = ds["name"]
        root = Path(ds["root"])
        yaml_path = root / ds["data_yaml"]
        mapping: dict[str, str] = ds.get("class_mapping", {})

        raw_label_to_canon_id = {
            raw_lbl: CLASS_TO_ID[canon_lbl]
            for raw_lbl, canon_lbl in mapping.items()
            if canon_lbl in CLASS_TO_ID
        }
        if not raw_label_to_canon_id:
            print(f"[WARN] Skipping {ds_name}: no valid class_mapping entries.")
            continue

        src_id_to_canon_id: dict[int, int] = {}
        if yaml_path.exists():
            src_names = load_source_names(yaml_path)
            src_id_to_canon_id = {
                src_id: raw_label_to_canon_id[src_label]
                for src_id, src_label in src_names.items()
                if src_label in raw_label_to_canon_id
            }

        split_pairs = discover_image_label_pairs(
            root, ds.get("images_dir", "images"), ds.get("labels_dir", "labels")
        )
        if not split_pairs:
            print(f"[WARN] Skipping {ds_name}: no (images, labels) directory pairs found.")
            continue

        kept_for_ds = 0
        for images_dir, labels_dir in split_pairs:
            split_tag = images_dir.parent.name if images_dir.parent != root else "root"
            label_files = sorted(
                p for p in labels_dir.iterdir() if p.is_file() and p.suffix.lower() in (".txt", ".xml")
            )
            for lbl_file in label_files:
                img_path = find_image(images_dir, lbl_file.stem)
                if img_path is None:
                    continue

                if str(img_path.resolve()).lower() in excluded_images:
                    excluded_benchmark_hits += 1
                    continue

                if lbl_file.suffix.lower() == ".xml":
                    remapped_lines, present_classes = parse_voc_xml(
                        lbl_file, img_path, raw_label_to_canon_id
                    )
                else:
                    if not src_id_to_canon_id:
                        continue
                    remapped_lines, present_classes = parse_yolo_txt(
                        lbl_file, src_id_to_canon_id
                    )

                if not remapped_lines:
                    continue

                digest = file_sha256(img_path)
                if digest in seen_hashes:
                    excluded_dup_hits += 1
                    continue
                seen_hashes.add(digest)

                # Cap Roboflow `.rf.<hash>` augmented copies while leaving normal video frames intact
                if args.max_rf_per_image > 0 and ".rf." in lbl_file.stem:
                    rf_key = extract_rf_base_key(ds_name, lbl_file.stem)
                    if rf_base_counts[rf_key] >= args.max_rf_per_image:
                        excluded_dup_hits += 1
                        continue
                    rf_base_counts[rf_key] += 1

                all_records.append(
                    {
                        "uid": f"{ds_name}__{split_tag}__{lbl_file.stem}",
                        "source_dataset": ds_name,
                        "group": extract_sequence_group(ds_name, lbl_file.stem),
                        "img_path": img_path,
                        "lines": remapped_lines,
                        "classes": present_classes,
                    }
                )
                kept_for_ds += 1

        ds_stats[ds_name] = kept_for_ds
        print(f"Collected {kept_for_ds:>6} valid images from {ds_name} ({len(split_pairs)} split folder(s))")

    print(
        f"\nFiltered out {excluded_benchmark_hits} benchmark-leakage images and "
        f"{excluded_dup_hits} SHA-256 / .rf. augmented duplicates."
    )

    # Group records before capping/splitting so burst/video sequences stay in the same split
    groups: dict[str, list[dict]] = defaultdict(list)
    for rec in all_records:
        groups[rec["group"]].append(rec)

    group_keys = list(groups.keys())
    rng.shuffle(group_keys)

    if args.max_images_per_class is not None:
        kept_per_class: Counter[str] = Counter()
        selected_group_keys: list[str] = []
        for gk in group_keys:
            grp_recs = groups[gk]
            grp_classes = set().union(*(r["classes"] for r in grp_recs))
            if any(kept_per_class[c] < args.max_images_per_class for c in grp_classes):
                selected_group_keys.append(gk)
                for r in grp_recs:
                    for c in r["classes"]:
                        kept_per_class[c] += 1
        group_keys = selected_group_keys

    total_selected_images = sum(len(groups[gk]) for gk in group_keys)
    target_test = int(round(total_selected_images * args.test_ratio))
    target_val = int(round(total_selected_images * args.val_ratio))
    splits: dict[str, list[dict]] = {"test": [], "val": [], "train": []}

    for gk in group_keys:
        if len(splits["test"]) < target_test:
            splits["test"].extend(groups[gk])
        elif len(splits["val"]) < target_val:
            splits["val"].extend(groups[gk])
        else:
            splits["train"].extend(groups[gk])

    box_counts: dict[str, Counter] = {"train": Counter(), "val": Counter(), "test": Counter()}
    for split_name, items in splits.items():
        for rec in items:
            for ln in rec["lines"]:
                box_counts[split_name][CANONICAL_CLASSES[int(ln.split()[0])]] += 1

    mode_tag = "DRY RUN (No files written)" if args.dry_run else f"Created -> {args.out_dir}"
    print(f"\n=== Full 7-Class YOLO Dataset {mode_tag} ===")
    print(f"Train images: {len(splits['train'])} | Val images: {len(splits['val'])} | Test images: {len(splits['test'])}")
    for cname in CANONICAL_CLASSES:
        print(
            f"  {cname:<24} train={box_counts['train'][cname]:>6} | "
            f"val={box_counts['val'][cname]:>5} | test={box_counts['test'][cname]:>5}"
        )

    if args.dry_run:
        return

    if args.out_dir.exists():
        shutil.rmtree(args.out_dir)

    for split_name, items in splits.items():
        img_out = args.out_dir / split_name / "images"
        lbl_out = args.out_dir / split_name / "labels"
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)

        for rec in items:
            # Shorten very long names so paths stay under the Windows 260-character limit
            if len(rec["uid"]) > 80:
                tag = hashlib.sha256(rec["uid"].encode("utf-8")).hexdigest()[:12]
                rec["uid"] = f"{rec['uid'][:60]}_{tag}"
            src_img: Path = rec["img_path"]
            shutil.copy2(src_img, img_out / f"{rec['uid']}{src_img.suffix.lower()}")
            (lbl_out / f"{rec['uid']}.txt").write_text("\n".join(rec["lines"]) + "\n", encoding="utf-8")

    data_yaml = {
        "path": ".",
        "train": "train/images",
        "val": "val/images",
        "test": "test/images",
        "nc": len(CANONICAL_CLASSES),
        "names": {i: name for i, name in enumerate(CANONICAL_CLASSES)},
    }
    (args.out_dir / "data.yaml").write_text(yaml.safe_dump(data_yaml, sort_keys=False), encoding="utf-8")

    summary = {
        "train_images": len(splits["train"]),
        "val_images": len(splits["val"]),
        "test_images": len(splits["test"]),
        "max_rf_per_image": args.max_rf_per_image,
        "max_images_per_class": args.max_images_per_class,
        "sources": ds_stats,
        "train_boxes": {c: box_counts["train"][c] for c in CANONICAL_CLASSES},
        "val_boxes": {c: box_counts["val"][c] for c in CANONICAL_CLASSES},
        "test_boxes": {c: box_counts["test"][c] for c in CANONICAL_CLASSES},
    }
    (args.out_dir / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if args.zip:
        zip_path = shutil.make_archive(
            str(args.out_dir),
            "zip",
            root_dir=args.out_dir.parent,
            base_dir=args.out_dir.name,
        )
        print(f"\nZipped bundle ready -> {zip_path}")


if __name__ == "__main__":
    main()