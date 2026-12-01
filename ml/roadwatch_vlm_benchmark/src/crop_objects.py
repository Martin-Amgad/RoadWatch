"""Generate padded, aspect-ratio-preserving object crops from sample_manifest.csv."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from PIL import Image

from utils import load_config, setup_logging


def compute_padded_crop_box(
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    img_width: int,
    img_height: int,
    padding_fraction: float,
) -> tuple[int, int, int, int]:
    """Expand bounding box by padding_fraction on each side and clamp to image bounds."""
    box_w = x2 - x1
    box_h = y2 - y1

    pad_x = int(round(box_w * padding_fraction))
    pad_y = int(round(box_h * padding_fraction))

    crop_x1 = max(0, x1 - pad_x)
    crop_y1 = max(0, y1 - pad_y)
    crop_x2 = min(img_width, x2 + pad_x)
    crop_y2 = min(img_height, y2 + pad_y)

    if crop_x2 <= crop_x1 or crop_y2 <= crop_y1:
        raise ValueError(
            f"Invalid crop coordinates ({crop_x1}, {crop_y1}, {crop_x2}, {crop_y2}) "
            f"for image size ({img_width}, {img_height})"
        )

    return crop_x1, crop_y1, crop_x2, crop_y2


def run_crop_objects(config_path: str | Path) -> None:
    """Generate crops for every row in sample_manifest.csv and update the manifest."""
    logger = setup_logging()
    config = load_config(config_path)

    manifest_path = Path(config["paths"]["manifest_file"])
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Manifest not found at {manifest_path}. Run prepare_sample.py first."
        )

    crops_dir = Path(config["paths"]["crops_dir"])
    crops_dir.mkdir(parents=True, exist_ok=True)

    padding_fraction = float(config["sampling"]["crop_padding_fraction"])
    df = pd.read_csv(manifest_path)

    crop_paths: list[str] = []
    crop_x1_list: list[int] = []
    crop_y1_list: list[int] = []
    crop_x2_list: list[int] = []
    crop_y2_list: list[int] = []
    padding_list: list[float] = []

    logger.info(
        "Generating crops for %d objects (padding_fraction=%.2f)...",
        len(df),
        padding_fraction,
    )

    for row in df.itertuples(index=False):
        object_id = str(row.object_id)
        image_path = Path(str(row.image_path))

        if not image_path.exists():
            raise FileNotFoundError(f"Source image missing for {object_id}: {image_path}")

        with Image.open(image_path) as img:
            rgb_img = img.convert("RGB")
            img_w, img_h = rgb_img.size

            cx1, cy1, cx2, cy2 = compute_padded_crop_box(
                x1=int(row.bbox_x1),
                y1=int(row.bbox_y1),
                x2=int(row.bbox_x2),
                y2=int(row.bbox_y2),
                img_width=img_w,
                img_height=img_h,
                padding_fraction=padding_fraction,
            )

            # Native crop preserves exact aspect ratio without stretching
            cropped = rgb_img.crop((cx1, cy1, cx2, cy2))
            out_path = crops_dir / f"{object_id}.jpg"
            cropped.save(out_path, format="JPEG", quality=95, subsampling=0)

        crop_paths.append(str(out_path))
        crop_x1_list.append(cx1)
        crop_y1_list.append(cy1)
        crop_x2_list.append(cx2)
        crop_y2_list.append(cy2)
        padding_list.append(padding_fraction)

    df["crop_path"] = crop_paths
    df["crop_x1"] = crop_x1_list
    df["crop_y1"] = crop_y1_list
    df["crop_x2"] = crop_x2_list
    df["crop_y2"] = crop_y2_list
    df["crop_padding_fraction"] = padding_list

    df.to_csv(manifest_path, index=False)
    logger.info("Successfully generated %d crops and updated %s", len(df), manifest_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Crop benchmark objects with context padding.")
    parser.add_argument(
        "--config", type=str, default="config.yaml", help="Path to config.yaml"
    )
    args = parser.parse_args()
    run_crop_objects(args.config)


if __name__ == "__main__":
    main()