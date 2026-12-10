"""Evaluate the trained RoadWatch PyTorch/timm severity classifier on the 150-object gold benchmark.

Reads:
- Checkpoint: ml/severity/runs/severity_convnext_tiny_v2/best_severity_model.pt
- Benchmark manifest & gold labels from ml/vlm/benchmark/
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from torchvision import transforms

from train_severity_classifier import CANONICAL_CLASSES, SEVERITY_NAMES, SeverityClassifier

CLASS_TO_ID = {name: idx for idx, name in enumerate(CANONICAL_CLASSES)}
SEV_TO_ID = {name: idx for idx, name in enumerate(SEVERITY_NAMES)}


def resolve_gold_dataframe(benchmark_dir: Path, gold_csv: Path | None = None) -> pd.DataFrame:
    """Merge sample_manifest.csv with adjudicated gold severity labels."""
    manifest_candidates = list(benchmark_dir.rglob("sample_manifest.csv"))
    if not manifest_candidates:
        raise FileNotFoundError(f"Could not find sample_manifest.csv under {benchmark_dir}")
    manifest_path = manifest_candidates[0]
    df = pd.read_csv(manifest_path)

    sev_candidates = [
        "gold_severity",
        "adjudicated_severity",
        "final_severity",
        "human_severity",
        "severity",
    ]

    if gold_csv is not None:
        gold_path = gold_csv
    else:
        default_gold = benchmark_dir / "data" / "reference" / "adjudicated_labels.csv"
        gold_path = default_gold if default_gold.exists() else None
        if gold_path is None:
            for p in sorted(benchmark_dir.rglob("*.csv")):
                if p == manifest_path:
                    continue
                cols = pd.read_csv(p, nrows=1).columns.tolist()
                if "object_id" in cols and any(c in cols for c in sev_candidates):
                    if any(k in p.name.lower() for k in ("gold", "adjudicat", "human", "ground")):
                        gold_path = p
                        break
                    if gold_path is None:
                        gold_path = p

    if gold_path is not None and gold_path.exists():
        gold_df = pd.read_csv(gold_path)
        overlap = [c for c in gold_df.columns if c in df.columns and c != "object_id"]
        df = df.merge(gold_df.drop(columns=overlap), on="object_id", how="inner")

    sev_col = next((c for c in sev_candidates if c in df.columns), None)
    if sev_col is None:
        raise ValueError(
            f"Could not locate gold severity column in {df.columns.tolist()}. "
            f"Pass --gold-csv <path_to_gold_labels.csv> explicitly."
        )

    cls_col = next((c for c in ["class_name", "canonical_class", "label"] if c in df.columns), None)
    if cls_col is None:
        raise ValueError(f"Could not locate damage class column in {df.columns.tolist()}")

    crop_col = next((c for c in ["crop_path", "cropped_image_path", "image_path"] if c in df.columns), None)
    if crop_col is None:
        raise ValueError(f"Could not locate image/crop path column in {df.columns.tolist()}")

    df["norm_severity"] = df[sev_col].astype(str).str.strip().str.lower()
    df["norm_class"] = df[cls_col].astype(str).str.strip().str.lower()
    df["norm_path"] = df[crop_col].astype(str).str.strip()

    valid = df[
        df["norm_severity"].isin(SEV_TO_ID) & df["norm_class"].isin(CLASS_TO_ID)
    ].copy()
    return valid.reset_index(drop=True)


@torch.no_grad()
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate trained severity classifier on 150-object gold set."
    )
    parser.add_argument(
        "--checkpoint",
        type=Path,
        default=Path(
            "ml/severity/runs/severity_convnext_tiny_v2/best_severity_model.pt"
        ),
    )
    parser.add_argument(
        "--benchmark-dir",
        type=Path,
        default=Path("ml/vlm/benchmark"),
    )
    parser.add_argument(
        "--gold-csv",
        type=Path,
        default=Path("ml/vlm/benchmark/data/reference/adjudicated_labels.csv"),
    )
    parser.add_argument(
        "--out-csv",
        type=Path,
        default=Path("ml/severity/runs/severity_convnext_tiny_v2/gold_benchmark_predictions.csv"),
    )
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() and not args.cpu else "cpu")
    ckpt = torch.load(args.checkpoint, map_location=device, weights_only=True)

    model = SeverityClassifier(
        backbone_name=ckpt["backbone"],
        num_severities=len(SEVERITY_NAMES),
        num_damage_classes=len(CANONICAL_CLASSES),
        use_class_conditioning=ckpt.get("use_class_conditioning", True),
        pretrained=False,
    ).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    img_size = int(ckpt.get("img_size", 224))
    tf = transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
        ]
    )

    df = resolve_gold_dataframe(args.benchmark_dir, args.gold_csv)
    if len(df) == 0:
        raise RuntimeError("No valid gold-labeled rows found to evaluate.")

    y_true: list[int] = []
    y_pred: list[int] = []
    probs_list: list[np.ndarray] = []
    kept_rows: list[int] = []

    for idx, row in df.iterrows():
        img_path = Path(row["norm_path"])
        if not img_path.exists():
            alt = args.benchmark_dir / row["norm_path"]
            if alt.exists():
                img_path = alt
            else:
                continue

        with Image.open(img_path) as img:
            tensor = tf(img.convert("RGB")).unsqueeze(0).to(device)
        cls_tensor = torch.tensor([CLASS_TO_ID[row["norm_class"]]], dtype=torch.long, device=device)

        logits = model(tensor, cls_tensor)
        probs = torch.softmax(logits, dim=1).squeeze(0).cpu().numpy()
        pred_id = int(probs.argmax())

        y_true.append(SEV_TO_ID[row["norm_severity"]])
        y_pred.append(pred_id)
        probs_list.append(probs)
        kept_rows.append(idx)

    eval_df = df.iloc[kept_rows].copy().reset_index(drop=True)
    y_true_arr = np.array(y_true)
    y_pred_arr = np.array(y_pred)
    probs_arr = np.vstack(probs_list)

    acc = float((y_true_arr == y_pred_arr).mean())
    macro_f1 = float(f1_score(y_true_arr, y_pred_arr, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true_arr, y_pred_arr, average="weighted", zero_division=0))
    cm = confusion_matrix(y_true_arr, y_pred_arr, labels=[0, 1, 2])

    print(f"\n=== Gold Benchmark Evaluation ({len(eval_df)} objects | {ckpt['backbone']}) ===")
    print(f"Accuracy: {acc*100:.2f}% | Macro-F1: {macro_f1:.4f} | Weighted-F1: {weighted_f1:.4f}\n")
    print(
        classification_report(
            y_true_arr,
            y_pred_arr,
            labels=[0, 1, 2],
            target_names=SEVERITY_NAMES,
            digits=4,
            zero_division=0,
        )
    )
    print("--- Gold Confusion Matrix ---")
    print(
        pd.DataFrame(
            cm,
            index=[f"gold_{s}" for s in SEVERITY_NAMES],
            columns=[f"pred_{s}" for s in SEVERITY_NAMES],
        ).to_string()
    )

    eval_df["student_pred_severity"] = [SEVERITY_NAMES[i] for i in y_pred_arr]
    eval_df["prob_low"] = probs_arr[:, 0]
    eval_df["prob_medium"] = probs_arr[:, 1]
    eval_df["prob_high"] = probs_arr[:, 2]
    eval_df["correct"] = y_true_arr == y_pred_arr

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    eval_df.to_csv(args.out_csv, index=False)
    print(f"\nSaved per-object gold predictions -> {args.out_csv}")


if __name__ == "__main__":
    main()
