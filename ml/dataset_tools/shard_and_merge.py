"""Split unlabeled_crops_manifest.csv into N stratified shards and merge VLM outputs."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def split_manifest(manifest_path: Path, num_shards: int, out_dir: Path) -> None:
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    if num_shards < 2:
        raise ValueError("num_shards must be at least 2.")

    df = pd.read_csv(manifest_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Sort deterministically by class and source dataset so round-robin assignment
    # gives every teammate an identical class & country distribution.
    sort_cols = [c for c in ("class_name", "source_dataset", "object_id") if c in df.columns]
    df_sorted = df.sort_values(sort_cols).reset_index(drop=True)

    print(f"Splitting {len(df_sorted)} rows into {num_shards} stratified shards:")
    for shard_idx in range(num_shards):
        shard_df = df_sorted.iloc[shard_idx::num_shards].copy()
        shard_file = out_dir / f"manifest_shard_{shard_idx + 1}_of_{num_shards}.csv"
        shard_df.to_csv(shard_file, index=False)
        print(f"  -> {shard_file} ({len(shard_df)} rows)")


def merge_outputs(shard_dirs: list[Path], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    all_frames: list[pd.DataFrame] = []

    for sdir in shard_dirs:
        pred_file = sdir / "all_teacher_predictions.csv"
        if not pred_file.exists():
            raise FileNotFoundError(f"Missing {pred_file} in {sdir}")
        df = pd.read_csv(pred_file)
        df["shard_source"] = sdir.name
        all_frames.append(df)

    merged = pd.concat(all_frames, ignore_index=True)

    # Deduplicate by object_id in case any row was run twice, keeping status == "ok" first
    merged["_ok_rank"] = (merged["status"] == "ok").astype(int)
    merged = (
        merged.sort_values(["_ok_rank", "confidence"], ascending=[False, False])
        .drop_duplicates(subset=["object_id"], keep="first")
        .drop(columns=["_ok_rank"])
        .sort_values("object_id")
        .reset_index(drop=True)
    )

    all_out = out_dir / "all_teacher_predictions.csv"
    merged.to_csv(all_out, index=False)

    auto_mask = (
        (merged["status"] == "ok")
        & (~merged["needs_review"].astype(bool))
        & (merged["severity"].isin(["low", "medium", "high"]))
    )
    auto_df = merged[auto_mask].copy()
    review_df = merged[~auto_mask].copy()

    if "human_verified_severity" not in review_df.columns:
        review_df["human_verified_severity"] = ""
    if "human_notes" not in review_df.columns:
        review_df["human_notes"] = ""

    auto_out = out_dir / "auto_accepted_labels.csv"
    review_out = out_dir / "review_queue.csv"
    auto_df.to_csv(auto_out, index=False)
    review_df.to_csv(review_out, index=False)

    print("\n=== Merge Complete ===")
    print(f"Total unique objects:    {len(merged)} -> {all_out}")
    print(f"Auto-accepted training:  {len(auto_df)} -> {auto_out}")
    print(f"Human review queue:      {len(review_df)} -> {review_out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Shard manifests and merge VLM pre-label outputs.")
    sub = parser.add_subparsers(dest="command", required=True)

    split_p = sub.add_parser("split", help="Split manifest into N stratified shards.")
    split_p.add_argument("--manifest", type=Path, required=True)
    split_p.add_argument("--shards", type=int, default=3)
    split_p.add_argument("--out-dir", type=Path, default=Path("ml/data/shards"))

    merge_p = sub.add_parser("merge", help="Merge shard output folders into unified CSVs.")
    merge_p.add_argument("--dirs", type=Path, nargs="+", required=True)
    merge_p.add_argument("--out-dir", type=Path, default=Path("ml/data/prelabeled_severity"))

    args = parser.parse_args()
    if args.command == "split":
        split_manifest(args.manifest, args.shards, args.out_dir)
    elif args.command == "merge":
        merge_outputs(args.dirs, args.out_dir)


if __name__ == "__main__":
    main()