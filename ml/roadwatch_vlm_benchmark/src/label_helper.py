"""Interactive CLI helper to open each crop in Windows Photos and record severity labels."""

import argparse
import os
from pathlib import Path
import pandas as pd

LABEL_MAP = {
    "1": "low", "l": "low", "low": "low",
    "2": "medium", "m": "medium", "medium": "medium",
    "3": "high", "h": "high", "high": "high",
    "4": "ungradable", "u": "ungradable", "ungradable": "ungradable",
}

def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive human labeling helper.")
    parser.add_argument("--annotator", required=True, choices=["annotator_1", "annotator_2"])
    parser.add_argument(
        "--csv",
        default="ml/roadwatch_vlm_benchmark/data/reference/human_labels.csv",
    )
    args = parser.parse_args()

    csv_path = Path(args.csv)
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)

    mask = (df["annotator_id"] == args.annotator) & (df["severity"].str.strip() == "")
    pending_indices = df[mask].index.tolist()
    total = (df["annotator_id"] == args.annotator).sum()

    print(f"\n[{args.annotator}] {total - len(pending_indices)}/{total} done. {len(pending_indices)} remaining.")
    print("Controls: [1/l]=low, [2/m]=medium, [3/h]=high, [4/u]=ungradable, [r]=reopen image, [q]=quit\n")

    for idx in pending_indices:
        row = df.loc[idx]
        crop_path = Path(row["crop_path"])
        done_now = (
            (df["annotator_id"] == args.annotator) & (df["severity"].str.strip() != "")
        ).sum()

        print(f"--- [{done_now + 1}/{total}] {row['object_id']} | Class: {row['class_name']} ---")
        if crop_path.exists():
            os.startfile(crop_path.resolve())
        else:
            print(f"WARNING: File not found -> {crop_path}")

        while True:
            choice = input("Severity (1=low, 2=med, 3=high, 4=ungradable, r=reopen, q=quit): ").strip().lower()
            if choice == "q":
                print("Progress saved. Exiting.")
                return
            if choice == "r":
                if crop_path.exists():
                    os.startfile(crop_path.resolve())
                continue
            if choice in LABEL_MAP:
                severity = LABEL_MAP[choice]
                break
            print("Invalid input. Enter 1/2/3/4 (or l/m/h/u).")

        notes = input("Notes (optional, press Enter to skip): ").strip()
        df.at[idx, "severity"] = severity
        df.at[idx, "notes"] = notes

        df.to_csv(csv_path, index=False)
        print(f"Saved: {row['object_id']} -> {severity}\n")

    print(f"All {total} items for {args.annotator} are complete!")

if __name__ == "__main__":
    main()