"""Merge auto-accepted VLM labels and human-verified review queue items into train/val splits.

Steps:
1. Load auto_accepted_labels.csv (teacher VLM predictions with confidence >= threshold).
2. Load review_queue.csv and keep only rows with valid human_verified_severity
   in {"low", "medium", "high"}.
3. Drop ungradable rows, deduplicate by object_id (human review overrides VLM),
   and verify that crop_path exists on disk.
4. Print a full (class_name x severity) audit matrix and flag minority cells.
5. Perform a grouped, stratified train/val split (grouped by source image_path when
   available so multiple crops from the same street frame never leak across train/val).
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("roadwatch.dataset_builder")

VALID_SEVERITIES = ("low", "medium", "high")
SEVERITY_TO_ID = {"low": 0, "medium": 1, "high": 2}

CANONICAL_CLASSES = [
    "longitudinal_crack",
    "transverse_crack",
    "alligator_crack",
    "pothole",
    "trash_pile",
    "drainage_issues",
    "damaged_infrastructure",
]
CLASS_TO_ID = {name: idx for idx, name in enumerate(CANONICAL_CLASSES)}


def load_auto_accepted(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Auto-accepted CSV not found: {path}")

    df = pd.read_csv(path, keep_default_na=False)
    df["final_severity"] = df["severity"].astype(str).str.strip().str.lower()
    df["label_source"] = "vlm_auto"
    df = df[df["final_severity"].isin(VALID_SEVERITIES)].copy()
    logger.info("Loaded %d valid rows from %s", len(df), path)
    return df


def load_human_verified(path: Path) -> tuple[pd.DataFrame, int, int]:
    if not path.exists():
        logger.warning("Review queue CSV not found at %s; proceeding with auto-accepted only.", path)
        return pd.DataFrame(), 0, 0

    df = pd.read_csv(path, keep_default_na=False)
    if "human_verified_severity" not in df.columns:
        logger.warning("No 'human_verified_severity' column in %s; skipping review items.", path)
        return pd.DataFrame(), len(df), 0

    raw_human = df["human_verified_severity"].astype(str).str.strip().str.lower()
    unreviewed_count = int((raw_human == "").sum())
    ungradable_count = int((raw_human == "ungradable").sum())

    valid_mask = raw_human.isin(VALID_SEVERITIES)
    verified_df = df[valid_mask].copy()
    verified_df["final_severity"] = raw_human[valid_mask]
    verified_df["label_source"] = "human_verified"

    logger.info(
        "Review queue (%s): %d verified (low/medium/high), %d dropped as ungradable, %d still unreviewed",
        path,
        len(verified_df),
        ungradable_count,
        unreviewed_count,
    )
    return verified_df, unreviewed_count, ungradable_count


def attach_source_image_metadata(
    df: pd.DataFrame,
    source_manifest_path: Path | None,
) -> pd.DataFrame:
    """Attach source image_path and source_dataset from unlabeled_crops_manifest.csv if available."""
    if source_manifest_path is None or not source_manifest_path.exists():
        df["image_path"] = df["crop_path"]
        df["source_dataset"] = "unknown"
        return df

    manifest = pd.read_csv(source_manifest_path, keep_default_na=False)
    merge_cols = ["object_id"]
    for col in ("image_path", "source_dataset"):
        if col in manifest.columns and col not in df.columns:
            merge_cols.append(col)

    if len(merge_cols) > 1:
        df = df.merge(manifest[merge_cols].drop_duplicates("object_id"), on="object_id", how="left")

    if "image_path" not in df.columns:
        df["image_path"] = df["crop_path"]
    else:
        df["image_path"] = df["image_path"].replace("", np.nan).fillna(df["crop_path"])

    if "source_dataset" not in df.columns:
        df["source_dataset"] = "unknown"
    else:
        df["source_dataset"] = df["source_dataset"].replace("", "unknown")

    return df


def print_balance_audit(df: pd.DataFrame, min_cell_warning: int = 50) -> None:
    """Print a detailed per-class x severity distribution matrix and flag sparse buckets."""
    pivot = (
        pd.crosstab(df["class_name"], df["final_severity"])
        .reindex(index=CANONICAL_CLASSES, columns=list(VALID_SEVERITIES), fill_value=0)
    )
    pivot["TOTAL"] = pivot.sum(axis=1)

    print("\n=== Final Training Pool: (Class x Severity) Matrix ===")
    print(pivot.to_string())
    print("-" * 62)
    totals_by_sev = pivot[list(VALID_SEVERITIES)].sum()
    print(
        f"Overall severity totals -> "
        f"low: {totals_by_sev['low']} | "
        f"medium: {totals_by_sev['medium']} | "
        f"high: {totals_by_sev['high']} | "
        f"ALL: {len(df)}"
    )

    source_counts = df["label_source"].value_counts().to_dict()
    print(f"Label provenance        -> {source_counts}")

    warnings: list[str] = []
    for cls_name in CANONICAL_CLASSES:
        for sev in VALID_SEVERITIES:
            cnt = int(pivot.loc[cls_name, sev])
            if cnt < min_cell_warning:
                warnings.append(f"  - {cls_name} / {sev}: only {cnt} samples (< {min_cell_warning})")

    if warnings:
        print(f"\n[!] Minority Bucket Warnings (< {min_cell_warning} samples):")
        for w in warnings:
            print(w)
    else:
        print(f"\n[OK] All 21 (class x severity) buckets have >= {min_cell_warning} samples.")
    print()


def build_stratified_splits(
    df: pd.DataFrame,
    val_ratio: float,
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create stratified train/val splits grouped by source image_path to prevent leakage."""
    df = df.reset_index(drop=True)
    strata = df["class_name"].astype(str) + "__" + df["final_severity"].astype(str)
    groups = df["image_path"].astype(str)

    n_splits = max(2, int(round(1.0 / val_ratio)))
    unique_groups = groups.nunique()

    if unique_groups >= n_splits:
        splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        train_idx, val_idx = next(splitter.split(df, strata, groups))
    else:
        logger.warning("Too few unique source images for StratifiedGroupKFold; falling back to StratifiedKFold.")
        splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        train_idx, val_idx = next(splitter.split(df, strata))

    train_df = df.iloc[train_idx].copy().reset_index(drop=True)
    val_df = df.iloc[val_idx].copy().reset_index(drop=True)

    # Verify zero source-image overlap
    overlap = set(train_df["image_path"]).intersection(set(val_df["image_path"]))
    logger.info(
        "Split complete -> train: %d rows | val: %d rows | source-image leakage overlap: %d",
        len(train_df),
        len(val_df),
        len(overlap),
    )
    return train_df, val_df


def run_build(
    auto_csv: Path,
    review_csv: Path,
    source_manifest: Path | None,
    output_dir: Path,
    val_ratio: float,
    seed: int,
    min_cell_warning: int,
) -> None:
    auto_df = load_auto_accepted(auto_csv)
    verified_df, unreviewed_cnt, ungradable_cnt = load_human_verified(review_csv)

    if unreviewed_cnt > 0:
        logger.warning(
            "%d rows in %s still have blank human_verified_severity and were excluded.",
            unreviewed_cnt,
            review_csv,
        )

    combined = pd.concat([auto_df, verified_df], ignore_index=True)

    # Deduplicate by object_id: human_verified wins over vlm_auto
    combined["_src_priority"] = (combined["label_source"] == "human_verified").astype(int)
    combined = (
        combined.sort_values("_src_priority", ascending=False)
        .drop_duplicates(subset=["object_id"], keep="first")
        .drop(columns=["_src_priority"])
    )

    # Filter to locked 7 canonical classes
    before_cls = len(combined)
    combined = combined[combined["class_name"].isin(CLASS_TO_ID)].copy()
    if len(combined) < before_cls:
        logger.warning("Dropped %d rows outside canonical 7 classes.", before_cls - len(combined))

    # Verify crop file exists on disk
    exists_mask = combined["crop_path"].apply(lambda p: Path(str(p)).exists())
    missing_files = int((~exists_mask).sum())
    if missing_files > 0:
        logger.warning("Dropped %d rows whose crop_path does not exist on disk.", missing_files)
    combined = combined[exists_mask].copy()

    if combined.empty:
        raise RuntimeError("No valid training rows remain after filtering.")

    combined = attach_source_image_metadata(combined, source_manifest)
    combined["class_id"] = combined["class_name"].map(CLASS_TO_ID).astype(int)
    combined["severity_id"] = combined["final_severity"].map(SEVERITY_TO_ID).astype(int)

    keep_cols = [
        "object_id",
        "class_id",
        "class_name",
        "severity_id",
        "final_severity",
        "label_source",
        "confidence",
        "crop_path",
        "image_path",
        "source_dataset",
    ]
    for col in keep_cols:
        if col not in combined.columns:
            combined[col] = ""
    combined = combined[keep_cols].sort_values("object_id").reset_index(drop=True)

    print_balance_audit(combined, min_cell_warning=min_cell_warning)

    train_df, val_df = build_stratified_splits(combined, val_ratio=val_ratio, seed=seed)

    output_dir.mkdir(parents=True, exist_ok=True)
    full_out = output_dir / "dataset_merged.csv"
    train_out = output_dir / "train.csv"
    val_out = output_dir / "val.csv"

    combined.to_csv(full_out, index=False)
    train_df.to_csv(train_out, index=False)
    val_df.to_csv(val_out, index=False)

    logger.info("Saved merged dataset -> %s", full_out)
    logger.info("Saved train split    -> %s (%d rows)", train_out, len(train_df))
    logger.info("Saved val split      -> %s (%d rows)", val_out, len(val_df))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Merge VLM auto-accepted labels with human-verified review items and build train/val splits."
    )
    parser.add_argument(
        "--auto-csv",
        type=Path,
        default=Path("ml/data/prelabeled_severity/auto_accepted_labels.csv"),
        help="Path to auto_accepted_labels.csv.",
    )
    parser.add_argument(
        "--review-csv",
        type=Path,
        default=Path("ml/data/prelabeled_severity/review_queue.csv"),
        help="Path to review_queue.csv with human_verified_severity.",
    )
    parser.add_argument(
        "--source-manifest",
        type=Path,
        default=Path("ml/data/unlabeled_pool/unlabeled_crops_manifest.csv"),
        help="Optional manifest to join original image_path for leakage-free grouped splitting.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("ml/data/severity_dataset"),
        help="Directory to write dataset_merged.csv, train.csv, and val.csv.",
    )
    parser.add_argument(
        "--val-ratio",
        type=float,
        default=0.20,
        help="Validation fraction (default: 0.20 -> 80/20 split).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument(
        "--min-cell-warning",
        type=int,
        default=50,
        help="Warn if any (class_name, severity) bucket has fewer than this count.",
    )
    args = parser.parse_args()

    run_build(
        auto_csv=args.auto_csv,
        review_csv=args.review_csv,
        source_manifest=args.source_manifest,
        output_dir=args.output_dir,
        val_ratio=args.val_ratio,
        seed=args.seed,
        min_cell_warning=args.min_cell_warning,
    )


if __name__ == "__main__":
    main()