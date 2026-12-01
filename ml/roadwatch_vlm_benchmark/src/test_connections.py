"""Milestone 2 smoke test: verify API connectivity and schema compliance for all models."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from response_schema import (
    load_prompt_template,
    parse_and_validate_response,
    render_severity_prompt,
)
from utils import load_config, setup_logging
from vlm_providers import create_vlm_adapter


def run_connection_test(config_path: str | Path, object_id: str | None = None) -> bool:
    """Send 1 crop to each configured VLM and verify valid structured output."""
    logger = setup_logging()
    config = load_config(config_path)

    manifest_path = Path(config["paths"]["manifest_file"])
    prompt_path = Path(config["paths"]["prompt_file"])

    df = pd.read_csv(manifest_path)
    if object_id:
        matches = df[df["object_id"] == object_id]
        if matches.empty:
            raise ValueError(f"object_id '{object_id}' not found in {manifest_path}")
        sample_row = matches.iloc[0]
    else:
        sample_row = df.iloc[0]

    crop_path = Path(str(sample_row["crop_path"]))
    class_name = str(sample_row["class_name"])
    oid = str(sample_row["object_id"])

    template = load_prompt_template(prompt_path)
    prompt = render_severity_prompt(template, class_name)

    logger.info("Running Milestone 2 connection test on %s (%s)...", oid, class_name)
    all_passed = True

    for model_cfg in config["models"]:
        m_name = model_cfg["name"]
        m_id = model_cfg["model_id"]
        try:
            adapter = create_vlm_adapter(model_cfg, config["benchmark"])
            result = adapter.predict(crop_path, prompt)

            if result.error:
                logger.error("[%s | %s] API ERROR: %s", m_name, m_id, result.error)
                all_passed = False
                continue

            parsed, parse_err = parse_and_validate_response(result.raw_text)
            if parse_err or parsed is None:
                logger.error(
                    "[%s | %s] VALIDATION ERROR: %s | Raw: %s",
                    m_name,
                    m_id,
                    parse_err,
                    result.raw_text,
                )
                all_passed = False
                continue

            logger.info(
                "[%s | %s] OK (%d ms, tokens=%s/%s) -> severity=%s, conf=%.2f, review=%s",
                m_name,
                m_id,
                result.latency_ms,
                result.prompt_tokens,
                result.completion_tokens,
                parsed.severity,
                parsed.confidence,
                parsed.needs_review,
            )
        except Exception as exc:
            logger.error("[%s | %s] SETUP/CLIENT ERROR: %s", m_name, m_id, exc)
            all_passed = False

    return all_passed


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify VLM connections and JSON output.")
    parser.add_argument(
        "--config",
        type=str,
        default="ml/roadwatch_vlm_benchmark/config.yaml",
        help="Path to config.yaml",
    )
    parser.add_argument(
        "--object-id",
        type=str,
        default=None,
        help="Optional specific object_id from sample_manifest.csv to test",
    )
    args = parser.parse_args()
    ok = run_connection_test(args.config, args.object_id)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()