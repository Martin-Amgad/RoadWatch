"""Validate the prepared sample manifest and crops, and generate a visual contact sheet."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageOps

from utils import load_config, setup_logging, utc_now_iso

REQUIRED_COLUMNS = [
    "object_id",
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
    "crop_path",
    "crop_x1",
    "crop_y1",
    "crop_x2",
    "crop_y2",
    "crop_padding_fraction",
]


def build_contact_sheet(
    df: pd.DataFrame,
    output_path: Path,
    cols: int = 10,
    thumb_size: tuple[int, int] = (220, 220),
) -> None:
    """Create a labeled contact-sheet grid of all crops for manual visual inspection."""
    if df.empty:
        return

    label_bar_h = 26
    cell_w = thumb_size[0] + 12
    cell_h = thumb_size[1] + label_bar_h + 12
    rows = math.ceil(len(df) / cols)

    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), color=(24, 24, 28))
    draw = ImageDraw.Draw(sheet)

    for idx, row in enumerate(df.itertuples(index=False)):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w + 6
        y0 = r * cell_h + 6

        crop_path = Path(str(row.crop_path))
        if crop_path.exists():
            with Image.open(crop_path) as img:
                # ImageOps.contain preserves aspect ratio inside thumbnail bounds
                thumb = ImageOps.contain(img.convert("RGB"), thumb_size)
                offset_x = x0 + (thumb_size[0] - thumb.width) // 2
                offset_y = y0 + (thumb_size[1] - thumb.height) // 2
                sheet.paste(thumb, (offset_x, offset_y))

        draw.text(
            (x0, y0 + thumb_size[1] + 4),
            str(row.object_id),
            fill=(235, 235, 240),
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, format="JPEG", quality=90)


def run_validate_sample(config_path: str | Path) -> bool:
    """Run all integrity checks on sample_manifest.csv and generated crops."""
    logger = setup_logging()
    config = load_config(config_path)

    manifest_path = Path(config["paths"]["manifest_file"])
    report_path = Path(config["paths"]["validation_report"])
    contact_sheet_path = Path(config["paths"]["contact_sheet"])

    target_classes: list[str] = config["target_classes"]
    expected_per_class = int(config["sampling"]["objects_per_class"])
    expected_total = len(target_classes) * expected_per_class

    errors: list[str] = []
    warnings: list[str] = []

    if not manifest_path.exists():
        logger.error("Manifest file does not exist: %s", manifest_path)
        return False

    df = pd.read_csv(manifest_path)

    # 1. Check required columns
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing required manifest columns: {missing_cols}")

    # 2. Check unique object IDs
    if "object_id" in df.columns:
        duplicate_ids = df[df["object_id"].duplicated()]["object_id"].tolist()
        if duplicate_ids:
            errors.append(f"Duplicate object_ids detected: {duplicate_ids}")

    # 3. Check per-class object counts
    class_counts: dict[str, int] = {}
    if "class_name" in df.columns:
        counts_series = df["class_name"].value_counts()
        for cls in target_classes:
            cnt = int(counts_series.get(cls, 0))
            class_counts[cls] = cnt
            if cnt != expected_per_class:
                errors.append(
                    f"Class '{cls}' count mismatch: found {cnt}, expected {expected_per_class}"
                )

        unexpected_classes = set(df["class_name"].unique()) - set(target_classes)
        if unexpected_classes:
            errors.append(f"Unexpected classes found in manifest: {sorted(unexpected_classes)}")

    # 4. Validate boxes, original images, and generated crops
    valid_crops = 0
    if not missing_cols:
        for row in df.itertuples(index=False):
            oid = str(row.object_id)

            # Original image check
            orig_path = Path(str(row.image_path))
            if not orig_path.exists():
                errors.append(f"[{oid}] Original image missing: {orig_path}")
            else:
                try:
                    with Image.open(orig_path) as orig_img:
                        orig_img.verify()
                except Exception as exc:
                    errors.append(f"[{oid}] Original image unreadable ({orig_path}): {exc}")

            # Original bbox dimension check
            if int(row.bbox_x2) <= int(row.bbox_x1) or int(row.bbox_y2) <= int(row.bbox_y1):
                errors.append(
                    f"[{oid}] Invalid original bbox: ({row.bbox_x1}, {row.bbox_y1}, {row.bbox_x2}, {row.bbox_y2})"
                )

            # Crop bbox dimension check
            if int(row.crop_x2) <= int(row.crop_x1) or int(row.crop_y2) <= int(row.crop_y1):
                errors.append(
                    f"[{oid}] Invalid crop bbox: ({row.crop_x1}, {row.crop_y1}, {row.crop_x2}, {row.crop_y2})"
                )

            # Crop existence, filename match, and readability check
            crop_path = Path(str(row.crop_path))
            if crop_path.stem != oid:
                errors.append(
                    f"[{oid}] Crop filename mismatch: expected stem '{oid}', got '{crop_path.stem}'"
                )

            if not crop_path.exists():
                errors.append(f"[{oid}] Crop file missing: {crop_path}")
            else:
                try:
                    with Image.open(crop_path) as c_img:
                        c_img.verify()
                    with Image.open(crop_path) as c_img:
                        cw, ch = c_img.size
                        expected_cw = int(row.crop_x2) - int(row.crop_x1)
                        expected_ch = int(row.crop_y2) - int(row.crop_y1)
                        if (cw, ch) != (expected_cw, expected_ch):
                            errors.append(
                                f"[{oid}] Crop pixel size {(cw, ch)} != manifest crop box {(expected_cw, expected_ch)}"
                            )
                        else:
                            valid_crops += 1
                except Exception as exc:
                    errors.append(f"[{oid}] Crop image unreadable ({crop_path}): {exc}")

    passed = len(errors) == 0

    # Generate contact sheet if crops exist
    if not missing_cols and valid_crops > 0:
        build_contact_sheet(df, contact_sheet_path)
        logger.info("Saved visual contact sheet to %s", contact_sheet_path)

    # Write validation summary report
    report_lines = [
        "# RoadWatch Benchmark Sample Validation Report",
        "",
        f"- **Timestamp (UTC):** {utc_now_iso()}",
        f"- **Status:** {'PASSED' if passed else 'FAILED'}",
        f"- **Manifest Path:** `{manifest_path}`",
        f"- **Total Objects:** {len(df)} (Expected: {expected_total})",
        f"- **Valid Verified Crops:** {valid_crops}",
        f"- **Contact Sheet:** `{contact_sheet_path}`",
        "",
        "## Per-Class Counts",
        "",
        "| Class Name | Selected | Expected |",
        "| --- | ---: | ---: |",
    ]
    for cls in target_classes:
        report_lines.append(f"| `{cls}` | {class_counts.get(cls, 0)} | {expected_per_class} |")

    report_lines.extend(["", "## Validation Errors", ""])
    if errors:
        for err in errors:
            report_lines.append(f"- {err}")
    else:
        report_lines.append("- None")

    if warnings:
        report_lines.extend(["", "## Warnings", ""])
        for warn in warnings:
            report_lines.append(f"- {warn}")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    logger.info("Wrote validation report to %s", report_path)

    if passed:
        logger.info("VALIDATION PASSED: All %d objects and crops verified.", len(df))
    else:
        logger.error("VALIDATION FAILED with %d error(s). Do NOT run VLM benchmark.", len(errors))
        for err in errors:
            logger.error("  - %s", err)

    return passed


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate benchmark sample and crops.")
    parser.add_argument(
        "--config", type=str, default="config.yaml", help="Path to config.yaml"
    )
    args = parser.parse_args()
    success = run_validate_sample(args.config)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()