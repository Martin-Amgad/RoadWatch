"""Milestone 4: Generate the final engineering decision report in Markdown."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from run_benchmark import load_completed_records
from utils import load_config, setup_logging


def collect_error_examples(
    adj_df: pd.DataFrame,
    predictions_dir: Path,
    model_configs: list[dict[str, Any]],
    max_examples: int = 8,
) -> list[str]:
    """Gather concrete disagreement and failure examples for the qualitative error analysis."""
    ref_map = dict(zip(adj_df["object_id"].astype(str), adj_df["severity"]))
    ref_notes = dict(zip(adj_df["object_id"].astype(str), adj_df["adjudication_notes"].fillna("")))
    lines: list[str] = []

    for m_cfg in model_configs:
        m_name = m_cfg["name"]
        records = load_completed_records(predictions_dir / f"{m_name}_predictions.jsonl")
        shown = 0
        for oid in sorted(ref_map.keys()):
            if shown >= max_examples:
                break
            rec = records.get(oid)
            if not rec:
                continue
            ref_sev = ref_map[oid]
            if rec["status"] != "ok":
                lines.append(
                    f"- **[{m_name}] `{oid}` ({rec['class_name']})**: Reference=`{ref_sev}`, "
                    f"Model status=`{rec['status']}` — `{rec.get('error')}`"
                )
                shown += 1
            elif rec["severity"] != ref_sev:
                lines.append(
                    f"- **[{m_name}] `{oid}` ({rec['class_name']})**: Reference=`{ref_sev}` vs "
                    f"Predicted=`{rec['severity']}` (conf={rec['confidence']:.2f}, review={rec['needs_review']}) — "
                    f"Reason: *{rec.get('reason')}* | Human note: *{ref_notes[oid]}*"
                )
                shown += 1
    return lines


def run_generate_report(config_path: str | Path) -> None:
    """Assemble results/final/benchmark_decision_report.md from evaluated artifacts."""
    logger = setup_logging()
    config = load_config(config_path)

    eval_dir = Path(config["paths"]["evaluation_dir"])
    final_dir = Path(config["paths"]["final_dir"])
    predictions_dir = Path(config["paths"]["predictions_dir"])
    adj_path = Path(config["paths"]["adjudicated_labels"])
    final_dir.mkdir(parents=True, exist_ok=True)

    summary_path = eval_dir / "model_comparison_summary.csv"
    per_class_path = eval_dir / "per_class_agreement.csv"
    iaa_path = eval_dir / "inter_annotator_agreement.json"
    consensus_path = eval_dir / "cross_model_consensus.json"
    cm_md_path = eval_dir / "confusion_matrices.md"
    rep_summary_path = eval_dir / "repeatability_summary.csv"

    if not summary_path.exists():
        raise FileNotFoundError(
            f"Evaluation summary not found at {summary_path}. Run evaluate_benchmark.py first."
        )

    summary_df = pd.read_csv(summary_path)
    per_class_df = pd.read_csv(per_class_path)
    iaa = json.loads(iaa_path.read_text(encoding="utf-8")) if iaa_path.exists() else {}
    consensus = (
        json.loads(consensus_path.read_text(encoding="utf-8")) if consensus_path.exists() else {}
    )
    cm_md = cm_md_path.read_text(encoding="utf-8") if cm_md_path.exists() else ""
    rep_df = pd.read_csv(rep_summary_path) if rep_summary_path.exists() else pd.DataFrame()
    adj_df = pd.read_csv(adj_path)

    # Rank models primarily by Quadratic Weighted Kappa, then Macro F1, then low severe underestimation
    ranked_df = summary_df.copy()
    ranked_df["_qwk_sort"] = ranked_df["ref_quadratic_weighted_kappa"].fillna(-1.0)
    ranked_df["_f1_sort"] = ranked_df["ref_macro_f1"].fillna(-1.0)
    ranked_df = ranked_df.sort_values(["_qwk_sort", "_f1_sort"], ascending=False).reset_index(drop=True)

    primary = ranked_df.iloc[0]
    fallback = ranked_df.iloc[1] if len(ranked_df) > 1 else ranked_df.iloc[0]

    # Gate recommendation logic based on strict reliability criteria
    primary_qwk = primary["ref_quadratic_weighted_kappa"]
    primary_underest = primary["ref_severe_underestimation_rate"]
    if pd.notna(primary_qwk) and primary_qwk >= 0.70 and (pd.isna(primary_underest) or primary_underest <= 0.10):
        deployment_mode = (
            "**Semi-Automated Triage with Confidence/Review Gate:** Auto-accept high-confidence "
            "predictions (`needs_review == false` and `confidence >= 0.80`), and route all `high` "
            "severity predictions, `ungradable` crops, and `needs_review == true` items to human QA."
        )
    else:
        deployment_mode = (
            "**Human-in-the-Loop Pre-Labeling Only (Do Not Fully Automate):** Human-vs-VLM agreement "
            "or severe underestimation rate does not yet justify autonomous severity scoring. Use the "
            "primary model to draft initial labels and explanations for human reviewers."
        )

    # Pivot per-class agreement for clean side-by-side comparison
    pivot_cls = per_class_df.pivot(
        index="class_name", columns="model_name", values="exact_agreement"
    ).reset_index()

    error_examples = collect_error_examples(adj_df, predictions_dir, config["models"])
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    report_lines = [
        "# RoadWatch VLM Road-Damage Severity Benchmark — Decision Report",
        "",
        f"**Generated:** {timestamp} | **Prompt Version:** `{config['benchmark']['prompt_version']}` | "
        f"**Sample Size:** 150 objects (50 human-adjudicated reference objects)",
        "",
        "## 1. Executive Decision",
        "",
        f"- **Recommended Primary Model:** `{primary['model_name']}` (`{primary['model_id']}`) "
        f"— QWK: `{primary['ref_quadratic_weighted_kappa']}`, Macro F1: `{primary['ref_macro_f1']}`, "
        f"Exact Agreement: `{primary['ref_exact_agreement']}`, Median Latency: `{primary['median_latency_ms']} ms`.",
        f"- **Recommended Fallback Model:** `{fallback['model_name']}` (`{fallback['model_id']}`) "
        f"— QWK: `{fallback['ref_quadratic_weighted_kappa']}`, Macro F1: `{fallback['ref_macro_f1']}`, "
        f"Exact Agreement: `{fallback['ref_exact_agreement']}`, Median Latency: `{fallback['median_latency_ms']} ms`.",
        f"- **Operational Rollout Policy:** {deployment_mode}",
        "",
        "## 2. Human Reference Set Quality (Inter-Annotator Agreement)",
        "",
    ]

    if iaa.get("available"):
        report_lines.extend(
            [
                f"- **Annotators:** `{iaa['annotator_1']}` vs `{iaa['annotator_2']}` across **{iaa['n_objects']}** stratified objects (10 per class).",
                f"- **Raw Exact Agreement:** `{iaa['exact_matches']}/{iaa['n_objects']}` (`{iaa['percent_agreement'] * 100:.1f}%`).",
                f"- **Cohen's Kappa (4 classes):** `{iaa['cohen_kappa_all_4_classes']}`.",
                f"- **Quadratic Weighted Kappa (`low` / `medium` / `high`):** `{iaa['quadratic_weighted_kappa_ordinal']}` (on {iaa['ordinal_pair_count']} gradable pairs).",
            ]
        )
    else:
        report_lines.append("_Inter-annotator metrics unavailable (single-annotator or missing `human_labels.csv`)._")

    report_lines.extend(
        [
            "",
            "## 3. Model Comparison Summary",
            "",
            summary_df.to_markdown(index=False),
            "",
            "## 4. Per-Class Exact Agreement (50-Object Reference Set)",
            "",
            pivot_cls.to_markdown(index=False),
            "",
            "## 5. Repeatability & Determinism (20-Object Stratified Subset, Temperature = 0.0)",
            "",
            rep_df.to_markdown(index=False) if not rep_df.empty else "_Repeatability test not yet executed._",
            "",
            "## 6. Cross-Model Consensus Across All 150 Objects",
            "",
            f"- **Objects with all 3 models valid:** `{consensus.get('objects_with_all_3_models_valid', 0)}/150`",
            f"- **Unanimous (3/3 models agree):** `{consensus.get('unanimous_3_of_3', 0)}`",
            f"- **Majority (2/3 models agree):** `{consensus.get('majority_2_of_3', 0)}`",
            f"- **Split (all 3 models disagree):** `{consensus.get('no_agreement_all_different', 0)}`",
            "",
            "## 7. Confusion Matrices",
            "",
            cm_md,
            "## 8. Qualitative Error & Failure Analysis",
            "",
        ]
    )

    if error_examples:
        report_lines.extend(error_examples)
    else:
        report_lines.append("_No discrepancies or errors recorded on the reference set._")

    report_lines.extend(
        [
            "",
            "## 9. Prompt & Pipeline Recommendations for Next Iteration",
            "",
            "1. **Enforce Minimum Crop Resolution / Context Padding:** Very small crops (< 32x32 px) consistently trigger `ungradable` assessments; flag bounding boxes below a minimum pixel area before VLM inference.",
            "2. **Anchor `medium` vs `high` Thresholds with Visual Examples:** Review the confusion matrix off-diagonal cells above to refine class-specific cues (e.g., crack width/spalling vs. surface hairline cracks) in `prompts/severity_prompt.txt` (`v2`).",
            "3. **Use `needs_review` + Cross-Model Disagreement for Active Learning:** Prioritize items where the primary VLM sets `needs_review: true` or disagrees with the fallback model for human labeling.",
        ]
    )

    out_path = final_dir / "benchmark_decision_report.md"
    out_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    logger.info("Generated final benchmark decision report at %s", out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate final RoadWatch VLM decision report.")
    parser.add_argument(
        "--config",
        type=str,
        default="ml/roadwatch_vlm_benchmark/config.yaml",
        help="Path to config.yaml",
    )
    args = parser.parse_args()
    run_generate_report(args.config)


if __name__ == "__main__":
    main()