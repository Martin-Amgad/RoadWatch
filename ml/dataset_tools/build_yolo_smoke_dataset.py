"""Build a small, balanced 7-class full-image YOLO dataset for team prototyping.

Reads ml/roadwatch_vlm_benchmark/config.yaml, excludes the 150 benchmark source
images, samples full images across all 7 canonical classes, remaps every YOLO
bounding box to canonical IDs (0..6), writes train/val splits + data.yaml,
and optionally zips the output folder for easy sharing.
"""

from __future__ import annotations

import argparse
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import yaml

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


def find_image(images_dir: Path, stem: str) -> Path | None:
    for ext in IMAGE_EXTS:
        cand = images_dir / f"{stem}{ext}"
        if cand.exists():
            return cand
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a small 7-class YOLO starter dataset.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("ml/roadwatch_vlm_benchmark/config.yaml"),
    )
    parser.add_argument(
        "--benchmark-manifest",
        type=Path,
        default=Path("ml/roadwatch_vlm_benchmark/data/benchmark_sample/sample_manifest.csv"),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("ml/data/yolo_starter_7class"),
    )
    parser.add_argument(
        "--images-per-class",
        type=int,
        default=250,
        help="Target full images containing each canonical class (~1,500-1,750 total).",
    )
    parser.add_argument("--val-ratio", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--zip", action="store_true", help="Also create a .zip archive to send to teammates.")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))

    # Exclude 150 benchmark source images so YOLO weights never leak benchmark frames
    excluded_images: set[str] = set()
    if args.benchmark_manifest.exists():
        bm = pd.read_csv(args.benchmark_manifest)
        if "image_path" in bm.columns:
            excluded_images = {Path(str(p)).resolve().as_posix() for p in bm["image_path"].dropna()}

    # Collect valid full-image records with remapped 0..6 YOLO lines
    records_by_class: dict[str, list[dict]] = defaultdict(list)
    seen_images: set[str] = set()

    for ds in cfg.get("datasets", []):
        ds_name = ds["name"]
        root = Path(ds["root"])
        yaml_path = root / ds["data_yaml"]
        images_dir = root / ds["images_dir"]
        labels_dir = root / ds["labels_dir"]
        mapping: dict[str, str] = ds.get("class_mapping", {})

        if not yaml_path.exists() or not labels_dir.exists() or not images_dir.exists():
            continue

        src_names = load_source_names(yaml_path)
        src_id_to_canonical_id: dict[int, int] = {}
        for src_id, src_label in src_names.items():
            canon = mapping.get(src_label)
            if canon in CLASS_TO_ID:
                src_id_to_canonical_id[src_id] = CLASS_TO_ID[canon]

        if not src_id_to_canonical_id:
            continue

        for lbl_file in sorted(labels_dir.glob("*.txt")):
            img_path = find_image(images_dir, lbl_file.stem)
            if img_path is None:
                continue

            resolved_img = img_path.resolve().as_posix()
            if resolved_img in excluded_images or resolved_img in seen_images:
                continue

            remapped_lines: list[str] = []
            present_classes: set[str] = set()
            for line in lbl_file.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                src_cls = int(float(parts[0]))
                if src_cls not in src_id_to_canonical_id:
                    continue
                new_cls = src_id_to_canonical_id[src_cls]
                remapped_lines.append(f"{new_cls} {' '.join(parts[1:5])}")
                present_classes.add(CANONICAL_CLASSES[new_cls])

            if not remapped_lines:
                continue

            seen_images.add(resolved_img)
            rec = {
                "uid": f"{ds_name}__{lbl_file.stem}",
                "img_path": img_path,
                "lines": remapped_lines,
                "classes": present_classes,
            }
            for cname in present_classes:
                records_by_class[cname].append(rec)

    # Sample up to --images-per-class per class (deduplicated across multi-label images)
    selected: dict[str, dict] = {}
    for cname in CANONICAL_CLASSES:
        pool = records_by_class[cname]
        rng.shuffle(pool)
        count = 0
        for rec in pool:
            if rec["uid"] in selected:
                count += 1
                if count >= args.images_per_class:
                    break
                continue
            selected[rec["uid"]] = rec
            count += 1
            if count >= args.images_per_class:
                break

    all_selected = list(selected.values())
    rng.shuffle(all_selected)
    val_cut = int(len(all_selected) * args.val_ratio)
    splits = {
        "val": all_selected[:val_cut],
        "train": all_selected[val_cut:],
    }

    if args.out_dir.exists():
        shutil.rmtree(args.out_dir)

    box_counts: dict[str, Counter] = {"train": Counter(), "val": Counter()}
    for split_name, items in splits.items():
        img_out = args.out_dir / split_name / "images"
        lbl_out = args.out_dir / split_name / "labels"
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)

        for rec in items:
            src_img: Path = rec["img_path"]
            dst_img = img_out / f"{rec['uid']}{src_img.suffix.lower()}"
            dst_lbl = lbl_out / f"{rec['uid']}.txt"
            shutil.copy2(src_img, dst_img)
            dst_lbl.write_text("\n".join(rec["lines"]) + "\n", encoding="utf-8")
            for ln in rec["lines"]:
                cls_id = int(ln.split()[0])
                box_counts[split_name][CANONICAL_CLASSES[cls_id]] += 1

    data_yaml = {
        "path": ".",
        "train": "train/images",
        "val": "val/images",
        "nc": len(CANONICAL_CLASSES),
        "names": {i: name for i, name in enumerate(CANONICAL_CLASSES)},
    }
    (args.out_dir / "data.yaml").write_text(yaml.safe_dump(data_yaml, sort_keys=False), encoding="utf-8")

    print(f"\n=== YOLO Starter Dataset Created -> {args.out_dir} ===")
    print(f"Train images: {len(splits['train'])} | Val images: {len(splits['val'])}")
    print("\n--- Bounding Box Counts per Class ---")
    for cname in CANONICAL_CLASSES:
        print(f"  {cname:<24} train={box_counts['train'][cname]:>5} | val={box_counts['val'][cname]:>4}")

    if args.zip:
        zip_path = shutil.make_archive(
            str(args.out_dir),
            "zip",
            root_dir=args.out_dir.parent,
            base_dir=args.out_dir.name,
        )
        print(f"\nZipped bundle ready to share -> {zip_path}")


if __name__ == "__main__":
    main()