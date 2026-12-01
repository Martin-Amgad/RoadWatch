"""Milestone 4: Quantitative evaluation of human reference agreement, VLM accuracy,
confusion matrices, cross-model consensus, latency, and cost.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix, f1_score

from run_benchmark import load_completed_records
from utils import load_config, setup_logging

ALL_LABELS = ["low", "medium", "high", "ungradable"]
ORDINAL_LABELS = ["low", "medium", "high"]


def compute_ordinal_qwk(y_true: list[str], y_pred: list[str]) -> tuple[float | None, int]:
    """Compute quadratic weighted kappa on pairs where both labels are in {low, medium, high}."""
    pairs = [
        (t, p)
        for t, p in zip(y_true, y_pred)
        if t in ORDINAL_LABELS and p in ORDINAL_LABELS
    ]
    if len(pairs) < 2:
        return None, len(pairs)
    yt = [p[0] for p in pairs]
    yp = [p[1] for p in pairs]
    if len(set(yt)) < 2 and len(set(yp)) < 2:
        return 1.0, len(pairs)
    score = float(cohen_kappa_score(yt, yp, labels=ORDINAL_LABELS, weights="quadratic"))
    return round(score, 4), len(pairs)


def compute_inter_annotator_metrics(human_path: Path) -> dict[str, Any]:
    """Evaluate agreement between the two independent human annotators."""
    if not human_path.exists():
        return {"available": False}

    df = pd.read_csv(human_path)
    df["severity"] = df["severity"].fillna("").astype(str).str.strip().str.lower()
    df = df[df["severity"] != ""]
    annotators = df["annotator_id"].unique().tolist()
    if len(annotators) != 2:
        return {"available": False}

    a1 = df[df["annotator_id"] == annotators[0]].set_index("object_id")
    a2 = df[df["annotator_id"] == annotators[1]].set_index("object_id")
    common_ids = sorted(set(a1.index) & set(a2.index))
    if not common_ids:
        return {"available": False}

    y1 = [str(a1.loc[oid, "severity"]) for oid in common_ids]
    y2 = [str(a2.loc[oid, "severity"]) for oid in common_ids]

    exact_matches = sum(int(a == b) for a, b in zip(y1, y2))
    pct_agree = round(exact_matches / len(common_ids), 4)
    kappa_unweighted = round(float(cohen_kappa_score(y1, y2, labels=ALL_LABELS)), 4)
    qwk, ordinal_n = compute_ordinal_qwk(y1, y2)

    return {
        "available": True,
        "annotator_1": annotators[0],
        "annotator_2": annotators[1],
        "n_objects": len(common_ids),
        "exact_matches": exact_matches,
        "percent_agreement": pct_agree,
        "cohen_kappa_all_4_classes": kappa_unweighted,
        "quadratic_weighted_kappa_ordinal": qwk,
        "ordinal_pair_count": ordinal_n,
    }


def format_confusion_matrix_md(cm: np.ndarray, labels: list[str]) -> str:
    """Render a 4x4 confusion matrix (rows=Reference, cols=Predicted) as Markdown."""
    header = "| Reference \\ Predicted | " + " | ".join(labels) + " |"
    sep = "|---|" + "|".join(["---"] * len(labels)) + "|"
    lines = [header, sep]
    for idx, row_label in enumerate(labels):
        row_vals = " | ".join(str(int(v)) for v in cm[idx])
        lines.append(f"| **{row_label}** | {row_vals} |")
    return "\n".join(lines)


def run_evaluation(config_path: str | Path) -> None:
    """Run full quantitative evaluation and persist tables and markdown summaries."""
    logger = setup_logging()
    config = load_config(config_path)

    manifest_path = Path(config["paths"]["manifest_file"])
    predictions_dir = Path(config["paths"]["predictions_dir"])
    human_path = Path(config["paths"]["human_labels"])
    adj_path = Path(config["paths"]["adjudicated_labels"])
    eval_dir = Path(config["paths"]["evaluation_dir"])
    eval_dir.mkdir(parents=True, exist_ok=True)

    manifest_df = pd.read_csv(manifest_path)
    ordered_ids = [str(x) for x in manifest_df["object_id"].tolist()]
    target_classes: list[str] = config["target_classes"]

    # 1. Inter-annotator agreement
    iaa_metrics = compute_inter_annotator_metrics(human_path)
    (eval_dir / "inter_annotator_agreement.json").write_text(
        json.dumps(iaa_metrics, indent=2), encoding="utf-8"
    )
    if iaa_metrics.get("available"):
        logger.info(
            "Inter-Annotator Agreement (n=%d): %.1f%% exact, kappa=%.4f, QWK=%.4f",
            iaa_metrics["n_objects"],
            iaa_metrics["percent_agreement"] * 100.0,
            iaa_metrics["cohen_kappa_all_4_classes"],
            iaa_metrics["quadratic_weighted_kappa_ordinal"] or 0.0,
        )

    # 2. Load adjudicated ground truth
    if not adj_path.exists():
        raise FileNotFoundError(f"Adjudicated labels not found at {adj_path}")
    adj_df = pd.read_csv(adj_path)
    adj_df["severity"] = adj_df["severity"].fillna("").astype(str).str.strip().str.lower()
    adj_df = adj_df[adj_df["severity"].isin(ALL_LABELS)].copy()
    if adj_df.empty:
        raise ValueError(
            f"{adj_path} has no valid adjudicated labels yet. "
            "Complete human annotation and run adjudicate_reference.py first."
        )
    ref_map = dict(zip(adj_df["object_id"].astype(str), adj_df["severity"]))
    ref_class_map = dict(zip(adj_df["object_id"].astype(str), adj_df["class_name"]))

    # 3. Evaluate each VLM on both the 50-object reference set and 150-object full set
    summary_rows: list[dict[str, Any]] = []
    per_class_rows: list[dict[str, Any]] = []
    cm_md_sections: list[str] = ["# RoadWatch Confusion Matrices (50-Object Reference Set)", ""]
    all_model_preds: dict[str, dict[str, dict[str, Any]]] = {}

    for m_cfg in config["models"]:
        m_name = m_cfg["name"]
        m_id = m_cfg["model_id"]
        jsonl_path = predictions_dir / f"{m_name}_predictions.jsonl"
        records = load_completed_records(jsonl_path, retry_errors=False)
        all_model_preds[m_name] = records

        # Operational metrics on full 150-object run
        total_full = len(ordered_ids)
        completed_full = [records[oid] for oid in ordered_ids if oid in records]
        valid_full = [r for r in completed_full if r["status"] == "ok"]
        api_err_count = sum(1 for r in completed_full if r["status"] == "api_error")
        schema_err_count = sum(1 for r in completed_full if r["status"] == "schema_error")
        review_count = sum(1 for r in valid_full if bool(r.get("needs_review")))
        ungradable_full = sum(1 for r in valid_full if r.get("severity") == "ungradable")

        latencies = [float(r["latency_ms"]) for r in valid_full if r.get("latency_ms") is not None]
        p_tokens = [int(r["prompt_tokens"]) for r in valid_full if r.get("prompt_tokens") is not None]
        c_tokens = [int(r["completion_tokens"]) for r in valid_full if r.get("completion_tokens") is not None]
        costs = [float(r["estimated_cost_usd"]) for r in valid_full if r.get("estimated_cost_usd") is not None]

        # Reference-set evaluation (50 objects)
        y_true: list[str] = []
        y_pred: list[str] = []
        ref_ids_sorted = sorted(ref_map.keys())
        ref_missing_or_err = 0

        for oid in ref_ids_sorted:
            rec = records.get(oid)
            if rec and rec.get("status") == "ok" and rec.get("severity") in ALL_LABELS:
                y_true.append(ref_map[oid])
                y_pred.append(str(rec["severity"]))
            else:
                ref_missing_or_err += 1

        if y_true:
            exact_ref = sum(int(t == p) for t, p in zip(y_true, y_pred))
            acc_ref = round(exact_ref / len(y_true), 4)
            macro_f1 = round(
                float(f1_score(y_true, y_pred, labels=ALL_LABELS, average="macro", zero_division=0)),
                4,
            )
            kappa_ref = round(float(cohen_kappa_score(y_true, y_pred, labels=ALL_LABELS)), 4)
            qwk_ref, ord_n = compute_ordinal_qwk(y_true, y_pred)

            # Critical safety error: Reference is HIGH, VLM predicts LOW
            ref_high_total = sum(1 for t in y_true if t == "high")
            high_as_low = sum(1 for t, p in zip(y_true, y_pred) if t == "high" and p == "low")
            severe_underest_rate = (
                round(high_as_low / ref_high_total, 4) if ref_high_total > 0 else 0.0
            )

            cm = confusion_matrix(y_true, y_pred, labels=ALL_LABELS)
            cm_df = pd.DataFrame(cm, index=ALL_LABELS, columns=ALL_LABELS)
            cm_df.to_csv(eval_dir / f"confusion_matrix_{m_name}.csv")
            cm_md_sections.extend(
                [
                    f"## {m_name} (`{m_id}`)",
                    f"- Evaluated on **{len(y_true)}/{len(ref_ids_sorted)}** valid reference predictions.",
                    "",
                    format_confusion_matrix_md(cm, ALL_LABELS),
                    "",
                ]
            )
        else:
            acc_ref = macro_f1 = kappa_ref = qwk_ref = severe_underest_rate = None
            high_as_low = ref_high_total = 0

        # Per-class reference breakdown
        for cls_name in target_classes:
            cls_pairs = [
                (ref_map[oid], str(records[oid]["severity"]))
                for oid in ref_ids_sorted
                if ref_class_map[oid] == cls_name
                and oid in records
                and records[oid].get("status") == "ok"
            ]
            cls_acc = (
                round(sum(int(t == p) for t, p in cls_pairs) / len(cls_pairs), 4)
                if cls_pairs
                else None
            )
            per_class_rows.append(
                {
                    "model_name": m_name,
                    "class_name": cls_name,
                    "valid_ref_count": len(cls_pairs),
                    "exact_agreement": cls_acc,
                }
            )

        summary_rows.append(
            {
                "model_name": m_name,
                "model_id": m_id,
                "ref_evaluated_n": len(y_true),
                "ref_errors_or_missing": ref_missing_or_err,
                "ref_exact_agreement": acc_ref,
                "ref_macro_f1": macro_f1,
                "ref_cohen_kappa": kappa_ref,
                "ref_quadratic_weighted_kappa": qwk_ref,
                "ref_high_predicted_as_low": f"{high_as_low}/{ref_high_total}",
                "ref_severe_underestimation_rate": severe_underest_rate,
                "full_completed_n": f"{len(completed_full)}/{total_full}",
                "full_valid_json_rate": round(len(valid_full) / len(completed_full), 4)
                if completed_full
                else None,
                "full_api_errors": api_err_count,
                "full_schema_errors": schema_err_count,
                "full_needs_review_rate": round(review_count / len(valid_full), 4)
                if valid_full
                else None,
                "full_ungradable_rate": round(ungradable_full / len(valid_full), 4)
                if valid_full
                else None,
                "median_latency_ms": round(float(np.median(latencies)), 1) if latencies else None,
                "mean_latency_ms": round(float(np.mean(latencies)), 1) if latencies else None,
                "total_prompt_tokens": sum(p_tokens) if p_tokens else None,
                "total_completion_tokens": sum(c_tokens) if c_tokens else None,
                "total_estimated_cost_usd": round(sum(costs), 6) if costs else None,
            }
        )

    # 4. Cross-model consensus across all 150 objects
    model_names = [m["name"] for m in config["models"]]
    consensus_counts = {"unanimous_3_of_3": 0, "majority_2_of_3": 0, "no_agreement_all_different": 0}
    evaluated_all_3 = 0

    for oid in ordered_ids:
        preds = [
            all_model_preds[m][oid]["severity"]
            for m in model_names
            if oid in all_model_preds[m] and all_model_preds[m][oid].get("status") == "ok"
        ]
        if len(preds) == len(model_names) and len(model_names) == 3:
            evaluated_all_3 += 1
            unique_n = len(set(preds))
            if unique_n == 1:
                consensus_counts["unanimous_3_of_3"] += 1
            elif unique_n == 2:
                consensus_counts["majority_2_of_3"] += 1
            else:
                consensus_counts["no_agreement_all_different"] += 1

    consensus_summary = {
        "objects_with_all_3_models_valid": evaluated_all_3,
        **consensus_counts,
    }
    (eval_dir / "cross_model_consensus.json").write_text(
        json.dumps(consensus_summary, indent=2), encoding="utf-8"
    )

    summary_df = pd.DataFrame(summary_rows)
    per_class_df = pd.DataFrame(per_class_rows)
    summary_df.to_csv(eval_dir / "model_comparison_summary.csv", index=False)
    per_class_df.to_csv(eval_dir / "per_class_agreement.csv", index=False)
    (eval_dir / "confusion_matrices.md").write_text(
        "\n".join(cm_md_sections), encoding="utf-8"
    )

    logger.info("Evaluation complete. Saved metrics and confusion matrices to %s", eval_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate VLM predictions against human reference.")
    parser.add_argument(
        "--config",
        type=str,
        default="ml/roadwatch_vlm_benchmark/config.yaml",
        help="Path to config.yaml",
    )
    args = parser.parse_args()
    run_evaluation(args.config)


if __name__ == "__main__":
    main()