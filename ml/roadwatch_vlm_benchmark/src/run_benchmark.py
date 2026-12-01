"""Milestone 3: Resumable VLM severity benchmark execution across all 150 objects."""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from response_schema import (
    load_prompt_template,
    parse_and_validate_response,
    render_severity_prompt,
)
from utils import load_config, setup_logging
from vlm_providers import create_vlm_adapter


def load_completed_records(jsonl_path: Path, retry_errors: bool = False) -> dict[str, dict[str, Any]]:
    """Read existing JSONL records keyed by object_id for resumable execution."""
    completed: dict[str, dict[str, Any]] = {}
    if not jsonl_path.exists():
        return completed

    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            oid = str(record["object_id"])
            if retry_errors and record.get("status") != "ok":
                continue
            completed[oid] = record
    return completed


def rewrite_jsonl(jsonl_path: Path, records_by_id: dict[str, dict[str, Any]], ordered_ids: list[str]) -> None:
    """Persist deduplicated records in manifest order."""
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for oid in ordered_ids:
            if oid in records_by_id:
                fh.write(json.dumps(records_by_id[oid], ensure_ascii=False) + "\n")


def export_consolidated_csv(
    predictions_dir: Path,
    model_configs: list[dict[str, Any]],
    ordered_ids: list[str],
) -> Path:
    """Merge per-model JSONL outputs into a single flat CSV for downstream evaluation."""
    rows: list[dict[str, Any]] = []
    for m_cfg in model_configs:
        m_name = m_cfg["name"]
        jsonl_path = predictions_dir / f"{m_name}_predictions.jsonl"
        if not jsonl_path.exists():
            continue
        records = load_completed_records(jsonl_path, retry_errors=False)
        for oid in ordered_ids:
            if oid not in records:
                continue
            rec = records[oid]
            rows.append(
                {
                    "object_id": rec["object_id"],
                    "class_name": rec["class_name"],
                    "dataset_name": rec["dataset_name"],
                    "model_name": rec["model_name"],
                    "model_id": rec["model_id"],
                    "provider": rec["provider"],
                    "prompt_version": rec["prompt_version"],
                    "status": rec["status"],
                    "severity": rec["severity"],
                    "confidence": rec["confidence"],
                    "needs_review": rec["needs_review"],
                    "visual_evidence": " | ".join(rec.get("visual_evidence") or []),
                    "reason": rec["reason"],
                    "latency_ms": rec["latency_ms"],
                    "prompt_tokens": rec["prompt_tokens"],
                    "completion_tokens": rec["completion_tokens"],
                    "estimated_cost_usd": rec["estimated_cost_usd"],
                    "retries_used": rec["retries_used"],
                    "error": rec["error"],
                    "timestamp_utc": rec["timestamp_utc"],
                }
            )

    csv_path = predictions_dir / "all_predictions.csv"
    pd.DataFrame(rows).to_csv(csv_path, index=False)
    return csv_path


def run_benchmark(
    config_path: str | Path,
    target_model: str | None = None,
    limit: int | None = None,
    sleep_seconds: float = 1.5,
    retry_errors: bool = False,
) -> None:
    """Run resumable VLM inference across all manifest objects."""
    logger = setup_logging()
    config = load_config(config_path)

    manifest_path = Path(config["paths"]["manifest_file"])
    prompt_path = Path(config["paths"]["prompt_file"])
    predictions_dir = Path(config["paths"]["predictions_dir"])
    predictions_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(manifest_path)
    ordered_ids = [str(x) for x in df["object_id"].tolist()]
    prompt_template = load_prompt_template(prompt_path)
    prompt_version = str(config["benchmark"].get("prompt_version", "v1"))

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
        jsonl_path = predictions_dir / f"{m_name}_predictions.jsonl"

        existing = load_completed_records(jsonl_path, retry_errors=retry_errors)
        if retry_errors and jsonl_path.exists():
            # Rewrite file without failed rows before appending retries
            rewrite_jsonl(jsonl_path, existing, ordered_ids)

        pending_df = df[~df["object_id"].isin(existing.keys())].copy()
        if limit is not None:
            pending_df = pending_df.head(limit)

        logger.info(
            "[%s | %s] %d already completed, %d queued in this run.",
            m_name,
            m_id,
            len(existing),
            len(pending_df),
        )

        if pending_df.empty:
            continue

        adapter = create_vlm_adapter(model_cfg, config["benchmark"])
        processed_now = 0

        with jsonl_path.open("a", encoding="utf-8") as out_fh:
            for _, row in pending_df.iterrows():
                oid = str(row["object_id"])
                class_name = str(row["class_name"])
                dataset_name = str(row.get("source_dataset") or row.get("dataset_name") or "unknown")
                crop_path = Path(str(row["crop_path"]))
                prompt = render_severity_prompt(prompt_template, class_name)

                call_res = adapter.predict(crop_path, prompt)
                timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                if call_res.error:
                    record: dict[str, Any] = {
                        "object_id": oid,
                        "class_name": class_name,
                        "dataset_name": dataset_name,
                        "model_name": m_name,
                        "model_id": m_id,
                        "provider": provider,
                        "prompt_version": prompt_version,
                        "status": "api_error",
                        "severity": None,
                        "confidence": None,
                        "needs_review": True,
                        "visual_evidence": [],
                        "reason": None,
                        "raw_response": call_res.raw_text,
                        "latency_ms": call_res.latency_ms,
                        "prompt_tokens": call_res.prompt_tokens,
                        "completion_tokens": call_res.completion_tokens,
                        "estimated_cost_usd": call_res.estimated_cost_usd,
                        "retries_used": call_res.retries_used,
                        "error": call_res.error,
                        "timestamp_utc": timestamp_utc,
                    }
                    logger.warning("[%s] %s -> API_ERROR: %s", m_name, oid, call_res.error)
                else:
                    parsed, parse_err = parse_and_validate_response(call_res.raw_text)
                    if parse_err or parsed is None:
                        record = {
                            "object_id": oid,
                            "class_name": class_name,
                            "dataset_name": dataset_name,
                            "model_name": m_name,
                            "model_id": m_id,
                            "provider": provider,
                            "prompt_version": prompt_version,
                            "status": "schema_error",
                            "severity": None,
                            "confidence": None,
                            "needs_review": True,
                            "visual_evidence": [],
                            "reason": None,
                            "raw_response": call_res.raw_text,
                            "latency_ms": call_res.latency_ms,
                        "prompt_tokens": call_res.prompt_tokens,
                            "completion_tokens": call_res.completion_tokens,
                            "estimated_cost_usd": call_res.estimated_cost_usd,
                            "retries_used": call_res.retries_used,
                            "error": parse_err,
                            "timestamp_utc": timestamp_utc,
                        }
                        logger.warning("[%s] %s -> SCHEMA_ERROR: %s", m_name, oid, parse_err)
                    else:
                        record = {
                            "object_id": oid,
                            "class_name": class_name,
                            "dataset_name": dataset_name,
                            "model_name": m_name,
                            "model_id": m_id,
                            "provider": provider,
                            "prompt_version": prompt_version,
                            "status": "ok",
                            "severity": parsed.severity,
                            "confidence": parsed.confidence,
                            "needs_review": parsed.needs_review,
                            "visual_evidence": parsed.visual_evidence,
                            "reason": parsed.reason,
                            "raw_response": call_res.raw_text,
                            "latency_ms": call_res.latency_ms,
                            "prompt_tokens": call_res.prompt_tokens,
                            "completion_tokens": call_res.completion_tokens,
                            "estimated_cost_usd": call_res.estimated_cost_usd,
                            "retries_used": call_res.retries_used,
                            "error": None,
                            "timestamp_utc": timestamp_utc,
                        }
                        logger.info(
                            "[%s] %s (%s) -> %s (conf=%.2f, %d ms)",
                            m_name,
                            oid,
                            class_name,
                            parsed.severity,
                            parsed.confidence,
                            call_res.latency_ms,
                        )

                out_fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                out_fh.flush()
                processed_now += 1

                if processed_now < len(pending_df) and sleep_seconds > 0:
                    time.sleep(sleep_seconds)

        # Keep JSONL cleanly ordered by manifest object_id after appending
        final_records = load_completed_records(jsonl_path, retry_errors=False)
        rewrite_jsonl(jsonl_path, final_records, ordered_ids)

    csv_path = export_consolidated_csv(predictions_dir, config["models"], ordered_ids)
    logger.info("Updated consolidated predictions CSV at %s", csv_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run resumable VLM severity benchmark.")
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
        help="Optional single model name from config.yaml to run (e.g. gemini_flash)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Max new objects to process in this batch (useful for daily rate limits)",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=1.5,
        help="Seconds to pause between API calls to respect free-tier RPM limits (default: 1.5)",
    )
    parser.add_argument(
        "--retry-errors",
        action="store_true",
        help="Re-run objects that previously ended with api_error or schema_error",
    )
    args = parser.parse_args()
    run_benchmark(
        config_path=args.config,
        target_model=args.model,
        limit=args.limit,
        sleep_seconds=args.sleep,
        retry_errors=args.retry_errors,
    )


if __name__ == "__main__":
    main()