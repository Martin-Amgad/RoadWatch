"""Unit tests for RoadWatch VLM Severity Service and FastAPI endpoint."""

from __future__ import annotations

import io
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
from PIL import Image

import ml.vlm.roadwatch_vlm_service as vlm_mod
from ml.vlm.roadwatch_vlm_service import (
    RoadWatchSeverityService,
    TransientVLMError,
    app,
)


def _make_png_bytes(width: int = 64, height: int = 64, color: tuple[int, int, int] = (90, 90, 90)) -> bytes:
    """Create an in-memory RGB PNG image."""
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _mock_gemini_response(
    severity: str = "medium",
    confidence: float = 0.88,
    needs_review: bool = False,
    visual_evidence: list[str] | None = None,
    reason: str = "Moderate surface deterioration observed.",
    prompt_tokens: int = 1200,
    completion_tokens: int = 75,
) -> SimpleNamespace:
    """Build a lightweight mock matching google.genai.types.GenerateContentResponse."""
    payload = {
        "severity": severity,
        "confidence": confidence,
        "needs_review": needs_review,
        "visual_evidence": visual_evidence or ["interconnected cracks", "edge wear"],
        "reason": reason,
    }
    return SimpleNamespace(
        text=json.dumps(payload),
        usage_metadata=SimpleNamespace(
            prompt_token_count=prompt_tokens,
            candidates_token_count=completion_tokens,
        ),
    )


def _make_api_error(code: int, message: str = "Simulated API error") -> genai_errors.APIError:
    """Instantiate google.genai.errors.APIError across SDK versions."""
    try:
        err = genai_errors.APIError(code, {"error": {"message": message}})
    except TypeError:
        err = genai_errors.APIError(message)
    err.code = code
    return err


@pytest.fixture
def service() -> RoadWatchSeverityService:
    """Instantiate RoadWatchSeverityService with a mocked genai.Client."""
    with patch("ml.vlm.roadwatch_vlm_service.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        svc = RoadWatchSeverityService(
            api_key="test-fake-key",
            min_crop_px=32,
            review_confidence_threshold=0.75,
            max_retries=3,
            base_backoff_sec=1.0,
            max_backoff_sec=10.0,
        )
        yield svc


# ---------------------------------------------------------------------------
# 1. Pre-Inference 32x32px Resolution Gate
# ---------------------------------------------------------------------------


def test_resolution_gate_skips_api_for_tiny_crop(service: RoadWatchSeverityService) -> None:
    tiny_bytes = _make_png_bytes(width=24, height=31)

    assessment, meta = service.assess_bytes(tiny_bytes, class_name="pothole")

    assert assessment.severity == "ungradable"
    assert assessment.confidence == 1.0
    assert assessment.needs_review is True
    assert "24x31px" in assessment.visual_evidence[0]
    assert meta.skipped_api_call is True
    assert meta.prompt_tokens == 0
    service.client.models.generate_content.assert_not_called()


def test_resolution_gate_allows_exact_32x32_crop(service: RoadWatchSeverityService) -> None:
    valid_bytes = _make_png_bytes(width=32, height=32)
    service.client.models.generate_content.return_value = _mock_gemini_response(
        severity="low", confidence=0.91, needs_review=False
    )

    assessment, meta = service.assess_bytes(valid_bytes, class_name="transverse_crack")

    assert assessment.severity == "low"
    assert assessment.needs_review is False
    assert meta.skipped_api_call is False
    assert meta.prompt_tokens == 1200
    assert meta.completion_tokens == 75
    service.client.models.generate_content.assert_called_once()


# ---------------------------------------------------------------------------
# 2. Confidence & Ungradable Escalation Policy
# ---------------------------------------------------------------------------


def test_low_confidence_escalates_needs_review(service: RoadWatchSeverityService) -> None:
    img_bytes = _make_png_bytes(64, 64)
    # Model sets needs_review=False, but confidence (0.62) < threshold (0.75)
    service.client.models.generate_content.return_value = _mock_gemini_response(
        severity="medium", confidence=0.62, needs_review=False
    )

    assessment, _ = service.assess_bytes(img_bytes, class_name="alligator_crack")

    assert assessment.severity == "medium"
    assert assessment.confidence == 0.62
    assert assessment.needs_review is True


def test_ungradable_always_escalates_needs_review(service: RoadWatchSeverityService) -> None:
    img_bytes = _make_png_bytes(64, 64)
    service.client.models.generate_content.return_value = _mock_gemini_response(
        severity="ungradable", confidence=0.95, needs_review=False
    )

    assessment, _ = service.assess_bytes(img_bytes, class_name="damaged_infrastructure")

    assert assessment.severity == "ungradable"
    assert assessment.needs_review is True


# ---------------------------------------------------------------------------
# 3. Exponential Backoff on Transient 429 / 503 Errors
# ---------------------------------------------------------------------------


def test_exponential_backoff_recovers_from_429_and_503(service: RoadWatchSeverityService) -> None:
    img_bytes = _make_png_bytes(64, 64)
    service.client.models.generate_content.side_effect = [
        _make_api_error(429, "Rate limit exceeded"),
        _make_api_error(503, "Service temporarily unavailable"),
        _mock_gemini_response(severity="high", confidence=0.93, needs_review=False),
    ]

    with (
        patch("ml.vlm.roadwatch_vlm_service.time.sleep") as mock_sleep,
        patch("ml.vlm.roadwatch_vlm_service.random.uniform", return_value=0.1),
    ):
        assessment, meta = service.assess_bytes(img_bytes, class_name="pothole")

    assert assessment.severity == "high"
    assert meta.retries_used == 2
    assert service.client.models.generate_content.call_count == 3
    # Attempt 0 delay: 1.0 * 2^0 + 0.1 = 1.1s; Attempt 1 delay: 1.0 * 2^1 + 0.1 = 2.1s
    delays = [call.args[0] for call in mock_sleep.call_args_list]
    assert delays == pytest.approx([1.1, 2.1])


def test_non_transient_401_error_fails_immediately_without_retry(
    service: RoadWatchSeverityService,
) -> None:
    img_bytes = _make_png_bytes(64, 64)
    service.client.models.generate_content.side_effect = _make_api_error(401, "API key invalid")

    with patch("ml.vlm.roadwatch_vlm_service.time.sleep") as mock_sleep:
        with pytest.raises(genai_errors.APIError):
            service.assess_bytes(img_bytes, class_name="longitudinal_crack")

    assert service.client.models.generate_content.call_count == 1
    mock_sleep.assert_not_called()


def test_exhausted_retries_raises_transient_vlm_error(service: RoadWatchSeverityService) -> None:
    img_bytes = _make_png_bytes(64, 64)
    # max_retries=3 -> 4 total attempts (initial + 3 retries)
    service.client.models.generate_content.side_effect = _make_api_error(503, "Overloaded")

    with (
        patch("ml.vlm.roadwatch_vlm_service.time.sleep") as mock_sleep,
        patch("ml.vlm.roadwatch_vlm_service.random.uniform", return_value=0.0),
    ):
        with pytest.raises(TransientVLMError):
            service.assess_bytes(img_bytes, class_name="pothole")

    assert service.client.models.generate_content.call_count == 4
    delays = [call.args[0] for call in mock_sleep.call_args_list]
    assert delays == pytest.approx([1.0, 2.0, 4.0])


# ---------------------------------------------------------------------------
# 4. FastAPI /assess-severity Endpoint Tests
# ---------------------------------------------------------------------------


def test_fastapi_assess_severity_success(service: RoadWatchSeverityService) -> None:
    service.client.models.generate_content.return_value = _mock_gemini_response(
        severity="medium", confidence=0.84, needs_review=False
    )
    img_bytes = _make_png_bytes(64, 64)

    with patch.object(vlm_mod, "_service", service):
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post(
            "/assess-severity",
            data={"class_name": "pothole"},
            files={"file": ("crop.png", img_bytes, "image/png")},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["class_name"] == "pothole"
    assert body["assessment"]["severity"] == "medium"
    assert body["assessment"]["needs_review"] is False
    assert body["telemetry"]["model_id"] == "gemini-3.5-flash-lite"


def test_fastapi_assess_severity_rejects_corrupt_image(service: RoadWatchSeverityService) -> None:
    with patch.object(vlm_mod, "_service", service):
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post(
            "/assess-severity",
            data={"class_name": "pothole"},
            files={"file": ("bad.png", b"not-an-image", "image/png")},
        )

    assert resp.status_code == 400
    assert "Invalid image file" in resp.json()["detail"]


def test_fastapi_assess_severity_returns_503_on_upstream_outage(
    service: RoadWatchSeverityService,
) -> None:
    service.client.models.generate_content.side_effect = _make_api_error(503, "High demand")
    img_bytes = _make_png_bytes(64, 64)

    with (
        patch.object(vlm_mod, "_service", service),
        patch("ml.vlm.roadwatch_vlm_service.time.sleep"),
    ):
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post(
            "/assess-severity",
            data={"class_name": "alligator_crack"},
            files={"file": ("crop.png", img_bytes, "image/png")},
        )

    assert resp.status_code == 503
    assert resp.headers.get("Retry-After") == "10"