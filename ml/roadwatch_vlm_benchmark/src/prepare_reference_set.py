"""Sample 10 objects per class (50 total) from sample_manifest.csv to create
human annotation templates for two independent annotators.
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

import numpy as np
import pandas as pd

from utils import load_config, setup_logging
from validate_sample import build_contact_sheet


def stratified_reference_sample(
    df: pd.DataFrame,
    target_classes: list[str],
    per_class: int,
    seed: int,
) -> pd.DataFrame:
    """Select `per_class` objects per class stratified across crop dimensions."""
    rng = random.Random(seed)
    selected_frames: list[pd.DataFrame] = []

    for class_name in target_classes:
        class_df = df[df["class_name"] == class_name].copy()
        if len(class_df) < per_class:
            raise ValueError(
                f"Cannot sample {per_class} reference objects for '{class_name}': "
                f"only {len(class_df)} available in manifest."
            )

        # Compute crop pixel area to stratify across small, medium, and large views
        class_df["_area"] = (class_df["crop_x2"] - class_df["crop_x1"]) * (
            class_df["crop_y2"] - class_df["crop_y1"]
        )
        # Shuffle deterministically first so area ties break reproducibly
        shuffled_indices = list(class_df.index)
        rng.shuffle(shuffled_indices)
        class_df = class_df.loc[shuffled_indices].sort_values("_area", kind="mergesort")

        # Split into up to 5 scale quantiles using integer index chunks (NumPy 2.x safe)
        num_strata = min(5, per_class)
        idx_chunks = np.array_split(np.arange(len(class_df)), num_strata)
        strata = [class_df.iloc[chunk] for chunk in idx_chunks if len(chunk) > 0]
        
        chosen_rows: list[pd.Series] = []
        while len(chosen_rows) < per_class and any(len(s) > 0 for s in strata):
            for idx, stratum in enumerate(strata):
                if len(chosen_rows) >= per_class:
                    break
                if len(stratum) > 0:
                    pick_pos = rng.randrange(len(stratum))
                    chosen_rows.append(stratum.iloc[pick_pos])
                    strata[idx] = stratum.drop(stratum.index[pick_pos])

        sampled_cls = pd.DataFrame(chosen_rows).drop(columns=["_area"])
        selected_frames.append(sampled_cls)

    result = pd.concat(selected_frames, ignore_index=True)
    return result.sort_values("object_id").reset_index(drop=True)


def run_prepare_reference_set(
    config_path: str | Path,
    per_class: int = 10,
    annotators: tuple[str, str] = ("annotator_1", "annotator_2"),
    overwrite: bool = False,
) -> None:
    """Generate human_labels.csv (100 rows: 50 x 2 annotators) and adjudicated_labels.csv."""
    logger = setup_logging()
    config = load_config(config_path)

    manifest_path = Path(config["paths"]["manifest_file"])
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Manifest not found at {manifest_path}. Run Milestone 1 first."
        )

    human_labels_path = Path(config["paths"]["human_labels"])
    adjudicated_path = Path(config["paths"]["adjudicated_labels"])
    ref_dir = human_labels_path.parent
    ref_dir.mkdir(parents=True, exist_ok=True)

    if (human_labels_path.exists() or adjudicated_path.exists()) and not overwrite:
        raise FileExistsError(
            f"Reference files already exist in {ref_dir}. "
            "Pass --overwrite to regenerate (will erase existing manual labels)."
        )

    df = pd.read_csv(manifest_path)
    target_classes: list[str] = config["target_classes"]
    # Offset base seed so reference selection is independent of initial sample order
    ref_seed = int(config["sampling"]["seed"]) + 101

    ref_df = stratified_reference_sample(
        df=df,
        target_classes=target_classes,
        per_class=per_class,
        seed=ref_seed,
    )

    # Save a contact sheet specifically for the 50 reference objects
    ref_contact_sheet = ref_dir / "reference_contact_sheet.jpg"
    build_contact_sheet(ref_df, ref_contact_sheet, cols=10)
    logger.info("Saved 50-object reference contact sheet to %s", ref_contact_sheet)

    # Build blinded, independently shuffled worksheets for each annotator
    rng = random.Random(ref_seed)
    annotator_blocks: list[pd.DataFrame] = []
    for annotator_id in annotators:
        order = list(range(len(ref_df)))
        rng.shuffle(order)
        shuffled = ref_df.iloc[order].copy()
        block = pd.DataFrame(
            {
                "object_id": shuffled["object_id"].values,
                "class_name": shuffled["class_name"].values,
                "crop_path": shuffled["crop_path"].values,
                "annotator_id": annotator_id,
                "severity": "",  # Fill with: low | medium | high | ungradable
                "notes": "",
            }
        )
        annotator_blocks.append(block)

    human_df = pd.concat(annotator_blocks, ignore_index=True)
    human_df.to_csv(human_labels_path, index=False)
    logger.info(
        "Generated %s (%d rows: %d objects x %d annotators)",
        human_labels_path,
        len(human_df),
        len(ref_df),
        len(annotators),
    )

    # Create the empty adjudicated_labels.csv template ready for disagreement resolution
    adjudicated_df = pd.DataFrame(
        {
            "object_id": ref_df["object_id"],
            "class_name": ref_df["class_name"],
            "crop_path": ref_df["crop_path"],
            "severity": "",  # Final agreed label: low | medium | high | ungradable
            "adjudication_notes": "",
        }
    )
    adjudicated_df.to_csv(adjudicated_path, index=False)
    logger.info("Generated %s (%d rows)", adjudicated_path, len(adjudicated_df))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate 50-object human reference labeling templates."
    )
    parser.add_argument(
        "--config",
        type=str,
        default="ml/roadwatch_vlm_benchmark/config.yaml",
        help="Path to config.yaml",
    )
    parser.add_argument(
        "--per-class",
        type=int,
        default=10,
        help="Number of objects per class for reference set (default: 10)",
    )
    parser.add_argument(
        "--annotators",
        nargs=2,
        default=["annotator_1", "annotator_2"],
        metavar=("ANNOTATOR_1", "ANNOTATOR_2"),
        help="Two annotator IDs (default: annotator_1 annotator_2)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing reference CSV files if present",
    )
    args = parser.parse_args()
    run_prepare_reference_set(
        config_path=args.config,
        per_class=args.per_class,
        annotators=(args.annotators[0], args.annotators[1]),
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()