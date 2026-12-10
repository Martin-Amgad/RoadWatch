"""Offline CLI VLM Pre-Labeler for RoadWatch Severity Classifier Training.

Reads an unlabeled detector manifest CSV (or folder of crops), runs
gemini-3.5-flash-lite with bounded concurrency and retry backoff, checkpoints
all raw predictions to JSONL for resumability, and exports:
  - auto_accepted_labels.csv (ready for classifier training)
  - review_queue.csv         (flagged for human verification)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import random
import threading
import time
from pathlib import Path
from typing import Literal

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

TRANSIENT_STATUS_CODES = {500, 502, 503, 504}
RATE_LIMITED_STATUS_CODE = 429
RATE_LIMIT_COOLDOWN_SEC = 60.0
MAX_CONSECUTIVE_RATE_LIMITS = 5

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("roadwatch.prelabel")

SeverityLabel = Literal["low", "medium", "high", "ungradable"]
DamageClass = Literal[
    "longitudinal_crack",
    "transverse_crack",
    "alligator_crack",
    "pothole",
    "trash_pile",
    "drainage_issues",
    "damaged_infrastructure",
]

class AllKeysExhaustedError(RuntimeError):
    """Raised when every API key has exhausted its quota."""


def load_api_keys() -> list[str]:
    """Read comma-separated keys from GEMINI_API_KEYS, falling back to GEMINI_API_KEY."""
    load_dotenv(override=True)
    raw_keys = os.environ.get("GEMINI_API_KEYS") or os.environ.get("GEMINI_API_KEY", "")
    keys = [key.strip() for key in raw_keys.split(",") if key.strip()]
    if not keys:
        raise ValueError("GEMINI_API_KEYS must be set in .env or the environment.")
    return list(dict.fromkeys(keys))


class ApiKeyPool:
    """Serves Gemini clients round-robin, cooling down rate-limited keys."""

    def __init__(self, api_keys: list[str]) -> None:
        self._clients = [
            genai.Client(
                api_key=key,
                http_options=types.HttpOptions(api_version="v1beta"),
            )
            for key in api_keys
        ]
        self._cooldown_until = [0.0] * len(self._clients)
        self._consecutive_rate_limits = [0] * len(self._clients)
        self._next_index = 0
        self._lock = threading.Lock()

    def acquire_client(self) -> tuple[int, genai.Client]:
        while True:
            with self._lock:
                index, wait_sec = self._select_ready_key()
            if index is not None:
                return index, self._clients[index]
            time.sleep(wait_sec)

    def mark_rate_limited(self, index: int) -> None:
        with self._lock:
            now = time.monotonic()
            if self._cooldown_until[index] > now:
                return  # same burst already counted
            self._consecutive_rate_limits[index] += 1
            self._cooldown_until[index] = now + RATE_LIMIT_COOLDOWN_SEC
            strikes = self._consecutive_rate_limits[index]
        logger.warning(
            "API key #%d rate-limited (strike %d/%d); cooling down %.0fs",
            index + 1,
            strikes,
            MAX_CONSECUTIVE_RATE_LIMITS,
            RATE_LIMIT_COOLDOWN_SEC,
        )

    def mark_success(self, index: int) -> None:
        with self._lock:
            self._consecutive_rate_limits[index] = 0

    def _is_exhausted(self, index: int) -> bool:
        return self._consecutive_rate_limits[index] >= MAX_CONSECUTIVE_RATE_LIMITS

    def _select_ready_key(self) -> tuple[int | None, float]:
        """Return (key index, 0) if one is ready, else (None, seconds to wait)."""
        live_indices = [
            index for index in range(len(self._clients)) if not self._is_exhausted(index)
        ]
        if not live_indices:
            raise AllKeysExhaustedError("Every API key has exhausted its quota.")

        now = time.monotonic()
        for _ in range(len(self._clients)):
            index = self._next_index
            self._next_index = (index + 1) % len(self._clients)
            if index in live_indices and self._cooldown_until[index] <= now:
                return index, 0.0

        soonest_ready = min(self._cooldown_until[index] for index in live_indices)
        return None, max(0.0, soonest_ready - now)

PROMPT_TEMPLATE = """You are a municipal road-and-civic infrastructure inspection assistant.
Assess the physical severity of the detected issue shown in the image crop.

Detected class: {class_name}

General severity tiers:
- "low": Minor issue with negligible safety, sanitation, or traffic impact; routine monitoring or standard scheduled cleanup suffices.
- "medium": Moderate deterioration, accumulation, or obstruction requiring scheduled maintenance or municipal crew dispatch.
- "high": Severe hazard, large-scale accumulation/blockage, or structural failure posing an immediate safety, health, or traffic risk.
- "ungradable": Image crop is too blurry, dark, occluded, or lacks sufficient surrounding context to judge severity reliably.

Domain-specific calibration rules (apply the rule matching '{class_name}'):
1. Road pavement defects (longitudinal_crack, transverse_crack, alligator_crack, pothole):
   - "low": Shallow hairline cracking or minor surface wear with intact surrounding pavement. Do NOT classify intact hairline alligator cracking as "medium" unless visible fragmentation, spalling, or edge breakup is present.
   - "medium": Noticeable crack width, interconnected block fragmentation, moderate spalling, or a shallow pothole.
   - "high": Deep pothole, severe rutting/spalling, or exposed road base layer.
2. Sanitation accumulation (trash_pile) — judge strictly by pile volume, spread, and obstruction (ignore trash material type):
   - "low": Scattered loose litter or 1–2 small bags confined to a curb/corner without blocking pedestrian or vehicle paths.
   - "medium": Distinct multi-bag heap or localized dumped debris pile encroaching on a sidewalk, verge, or curb lane.
   - "high": Massive illegal dumping mound or overflowing waste heap spilling into a roadway lane, blocking pedestrian passage, or obstructing a drain/intersection.
3. Water and drainage (drainage_issues):
   - "low": Intact, non-overflowing drain opening or minor standing puddle with clear flow.
   - "medium": Partially blocked/damaged drain grate, uncovered open channel/manhole off the main travel lane, or localized waterlogging.
   - "high": Active sewage/drainage overflow, deep roadway flooding, or an uncovered/collapsed manhole in an active traffic or pedestrian path.
4. Non-drainage municipal infrastructure (damaged_infrastructure):
   - "low": Cosmetic rust, minor surface dent, or tilted sign/barrier that remains structurally intact and clear of traffic.
   - "medium": Bent guardrail/barrier, damaged utility box, or leaning pole/sign requiring scheduled repair.
   - "high": Fallen pole/sign, exposed live electrical wiring, or collapsed barrier obstructing a roadway or sidewalk.

Review escalation rule:
- Set "needs_review" to true if visual cues are borderline or crop context is too tight to judge scale/obstruction confidently.
"""


class SeverityAssessment(BaseModel):
    """Validated structured output returned by the teacher VLM."""

    severity: SeverityLabel = Field(
        description="Assessed severity tier: low, medium, high, or ungradable."
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Model confidence score between 0.0 and 1.0.",
    )
    needs_review: bool = Field(
        description="True when human reviewer verification is recommended."
    )
    visual_evidence: list[str] = Field(
        description="Concise observable visual cues supporting the severity rating."
    )
    reason: str = Field(
        description="One-sentence engineering rationale for the assigned severity."
    )


class VLMTeacherLabeler:
    """Offline teacher labeler around gemini-3.5-flash-lite."""

    def __init__(
        self,
        model_id: str = "gemini-3.5-flash-lite",
        api_keys: list[str] | None = None,
        min_crop_px: int = 32,
        review_confidence_threshold: float = 0.75,
        max_retries: int = 4,
        base_backoff_sec: float = 1.5,
        max_backoff_sec: float = 20.0,
    ) -> None:
        self.model_id = model_id
        self.min_crop_px = min_crop_px
        self.review_confidence_threshold = review_confidence_threshold
        self.max_retries = max_retries
        self.base_backoff_sec = base_backoff_sec
        self.max_backoff_sec = max_backoff_sec
        self.key_pool = ApiKeyPool(api_keys or load_api_keys())

    def _generate_with_retry(
        self,
        prompt: str,
        img: Image.Image,
    ) -> tuple[types.GenerateContentResponse, int]:
        """Generate with a ready key; on 429 cool that key down and rotate."""
        while True:
            key_index, client = self.key_pool.acquire_client()
            try:
                result = self._generate_with_backoff(client, prompt, img)
            except genai_errors.APIError as exc:
                if getattr(exc, "code", None) != RATE_LIMITED_STATUS_CODE:
                    raise
                self.key_pool.mark_rate_limited(key_index)
                continue
            self.key_pool.mark_success(key_index)
            return result
        
    def _generate_with_backoff(
        self,
        client: genai.Client,
        prompt: str,
        img: Image.Image,
    ) -> tuple[types.GenerateContentResponse, int]:
        """Call Gemini generate_content with exponential backoff + jitter on 5xx."""
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = client.models.generate_content(
                    model=self.model_id,
                    contents=[prompt, img],
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        max_output_tokens=512,
                        response_mime_type="application/json",
                        response_schema=SeverityAssessment,
                    ),
                )
                return response, attempt
            except genai_errors.APIError as exc:
                last_exc = exc
                status_code = getattr(exc, "code", None)
                if status_code not in TRANSIENT_STATUS_CODES or attempt >= self.max_retries:
                    raise

                delay = min(
                    self.max_backoff_sec,
                    self.base_backoff_sec * (2**attempt) + random.uniform(0.0, 0.5),
                )
                logger.warning(
                    "Transient APIError (%s) on attempt %d/%d; retrying in %.2fs",
                    status_code,
                    attempt + 1,
                    self.max_retries + 1,
                    delay,
                )
                time.sleep(delay)

        raise RuntimeError(f"Exhausted {self.max_retries} retries") from last_exc

    def label_crop(self, row: dict[str, str]) -> dict[str, object]:
        """Label a single crop row and return a flat record for JSONL/CSV export."""
        object_id = str(row["object_id"])
        class_name = str(row["class_name"])
        crop_path = str(row["crop_path"])

        base_record: dict[str, object] = {
            "object_id": object_id,
            "class_name": class_name,
            "crop_path": crop_path,
            "teacher_model": self.model_id,
        }

        try:
            with Image.open(crop_path) as raw_img:
                rgb_img = raw_img.convert("RGB")
                width, height = rgb_img.size

                # 1. Pre-inference 32x32px resolution gate
                if width < self.min_crop_px or height < self.min_crop_px:
                    return {
                        **base_record,
                        "status": "ok",
                        "severity": "ungradable",
                        "confidence": 1.0,
                        "needs_review": True,
                        "review_reason": f"resolution_below_{self.min_crop_px}px ({width}x{height})",
                        "visual_evidence": f"Crop resolution {width}x{height}px below {self.min_crop_px}px minimum",
                        "reason": "Crop resolution is too small for reliable visual severity grading.",
                        "latency_ms": 0.0,
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "retries_used": 0,
                        "skipped_api_call": True,
                    }

                # 2. Teacher VLM call
                prompt = PROMPT_TEMPLATE.format(class_name=class_name)
                t0 = time.perf_counter()
                response, retries_used = self._generate_with_retry(prompt, rgb_img)
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        except (FileNotFoundError, UnidentifiedImageError, OSError) as exc:
            return {
                **base_record,
                "status": "error",
                "severity": "ungradable",
                "confidence": 0.0,
                "needs_review": True,
                "review_reason": f"invalid_image: {exc}",
                "visual_evidence": "",
                "reason": "",
                "latency_ms": 0.0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "retries_used": 0,
                "skipped_api_call": True,
            }
        except AllKeysExhaustedError:
            raise
        except Exception as exc:
            return {
                **base_record,
                "status": "error",
                "severity": "ungradable",
                "confidence": 0.0,
                "needs_review": True,
                "review_reason": f"api_error: {exc}",
                "visual_evidence": "",
                "reason": "",
                "latency_ms": 0.0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "retries_used": self.max_retries,
                "skipped_api_call": False,
            }

        assessment = SeverityAssessment.model_validate_json(response.text)

        # 3. Escalation rules for human review queue
        review_reasons: list[str] = []
        if assessment.severity == "ungradable":
            review_reasons.append("predicted_ungradable")
        if assessment.confidence < self.review_confidence_threshold:
            review_reasons.append(
                f"low_confidence ({assessment.confidence:.2f} < {self.review_confidence_threshold:.2f})"
            )
        if assessment.needs_review and not review_reasons:
            review_reasons.append("model_flagged_needs_review")

        needs_review = len(review_reasons) > 0
        usage = getattr(response, "usage_metadata", None)

        return {
            **base_record,
            "status": "ok",
            "severity": assessment.severity,
            "confidence": assessment.confidence,
            "needs_review": needs_review,
            "review_reason": "; ".join(review_reasons) if review_reasons else "auto_accepted",
            "visual_evidence": " | ".join(assessment.visual_evidence),
            "reason": assessment.reason,
            "latency_ms": latency_ms,
            "prompt_tokens": int(getattr(usage, "prompt_token_count", 0) or 0),
            "completion_tokens": int(getattr(usage, "candidates_token_count", 0) or 0),
            "retries_used": retries_used,
            "skipped_api_call": False,
        }


def load_manifest(input_path: Path, default_class: str | None = None) -> pd.DataFrame:
    """Load crops from a CSV manifest or scan a directory of images."""
    if input_path.is_file():
        df = pd.read_csv(input_path)
        required = {"object_id", "class_name", "crop_path"}
        missing = required - set(df.columns)
        if missing:
            raise ValueError(f"Input manifest {input_path} is missing required columns: {missing}")
        return df[["object_id", "class_name", "crop_path"]].copy()

    if input_path.is_dir():
        exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
        rows = []
        for img_file in sorted(input_path.rglob("*")):
            if img_file.suffix.lower() in exts:
                inferred_class = default_class or img_file.parent.name
                rows.append(
                    {
                        "object_id": img_file.stem,
                        "class_name": inferred_class,
                        "crop_path": str(img_file),
                    }
                )
        if not rows:
            raise ValueError(f"No image files found under directory: {input_path}")
        return pd.DataFrame(rows)

    raise FileNotFoundError(f"Input path does not exist: {input_path}")


async def run_prelabeling(
    manifest_df: pd.DataFrame,
    output_dir: Path,
    labeler: VLMTeacherLabeler,
    concurrency: int = 4,
    resume: bool = True,
) -> None:
    """Process all crops concurrently, checkpoint to JSONL, and split output CSVs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = output_dir / "raw_teacher_predictions.jsonl"

    completed_records: dict[str, dict[str, object]] = {}
    if resume and jsonl_path.exists():
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("status") == "ok":
                    completed_records[str(rec["object_id"])] = rec
        logger.info("Resuming: loaded %d already-completed crops from %s", len(completed_records), jsonl_path)

    pending_rows = [
        row
        for row in manifest_df.to_dict(orient="records")
        if str(row["object_id"]) not in completed_records
    ]
    logger.info(
        "Total crops: %d | Already done: %d | Remaining to label: %d (concurrency=%d)",
        len(manifest_df),
        len(completed_records),
        len(pending_rows),
        concurrency,
    )

    semaphore = asyncio.Semaphore(max(1, concurrency))
    write_lock = asyncio.Lock()
    all_keys_exhausted = asyncio.Event()

    async def _process_one(idx: int, row: dict[str, str]) -> None:
        if all_keys_exhausted.is_set():
            return
        async with semaphore:
            if all_keys_exhausted.is_set():
                return
            try:
                record = await asyncio.to_thread(labeler.label_crop, row)
            except AllKeysExhaustedError:
                all_keys_exhausted.set()
                return
        async with write_lock:
            completed_records[str(record["object_id"])] = record
            with open(jsonl_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            if idx % 10 == 0 or idx == len(pending_rows):
                logger.info(
                    "Progress: %d/%d new crops processed (latest: %s -> %s, review=%s)",
                    idx,
                    len(pending_rows),
                    record["object_id"],
                    record["severity"],
                    record["needs_review"],
                )

    if pending_rows:
        await asyncio.gather(
            *(_process_one(i, row) for i, row in enumerate(pending_rows, 1))
        )

    if all_keys_exhausted.is_set():
        logger.warning(
            "All API keys exhausted. Progress is saved. Re-run the same command after the quota reset."
        )
    if not completed_records:
        return
    ordered_records = [
        completed_records[str(oid)]
        for oid in manifest_df["object_id"]
        if str(oid) in completed_records
    ]
    all_df = pd.DataFrame(ordered_records)
    all_path = output_dir / "all_teacher_predictions.csv"
    all_df.to_csv(all_path, index=False)

    auto_mask = (
        (all_df["status"] == "ok")
        & (~all_df["needs_review"].astype(bool))
        & (all_df["severity"].isin(["low", "medium", "high"]))
    )
    auto_df = all_df[auto_mask].copy()
    review_df = all_df[~auto_mask].copy()

    review_df["human_verified_severity"] = ""
    review_df["human_notes"] = ""

    auto_path = output_dir / "auto_accepted_labels.csv"
    review_path = output_dir / "review_queue.csv"
    auto_df.to_csv(auto_path, index=False)
    review_df.to_csv(review_path, index=False)

    logger.info("=== Pre-Labeling Complete ===")
    logger.info("All predictions:        %s (%d rows)", all_path, len(all_df))
    logger.info("Auto-accepted training: %s (%d rows)", auto_path, len(auto_df))
    logger.info("Human review queue:     %s (%d rows)", review_path, len(review_df))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Offline VLM pre-labeling CLI for RoadWatch severity dataset generation."
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Path to unlabeled manifest CSV (columns: object_id, class_name, crop_path) or image folder.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("ml/data/prelabeled_severity"),
        help="Directory to write raw_teacher_predictions.jsonl, auto_accepted_labels.csv, and review_queue.csv.",
    )
    parser.add_argument(
        "--default-class",
        type=str,
        default=None,
        help="Fallback class_name if --input is a flat image folder without class subfolders.",
    )
    parser.add_argument(
        "--confidence-threshold",
        type=float,
        default=0.75,
        help="Minimum confidence required for auto-acceptance (default: 0.75).",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=4,
        help="Maximum concurrent Gemini API workers (default: 4).",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Ignore existing raw_teacher_predictions.jsonl and re-label from scratch.",
    )
    args = parser.parse_args()

    manifest_df = load_manifest(args.input, default_class=args.default_class)
    labeler = VLMTeacherLabeler(review_confidence_threshold=args.confidence_threshold)
    asyncio.run(
        run_prelabeling(
            manifest_df=manifest_df,
            output_dir=args.output_dir,
            labeler=labeler,
            concurrency=args.concurrency,
            resume=not args.no_resume,
        )
    )


if __name__ == "__main__":
    main()