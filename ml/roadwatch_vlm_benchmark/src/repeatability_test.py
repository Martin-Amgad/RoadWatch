"""Milestone 3: Stratified 20-object repeatability test (2 runs per model at temperature=0)."""

from __future__ import annotations

import argparse
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from response_schema import (
    load_prompt_template,
    parse_and_validate_response,
    render_severity_prompt,
)
from utils import load_config, setup_logging
from vlm_providers import create_vlm_adapter


def select_stratified_repeatability_subset(
    df: pd.DataFrame,
    target_classes: list[str],
    total_size: int,
    seed: int,
) -> pd.DataFrame:
    """Deterministically sample `total_size` objects evenly across target classes and crop sizes."""
    per_class = total_size // len(target_classes)
    remainder = total_size % len(target_classes)
    rng = random.Random(seed)
    chosen: list[pd.Series] = []

    for idx, cls_name in enumerate(target_classes):
        quota = per_class + (1 if idx < remainder else 0)
        cls_df = df[df["class_name"] == cls_name].copy()
        cls_df["_area"] = (cls_df["crop_x2"] - cls_df["crop_x1"]) * (
            cls_df["crop_y2"] - cls_df["crop_y1"]
        )
        indices = list(cls_df.index)
        rng.shuffle(indices)
        cls_df = cls_df.loc[indices].sort_values("_area", kind="mergesort")

        idx_chunks = np.array_split(np.arange(len(cls_df)), min(quota, len(cls_df)))
        strata = [cls_df.iloc[chunk] for chunk in idx_chunks if len(chunk) > 0]
        picked_for_cls = 0
        while picked_for_cls < quota and any(len(s) > 0 for s in strata):
            for s_idx, stratum in enumerate(strata):
                if picked_for_cls >= quota:
                    break
                if len(stratum) > 0:
                    pos = rng.randrange(len(stratum))
                    chosen.append(stratum.iloc[pos])
                    strata[s_idx] = stratum.drop(stratum.index[pos])
                    picked_for_cls += 1

    subset_df = pd.DataFrame(chosen).drop(columns=["_area"])
    return subset_df.sort_values("object_id").reset_index(drop=True)


def load_existing_repeat_keys(jsonl_path: Path, retry_errors: bool = False) -> dict[tuple[str, str, int], dict[str, Any]]:
    """Load existing repeatability records keyed by (model_name, object_id, run_index)."""
    records: dict[tuple[str, str, int], dict[str, Any]] = {}
    if not jsonl_path.exists():
        return records
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if retry_errors and rec.get("status") != "ok":
                continue
            key = (str(rec["model_name"]), str(rec["object_id"]), int(rec["run_index"]))
            records[key] = rec
    return records


def build_repeatability_reports(
    records: dict[tuple[str, str, int], dict[str, Any]],
    subset_df: pd.DataFrame,
    model_configs: list[dict[str, Any]],
    repetitions: int,
    eval_dir: Path,
) -> None:
    """Compute exact-agreement and stability metrics across repeated runs."""
    eval_dir.mkdir(parents=True, exist_ok=True)
    object_ids = [str(x) for x in subset_df["object_id"].tolist()]
    summary_rows: list[dict[str, Any]] = []
    disagreement_lines: list[str] = []

    for m_cfg in model_configs:
        m_name = m_cfg["name"]
        m_id = m_cfg["model_id"]

        total_pairs = 0
        both_valid_pairs = 0
        exact_severity_matches = 0
        exact_review_matches = 0
        conf_diffs: list[float] = []

        for oid in object_ids:
            run_recs = [
                records.get((m_name, oid, r))
                for r in range(1, repetitions + 1)
                if (m_name, oid, r) in records
            ]
            if len(run_recs) < 2:
                continue

            total_pairs += 1
            r1, r2 = run_recs[0], run_recs[1]
            if r1["status"] == "ok" and r2["status"] == "ok":
                both_valid_pairs += 1
                if r1["severity"] == r2["severity"]:
                    exact_severity_matches += 1
                else:
                    disagreement_lines.append(
                        f"- **{m_name}** | `{oid}` ({r1['class_name']}): "
                        f"Run 1=`{r1['severity']}` (conf={r1['confidence']:.2f}) vs "
                        f"Run 2=`{r2['severity']}` (conf={r2['confidence']:.2f})"
                    )
                if r1["needs_review"] == r2["needs_review"]:
                    exact_review_matches += 1
                if r1["confidence"] is not None and r2["confidence"] is not None:
                    conf_diffs.append(abs(float(r1["confidence"]) - float(r2["confidence"])))

        agreement_rate = (
            round(exact_severity_matches / both_valid_pairs, 4) if both_valid_pairs > 0 else None
        )
        review_agreement = (
            round(exact_review_matches / both_valid_pairs, 4) if both_valid_pairs > 0 else None
        )
        mean_conf_drift = round(float(np.mean(conf_diffs)), 4) if conf_diffs else None

        summary_rows.append(
            {
                "model_name": m_name,
                "model_id": m_id,
                "evaluated_objects": total_pairs,
                "both_runs_valid": both_valid_pairs,
                "exact_severity_matches": exact_severity_matches,
                "severity_repeatability_rate": agreement_rate,
                "needs_review_repeatability_rate": review_agreement,
                "mean_abs_confidence_drift": mean_conf_drift,
            }
        )

    summary_df = pd.DataFrame(summary_rows)
    summary_csv = eval_dir / "repeatability_summary.csv"
    summary_df.to_csv(summary_csv, index=False)

    md_lines = [
        "# RoadWatch VLM Repeatability Report",
        "",
        f"- **Sample Size:** {len(object_ids)} stratified objects (4 per target class)",
        f"- **Repetitions per Object:** {repetitions}",
        "",
        "## Summary by Model",
        "",
        summary_df.to_markdown(index=False) if not summary_df.empty else "_No completed runs._",
        "",
        "## Severity Flips Between Run 1 and Run 2",
        "",
    ]
    if disagreement_lines:
        md_lines.extend(disagreement_lines)
    else:
        md_lines.append("_No severity label flips observed across valid repeated pairs._")

    report_path = eval_dir / "repeatability_report.md"
    report_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")


def run_repeatability_test(
    config_path: str | Path,
    target_model: str | None = None,
    sleep_seconds: float = 1.5,
    retry_errors: bool = False,
) -> None:
    """Execute repeated inference on a stratified 20-object subset."""
    logger = setup_logging()
    config = load_config(config_path)

    manifest_path = Path(config["paths"]["manifest_file"])
    prompt_path = Path(config["paths"]["prompt_file"])
    predictions_dir = Path(config["paths"]["predictions_dir"])
    eval_dir = Path(config["paths"]["evaluation_dir"])
    predictions_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(manifest_path)
    target_classes: list[str] = config["target_classes"]
    sample_size = int(config["benchmark"].get("repeatability_sample_size", 20))
    repetitions = int(config["benchmark"].get("repetitions", 2))
    rep_seed = int(config["sampling"]["seed"]) + 303

    subset_df = select_stratified_repeatability_subset(
        df=df,
        target_classes=target_classes,
        total_size=sample_size,
        seed=rep_seed,
    )
    subset_manifest_path = predictions_dir / "repeatability_subset.csv"
    subset_df.to_csv(subset_manifest_path, index=False)
    logger.info(
        "Selected %d stratified objects for repeatability testing -> %s",
        len(subset_df),
        subset_manifest_path,
    )

    prompt_template = load_prompt_template(prompt_path)
    prompt_version = str(config["benchmark"].get("prompt_version", "v1"))
    jsonl_path = predictions_dir / "repeatability_runs.jsonl"

    existing = load_existing_repeat_keys(jsonl_path, retry_errors=retry_errors)
    if retry_errors and jsonl_path.exists():
        with jsonl_path.open("w", encoding="utf-8") as fh:
            for rec in existing.values():
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    models_to_run = config["models"]
    if target_model:
        models_to_run = [m for m in models_to_run if m["name"] == target_model]
        if not models_to_run:
            available = [m["name"] for m in config["models"]]
            raise ValueError(f"Model '{target_model}' not found in config. Available: {available}")

    for model_cfg in models_to_run:
        m_name = model_cfg["name"]
        m_id = model_cfg["model_id"]
        provider = model_cfg["provider"]
        adapter = create_vlm_adapter(model_cfg, config["benchmark"])

        for run_idx in range(1, repetitions + 1):
            for _, row in subset_df.iterrows():
                oid = str(row["object_id"])
                key = (m_name, oid, run_idx)
                if key in existing:
                    continue

                class_name = str(row["class_name"])
                crop_path = Path(str(row["crop_path"]))
                prompt = render_severity_prompt(prompt_template, class_name)

                call_res = adapter.predict(crop_path, prompt)
                timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                if call_res.error:
                    rec: dict[str, Any] = {
                        "model_name": m_name,
                        "model_id": m_id,
                        "provider": provider,
                        "prompt_version": prompt_version,
                        "object_id": oid,
                        "class_name": class_name,
                        "run_index": run_idx,
                        "status": "api_error",
                        "severity": None,
                        "confidence": None,
                        "needs_review": True,
                        "reason": None,
                        "latency_ms": call_res.latency_ms,
                        "error": call_res.error,
                        "timestamp_utc": timestamp_utc,
                    }
                    logger.warning(
                        "[%s | run %d] %s -> API_ERROR: %s", m_name, run_idx, oid, call_res.error
                    )
                else:
                    parsed, parse_err = parse_and_validate_response(call_res.raw_text)
                    if parse_err or parsed is None:
                        rec = {
                            "model_name": m_name,
                            "model_id": m_id,
                            "provider": provider,
                            "prompt_version": prompt_version,
                            "object_id": oid,
                            "class_name": class_name,
                            "run_index": run_idx,
                            "status": "schema_error",
                            "severity": None,
                            "confidence": None,
                            "needs_review": True,
                            "reason": None,
                            "latency_ms": call_res.latency_ms,
                            "error": parse_err,
                            "timestamp_utc": timestamp_utc,
                        }
                        logger.warning(
                            "[%s | run %d] %s -> SCHEMA_ERROR: %s",
                            m_name,
                            run_idx,
                            oid,
                            parse_err,
                        )
                    else:
                        rec = {
                            "model_name": m_name,
                            "model_id": m_id,
                            "provider": provider,
                            "prompt_version": prompt_version,
                            "object_id": oid,
                            "class_name": class_name,
                            "run_index": run_idx,
                            "status": "ok",
                            "severity": parsed.severity,
                            "confidence": parsed.confidence,
                            "needs_review": parsed.needs_review,
                            "reason": parsed.reason,
                            "latency_ms": call_res.latency_ms,
                            "error": None,
                            "timestamp_utc": timestamp_utc,
                        }
                        logger.info(
                            "[%s | run %d] %s -> %s (conf=%.2f)",
                            m_name,
                            run_idx,
                            oid,
                            parsed.severity,
                            parsed.confidence,
                        )

                existing[key] = rec
                with jsonl_path.open("a", encoding="utf-8") as out_fh:
                    out_fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    out_fh.flush()

                if sleep_seconds > 0:
                    time.sleep(sleep_seconds)

    build_repeatability_reports(
        records=existing,
        subset_df=subset_df,
        model_configs=config["models"],
        repetitions=repetitions,
        eval_dir=eval_dir,
    )
    logger.info("Saved repeatability reports to %s", eval_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 20-object VLM repeatability test.")
    parser.add_argument(
        "--config",
        type=str,
        default="ml/roadwatch_vlm_benchmark/config.yaml",
        help="Path to config.yaml",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Optional single model name from config.yaml to run",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=1.5,
        help="Seconds to pause between API calls (default: 1.5)",
    )
    parser.add_argument(
        "--retry-errors",
        action="store_true",
        help="Re-run pairs that previously ended with api_error or schema_error",
    )
    args = parser.parse_args()
    run_repeatability_test(
        config_path=args.config,
        target_model=args.model,
        sleep_seconds=args.sleep,
        retry_errors=args.retry_errors,
    )


if __name__ == "__main__":
    main()