"""RoadWatch Production VLM Road-Damage Severity Assessment Service & FastAPI Router."""

from __future__ import annotations

import asyncio
import io
import logging
import os
import random
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

logger = logging.getLogger("roadwatch.vlm_service")

SeverityLabel = Literal["low", "medium", "high", "ungradable"]
DamageClass = Literal[
    "alligator_crack",
    "damaged_infrastructure",
    "longitudinal_crack",
    "pothole",
    "transverse_crack",
]

TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_BATCH_ITEMS = 25

PROMPT_TEMPLATE = """You are a municipal road-infrastructure inspection assistant.
Assess the physical severity of the detected road defect shown in the image crop.

Detected defect class: {class_name}

Classification rules:
- "low": Minor surface wear or shallow hairline cracking with intact surrounding pavement and negligible ride or safety impact.
- "medium": Moderate structural deterioration (e.g., noticeable crack width, interconnected block formation, moderate spalling, or shallow pothole) requiring scheduled maintenance.
- "high": Severe structural failure (e.g., deep pothole, severe spalling/rutting, exposed base layer, or major infrastructure collapse) posing an immediate traffic hazard.
- "ungradable": Image crop is too blurry, dark, occluded, or lacks sufficient surrounding context to judge severity reliably.

Calibration guidance:
- Do not classify intact hairline alligator cracking as "medium" unless visible fragmentation, spalling, or edge breakup is present.
- Set "needs_review" to true if visual cues are borderline or crop context is limited.
"""


class SeverityAssessment(BaseModel):
    """Validated structured output returned by the VLM severity service."""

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


class InferenceMetadata(BaseModel):
    """Operational telemetry returned alongside the severity prediction."""

    model_id: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    retries_used: int = 0
    skipped_api_call: bool = False


class AssessmentResponse(BaseModel):
    """Combined API response payload for /assess-severity."""

    class_name: str
    assessment: SeverityAssessment
    telemetry: InferenceMetadata


class BatchItemResult(BaseModel):
    """Per-detection outcome inside /assess-severity/batch."""

    index: int
    filename: str
    class_name: str
    status: Literal["ok", "error"]
    assessment: SeverityAssessment | None = None
    telemetry: InferenceMetadata | None = None
    error: str | None = None


class BatchAssessmentResponse(BaseModel):
    """Aggregated response payload for /assess-severity/batch."""

    total_items: int
    succeeded: int
    failed: int
    max_concurrency: int
    wall_time_ms: float
    total_prompt_tokens: int
    total_completion_tokens: int
    results: list[BatchItemResult]


class TransientVLMError(RuntimeError):
    """Raised when transient 429/503 API errors persist after all retry attempts."""


class RoadWatchSeverityService:
    """Production wrapper around gemini-3.5-flash-lite for road-damage triage."""

    def __init__(
        self,
        model_id: str = "gemini-3.5-flash-lite",
        api_key: str | None = None,
        min_crop_px: int = 32,
        review_confidence_threshold: float = 0.75,
        max_retries: int = 4,
        base_backoff_sec: float = 1.5,
        max_backoff_sec: float = 20.0,
        default_batch_concurrency: int = 4,
    ) -> None:
        load_dotenv(override=True)
        resolved_key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
        if not resolved_key:
            raise ValueError("GEMINI_API_KEY must be set in the environment or passed explicitly.")

        self.model_id = model_id
        self.min_crop_px = min_crop_px
        self.review_confidence_threshold = review_confidence_threshold
        self.max_retries = max_retries
        self.base_backoff_sec = base_backoff_sec
        self.max_backoff_sec = max_backoff_sec
        self.default_batch_concurrency = default_batch_concurrency

        self.client = genai.Client(
            api_key=resolved_key,
            http_options=types.HttpOptions(api_version="v1beta"),
        )

    def _generate_with_retry(
        self,
        prompt: str,
        img: Image.Image,
    ) -> tuple[types.GenerateContentResponse, int]:
        """Call Gemini generate_content with exponential backoff + jitter on 429/503."""
        last_exc: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                response = self.client.models.generate_content(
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
                    "Transient Gemini APIError (%s) on attempt %d/%d; retrying in %.2fs",
                    status_code,
                    attempt + 1,
                    self.max_retries + 1,
                    delay,
                )
                time.sleep(delay)

        raise TransientVLMError(f"Exhausted {self.max_retries} retries") from last_exc

    def assess_pil_image(
        self,
        img: Image.Image,
        class_name: DamageClass | str,
    ) -> tuple[SeverityAssessment, InferenceMetadata]:
        """Assess severity on an in-memory PIL image."""
        rgb_img = img.convert("RGB")
        width, height = rgb_img.size

        if width < self.min_crop_px or height < self.min_crop_px:
            assessment = SeverityAssessment(
                severity="ungradable",
                confidence=1.0,
                needs_review=True,
                visual_evidence=[
                    f"Crop resolution {width}x{height}px below {self.min_crop_px}px minimum"
                ],
                reason="Crop resolution is too small for reliable visual severity grading.",
            )
            meta = InferenceMetadata(
                model_id=self.model_id,
                latency_ms=0.0,
                prompt_tokens=0,
                completion_tokens=0,
                retries_used=0,
                skipped_api_call=True,
            )
            return assessment, meta

        prompt = PROMPT_TEMPLATE.format(class_name=class_name)
        t0 = time.perf_counter()
        try:
            response, retries_used = self._generate_with_retry(prompt, rgb_img)
        except genai_errors.APIError as exc:
            if getattr(exc, "code", None) in TRANSIENT_STATUS_CODES:
                raise TransientVLMError(str(exc)) from exc
            raise
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        assessment = SeverityAssessment.model_validate_json(response.text)
        if (
            assessment.severity == "ungradable"
            or assessment.confidence < self.review_confidence_threshold
        ):
            assessment.needs_review = True

        usage = getattr(response, "usage_metadata", None)
        meta = InferenceMetadata(
            model_id=self.model_id,
            latency_ms=latency_ms,
            prompt_tokens=int(getattr(usage, "prompt_token_count", 0) or 0),
            completion_tokens=int(getattr(usage, "candidates_token_count", 0) or 0),
            retries_used=retries_used,
        )
        return assessment, meta

    def assess_crop(
        self,
        image_path: str | Path,
        class_name: DamageClass | str,
    ) -> tuple[SeverityAssessment, InferenceMetadata]:
        """Assess severity from a local file path."""
        with Image.open(image_path) as img:
            return self.assess_pil_image(img, class_name)

    def assess_bytes(
        self,
        image_bytes: bytes,
        class_name: DamageClass | str,
    ) -> tuple[SeverityAssessment, InferenceMetadata]:
        """Assess severity from raw image bytes (used by FastAPI file uploads)."""
        with Image.open(io.BytesIO(image_bytes)) as img:
            return self.assess_pil_image(img, class_name)

    async def assess_batch_bytes(
        self,
        items: list[tuple[str, bytes, DamageClass | str]],
        max_concurrency: int | None = None,
    ) -> BatchAssessmentResponse:
        """Process multiple (filename, image_bytes, class_name) crops with bounded concurrency."""
        limit = max(1, max_concurrency or self.default_batch_concurrency)
        semaphore = asyncio.Semaphore(limit)
        t0 = time.perf_counter()

        async def _worker(
            idx: int,
            filename: str,
            raw_bytes: bytes,
            cls_name: DamageClass | str,
        ) -> BatchItemResult:
            if not raw_bytes:
                return BatchItemResult(
                    index=idx,
                    filename=filename,
                    class_name=str(cls_name),
                    status="error",
                    error="Uploaded image file is empty.",
                )

            async with semaphore:
                try:
                    assessment, telemetry = await run_in_threadpool(
                        self.assess_bytes, raw_bytes, cls_name
                    )
                    return BatchItemResult(
                        index=idx,
                        filename=filename,
                        class_name=str(cls_name),
                        status="ok",
                        assessment=assessment,
                        telemetry=telemetry,
                    )
                except (UnidentifiedImageError, OSError) as exc:
                    return BatchItemResult(
                        index=idx,
                        filename=filename,
                        class_name=str(cls_name),
                        status="error",
                        error=f"Invalid image file: {exc}",
                    )
                except TransientVLMError as exc:
                    return BatchItemResult(
                        index=idx,
                        filename=filename,
                        class_name=str(cls_name),
                        status="error",
                        error=f"Upstream VLM temporarily unavailable after retries: {exc}",
                    )
                except Exception as exc:
                    return BatchItemResult(
                        index=idx,
                        filename=filename,
                        class_name=str(cls_name),
                        status="error",
                        error=f"Unexpected inference failure: {exc}",
                    )

        results = list(
            await asyncio.gather(
                *(
                    _worker(idx, fname, raw_bytes, cls_name)
                    for idx, (fname, raw_bytes, cls_name) in enumerate(items)
                )
            )
        )
        wall_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        succeeded = sum(1 for r in results if r.status == "ok")
        failed = len(results) - succeeded
        total_prompt = sum(r.telemetry.prompt_tokens for r in results if r.telemetry)
        total_completion = sum(r.telemetry.completion_tokens for r in results if r.telemetry)

        return BatchAssessmentResponse(
            total_items=len(results),
            succeeded=succeeded,
            failed=failed,
            max_concurrency=limit,
            wall_time_ms=wall_time_ms,
            total_prompt_tokens=total_prompt,
            total_completion_tokens=total_completion,
            results=results,
        )


# --- FastAPI Application & Routes ---

_service: RoadWatchSeverityService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _service
    _service = RoadWatchSeverityService()
    yield
    _service = None


app = FastAPI(
    title="RoadWatch VLM Severity API",
    version="1.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str]:
    """Readiness probe returning active VLM model configuration."""
    return {
        "status": "ok",
        "model_id": _service.model_id if _service else "uninitialized",
    }


@app.post("/assess-severity", response_model=AssessmentResponse)
async def assess_severity(
    file: UploadFile = File(..., description="Cropped road-damage image (JPEG/PNG/WEBP)"),
    class_name: DamageClass = Form(..., description="Upstream detector damage class"),
) -> AssessmentResponse:
    """Assess road-damage severity for a single uploaded defect crop."""
    if _service is None:
        raise HTTPException(status_code=503, detail="VLM service is not initialized.")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")

    try:
        assessment, telemetry = await run_in_threadpool(
            _service.assess_bytes, raw_bytes, class_name
        )
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {exc}") from exc
    except TransientVLMError as exc:
        raise HTTPException(
            status_code=503,
            detail="Upstream VLM temporarily unavailable after retries.",
            headers={"Retry-After": "10"},
        ) from exc

    return AssessmentResponse(
        class_name=class_name,
        assessment=assessment,
        telemetry=telemetry,
    )


@app.post("/assess-severity/batch", response_model=BatchAssessmentResponse)
async def assess_severity_batch(
    files: list[UploadFile] = File(..., description="Multiple cropped defect images from a frame"),
    class_names: list[DamageClass] = Form(
        ..., description="Ordered detector damage classes matching each uploaded file"
    ),
    max_concurrency: int = Form(
        4, ge=1, le=10, description="Maximum concurrent VLM calls for this batch"
    ),
) -> BatchAssessmentResponse:
    """Assess road-damage severity for multiple detections from a single frame."""
    if _service is None:
        raise HTTPException(status_code=503, detail="VLM service is not initialized.")

    if not files:
        raise HTTPException(status_code=400, detail="At least one image file is required.")

    if len(files) > MAX_BATCH_ITEMS:
        raise HTTPException(
            status_code=400,
            detail=f"Batch size {len(files)} exceeds maximum allowed ({MAX_BATCH_ITEMS}).",
        )

    if len(files) != len(class_names):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Mismatch between files ({len(files)}) and class_names ({len(class_names)}). "
                "Provide one class_name form field per uploaded file."
            ),
        )

    payloads: list[tuple[str, bytes, DamageClass | str]] = []
    for upload, cls_name in zip(files, class_names):
        raw_bytes = await upload.read()
        payloads.append((upload.filename or "unnamed_crop", raw_bytes, cls_name))

    return await _service.assess_batch_bytes(payloads, max_concurrency=max_concurrency)