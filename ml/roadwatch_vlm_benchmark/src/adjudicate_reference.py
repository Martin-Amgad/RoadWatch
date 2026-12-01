"""Helper to compute inter-annotator agreement and populate adjudicated_labels.csv."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from utils import load_config, setup_logging

ALLOWED_LABELS = {"low", "medium", "high", "ungradable"}


def run_adjudication_prep(config_path: str | Path) -> None:
    """Auto-populate unanimous rows into adjudicated_labels.csv and list disagreements."""
    logger = setup_logging()
    config = load_config(config_path)

    human_path = Path(config["paths"]["human_labels"])
    adj_path = Path(config["paths"]["adjudicated_labels"])

    if not human_path.exists():
        raise FileNotFoundError(f"Human labels file not found: {human_path}")

    df = pd.read_csv(human_path)
    df["severity"] = df["severity"].fillna("").astype(str).str.strip().str.lower()

    missing = df[df["severity"] == ""]
    if not missing.empty:
        raise ValueError(
            f"Found {len(missing)} blank severity cells in {human_path}. "
            "Both annotators must finish all 50 rows before adjudication."
        )

    invalid = df[~df["severity"].isin(ALLOWED_LABELS)]
    if not invalid.empty:
        bad_vals = invalid["severity"].unique().tolist()
        raise ValueError(f"Invalid severity values in {human_path}: {bad_vals}")

    annotators = df["annotator_id"].unique().tolist()
    if len(annotators) != 2:
        raise ValueError(f"Expected exactly 2 annotators in {human_path}, found: {annotators}")

    a1_df = df[df["annotator_id"] == annotators[0]].set_index("object_id")
    a2_df = df[df["annotator_id"] == annotators[1]].set_index("object_id")

    if set(a1_df.index) != set(a2_df.index):
        raise ValueError("Annotators do not have identical object_id sets.")

    adj_rows: list[dict[str, str]] = []
    disagreements: list[str] = []
    unanimous_count = 0

    for oid in sorted(a1_df.index):
        r1 = a1_df.loc[oid]
        r2 = a2_df.loc[oid]
        s1 = str(r1["severity"])
        s2 = str(r2["severity"])
        cls_name = str(r1["class_name"])
        crop_path = str(r1["crop_path"])

        if s1 == s2:
            unanimous_count += 1
            adj_rows.append(
                {
                    "object_id": str(oid),
                    "class_name": cls_name,
                    "crop_path": crop_path,
                    "severity": s1,
                    "adjudication_notes": f"Unanimous ({annotators[0]}={s1}, {annotators[1]}={s2})",
                }
            )
        else:
            n1 = str(r1.get("notes", "") or "")
            n2 = str(r2.get("notes", "") or "")
            adj_rows.append(
                {
                    "object_id": str(oid),
                    "class_name": cls_name,
                    "crop_path": crop_path,
                    "severity": "",
                    "adjudication_notes": (
                        f"DISAGREEMENT: {annotators[0]}={s1} ({n1}) | {annotators[1]}={s2} ({n2})"
                    ),
                }
            )
            disagreements.append(
                f"  - {oid} ({cls_name}): {annotators[0]}='{s1}' vs {annotators[1]}='{s2}' | crop={crop_path}"
            )

    pd.DataFrame(adj_rows).to_csv(adj_path, index=False)
    total = len(adj_rows)
    logger.info(
        "Unanimous agreement: %d/%d (%.1f%%). Wrote %s",
        unanimous_count,
        total,
        100.0 * unanimous_count / total if total else 0.0,
        adj_path,
    )
    if disagreements:
        logger.warning(
            "%d disagreements require manual resolution in %s:\n%s",
            len(disagreements),
            adj_path,
            "\n".join(disagreements),
        )
    else:
        logger.info("Zero disagreements! %s is ready for Milestone 4 evaluation.", adj_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare adjudicated_labels.csv from human_labels.csv.")
    parser.add_argument(
        "--config",
        type=str,
        default="ml/roadwatch_vlm_benchmark/config.yaml",
        help="Path to config.yaml",
    )
    args = parser.parse_args()
    run_adjudication_prep(args.config)


if __name__ == "__main__":
    main()