"""Extract context-padded defect crops across configured datasets for VLM pre-labeling.

Reuses dataset definitions and class mappings from ml/roadwatch_vlm_benchmark/config.yaml,
excludes all source images present in the 150-object benchmark manifest to prevent leakage,
deduplicates exact images (SHA-256) and Roboflow (.rf.) augmented copies, scans all
available splits (train/valid/val/test), filters out crops smaller than 32x32px, and
writes unlabeled_crops_manifest.csv.
"""

from __future__ import annotations

import argparse
import hashlib
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from PIL import Image

BENCHMARK_SRC = Path(__file__).resolve().parents[1] / "roadwatch_vlm_benchmark" / "src"
sys.path.insert(0, str(BENCHMARK_SRC))

from crop_objects import compute_padded_crop_box  # noqa: E402
from prepare_sample import (  # noqa: E402
    CandidateObject,
    collect_dataset_candidates,
    stratified_diverse_sample,
)
from utils import load_config, setup_logging  # noqa: E402


def file_sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_sequence_group(ds_name: str, image_path: str) -> str:
    """Group Roboflow augmented variants (.rf.<hash>) and burst frame sequences."""
    stem = Path(image_path).stem
    base = re.split(r"\.rf\.", stem, maxsplit=1)[0]
    base = re.sub(
        r"([_-](?:frame|img|seq|clip|aug|rot))?[_-]?\d+$", "", base, flags=re.IGNORECASE
    )
    return f"{ds_name}::{base or stem}"


def load_benchmark_excluded_images(manifest_path: Path) -> set[str]:
    """Return normalized source image paths from sample_manifest.csv to prevent leakage."""
    if not manifest_path.exists():
        return set()
    df = pd.read_csv(manifest_path)
    if "image_path" not in df.columns:
        return set()
    return {
        str(Path(p).resolve()).lower()
        for p in df["image_path"].dropna().astype(str)
    }


def expand_dataset_splits(ds_cfg: dict) -> list[dict]:
    """Expand train/images configs to also include sibling valid/, val/, and test/ splits."""
    root = Path(ds_cfg["root"])
    img_rel = Path(ds_cfg.get("images_dir", "images"))
    if img_rel.parts and img_rel.parts[0] in ("train", "valid", "val", "test"):
        configs = []
        for split in ("train", "valid", "val", "test"):
            if (root / split / "images").exists() and (root / split / "labels").exists():
                sub = dict(ds_cfg)
                sub["images_dir"] = f"{split}/images"
                sub["labels_dir"] = f"{split}/labels"
                configs.append(sub)
        if configs:
            return configs
    return [ds_cfg]


def _print_dry_run_summary(
    target_classes: list[str],
    eligible_by_class: dict[str, list[CandidateObject]],
    selected_by_class: dict[str, list[CandidateObject]],
    excluded_benchmark_hits: int,
    excluded_small_hits: int,
    excluded_dup_hits: int,
    min_crop_px: int,
) -> None:
    """Print per-class and per-dataset counts without writing any files."""
    print("\n=== DRY RUN SUMMARY (No files written) ===")
    print(f"Excluded benchmark-leakage objects: {excluded_benchmark_hits}")
    print(f"Excluded exact/group duplicates:    {excluded_dup_hits}")
    print(f"Excluded <{min_crop_px}x{min_crop_px}px boxes:       {excluded_small_hits}")

    print("\n--- Per-Class Counts ---")
    total_eligible = 0
    total_selected = 0
    for cls_name in target_classes:
        elig = len(eligible_by_class.get(cls_name, []))
        sel = len(selected_by_class.get(cls_name, []))
        total_eligible += elig
        total_selected += sel
        print(f"  {cls_name:<24} eligible: {elig:>6} | would_extract: {sel:>6}")
    print(f"  {'TOTAL':<24} eligible: {total_eligible:>6} | would_extract: {total_selected:>6}")

    print("\n--- Per-Dataset Breakdown (Selected) ---")
    ds_class_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for cls_name, items in selected_by_class.items():
        for obj in items:
            ds_class_counts[obj.source_dataset][cls_name] += 1

    for ds_name in sorted(ds_class_counts):
        breakdown = ", ".join(
            f"{c}={ds_class_counts[ds_name][c]}"
            for c in target_classes
            if ds_class_counts[ds_name][c] > 0
        )
        ds_total = sum(ds_class_counts[ds_name].values())
        print(f"  {ds_name:<35} total={ds_total:>5} ({breakdown})")
    print()


def build_unlabeled_crops(
    config_path: Path,
    output_dir: Path,
    max_per_class: int | None,
    min_crop_px: int,
    padding_fraction: float | None,
    seed: int,
    only_datasets: list[str] | None = None,
    max_per_group: int = 2,
    dry_run: bool = False,
) -> Path | None:
    logger = setup_logging()
    config = load_config(config_path)

    target_classes: list[str] = config["target_classes"]
    target_set = set(target_classes)
    valid_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

    pad_frac = (
        padding_fraction
        if padding_fraction is not None
        else float(config["sampling"]["crop_padding_fraction"])
    )

    benchmark_manifest = Path(config["paths"]["manifest_file"])
    excluded_images = load_benchmark_excluded_images(benchmark_manifest)
    logger.info(
        "Loaded %d unique benchmark source images to exclude from %s",
        len(excluded_images),
        benchmark_manifest,
    )

    combined_candidates: dict[str, list[CandidateObject]] = defaultdict(list)
    excluded_benchmark_hits = 0
    excluded_small_hits = 0
    excluded_dup_hits = 0

    allowed_ds = set(only_datasets) if only_datasets else None
    seen_hashes: dict[str, str] = {}
    group_counts: Counter[str] = Counter()

    for ds_cfg in config["datasets"]:
        if allowed_ds is not None and ds_cfg["name"] not in allowed_ds:
            continue

        for split_cfg in expand_dataset_splits(ds_cfg):
            ds_candidates = collect_dataset_candidates(
                ds_cfg=split_cfg,
                target_classes=target_set,
                valid_extensions=valid_extensions,
                logger=logger,
            )
            for cls_name, items in ds_candidates.items():
                for obj in items:
                    norm_img = str(Path(obj.image_path).resolve()).lower()
                    if norm_img in excluded_images:
                        excluded_benchmark_hits += 1
                        continue
                    if (obj.bbox_x2 - obj.bbox_x1) < min_crop_px or (
                        obj.bbox_y2 - obj.bbox_y1
                    ) < min_crop_px:
                        excluded_small_hits += 1
                        continue

                    if norm_img not in seen_hashes:
                        seen_hashes[norm_img] = file_sha256(obj.image_path)
                    digest = seen_hashes[norm_img]
                    dedup_key = f"{digest}:{obj.label_line_index}"
                    if dedup_key in seen_hashes:
                        excluded_dup_hits += 1
                        continue
                    seen_hashes[dedup_key] = "1"

                    seq_group = f"{cls_name}::{extract_sequence_group(obj.source_dataset, obj.image_path)}"
                    if max_per_group > 0 and group_counts[seq_group] >= max_per_group:
                        excluded_dup_hits += 1
                        continue
                    group_counts[seq_group] += 1

                    combined_candidates[cls_name].append(obj)

    rng = random.Random(seed)
    selected_by_class: dict[str, list[CandidateObject]] = {}

    for cls_name in target_classes:
        pool = combined_candidates.get(cls_name, [])
        if max_per_class is not None and len(pool) > max_per_class:
            chosen = stratified_diverse_sample(
                candidates=pool,
                target_count=max_per_class,
                max_per_image=3,
                rng=rng,
            )
        else:
            chosen = list(pool)
        chosen.sort(key=lambda c: (c.source_dataset, c.image_path, c.label_line_index))
        selected_by_class[cls_name] = chosen
        logger.info(
            "Class '%s': %d eligible non-benchmark objects -> %d selected",
            cls_name,
            len(pool),
            len(chosen),
        )

    if dry_run:
        _print_dry_run_summary(
            target_classes=target_classes,
            eligible_by_class=combined_candidates,
            selected_by_class=selected_by_class,
            excluded_benchmark_hits=excluded_benchmark_hits,
            excluded_small_hits=excluded_small_hits,
            excluded_dup_hits=excluded_dup_hits,
            min_crop_px=min_crop_px,
        )
        return None

    crops_dir = output_dir / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)
    manifest_out = output_dir / "unlabeled_crops_manifest.csv"

    records: list[dict[str, object]] = []
    for cls_name in target_classes:
        for idx, obj in enumerate(selected_by_class[cls_name], start=1):
            object_id = f"train_{cls_name}_{idx:05d}"
            img_path = Path(obj.image_path)
            if not img_path.exists():
                continue

            with Image.open(img_path) as img:
                rgb_img = img.convert("RGB")
                img_w, img_h = rgb_img.size
                cx1, cy1, cx2, cy2 = compute_padded_crop_box(
                    x1=obj.bbox_x1,
                    y1=obj.bbox_y1,
                    x2=obj.bbox_x2,
                    y2=obj.bbox_y2,
                    img_width=img_w,
                    img_height=img_h,
                    padding_fraction=pad_frac,
                )
                if (cx2 - cx1) < min_crop_px or (cy2 - cy1) < min_crop_px:
                    continue

                crop_out = crops_dir / f"{object_id}.jpg"
                rgb_img.crop((cx1, cy1, cx2, cy2)).save(
                    crop_out, format="JPEG", quality=95, subsampling=0
                )

            records.append(
                {
                    "object_id": object_id,
                    "source_dataset": obj.source_dataset,
                    "class_name": cls_name,
                    "crop_path": str(crop_out),
                    "image_path": obj.image_path,
                    "bbox_x1": obj.bbox_x1,
                    "bbox_y1": obj.bbox_y1,
                    "bbox_x2": obj.bbox_x2,
                    "bbox_y2": obj.bbox_y2,
                    "crop_padding_fraction": pad_frac,
                }
            )

    out_df = pd.DataFrame(records)
    out_df.to_csv(manifest_out, index=False)
    logger.info("Saved %d total crops and manifest to %s", len(out_df), manifest_out)
    return manifest_out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build leak-free unlabeled_crops_manifest.csv for VLM teacher pre-labeling."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("ml/roadwatch_vlm_benchmark/config.yaml"),
        help="Path to benchmark config.yaml containing dataset mappings.",
    )
    parser.add_argument(
        "--only-datasets",
        nargs="*",
        default=None,
        help="Optional list of dataset names in config.yaml to crop exclusively.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("ml/data/unlabeled_pool_new"),
        help="Directory to write crops/ and unlabeled_crops_manifest.csv.",
    )
    parser.add_argument(
        "--max-per-class",
        type=int,
        default=1000,
        help="Cap per target class using area-stratified sampling (pass 0 for all).",
    )
    parser.add_argument(
        "--max-per-group",
        type=int,
        default=2,
        help="Max crops per sequence / Roboflow .rf. augmentation group (default: 2; 0 to disable).",
    )
    parser.add_argument(
        "--min-crop-px",
        type=int,
        default=32,
        help="Minimum crop width and height in pixels (default: 32).",
    )
    parser.add_argument(
        "--padding-fraction",
        type=float,
        default=None,
        help="Optional override for crop_padding_fraction from config.yaml.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan datasets and print per-class / per-dataset counts without writing any files.",
    )
    args = parser.parse_args()

    cap = None if args.max_per_class <= 0 else args.max_per_class
    build_unlabeled_crops(
        config_path=args.config,
        output_dir=args.output_dir,
        max_per_class=cap,
        min_crop_px=args.min_crop_px,
        padding_fraction=args.padding_fraction,
        seed=args.seed,
        only_datasets=args.only_datasets,
        max_per_group=args.max_per_group,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()