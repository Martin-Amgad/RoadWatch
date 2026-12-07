"""Unit tests for the offline VLM teacher pre-labeling CLI."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from google.genai import errors as genai_errors
from PIL import Image

from ml.vlm.prelabel_dataset import (
    VLMTeacherLabeler,
    load_manifest,
    run_prelabeling,
)


def _write_png(path: Path, width: int = 64, height: int = 64) -> Path:
    """Write a solid RGB PNG image to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (width, height), color=(110, 110, 110)).save(path, format="PNG")
    return path


def _mock_gemini_response(
    severity: str = "low",
    confidence: float = 0.90,
    needs_review: bool = False,
    visual_evidence: list[str] | None = None,
    reason: str = "Shallow hairline crack with intact surrounding asphalt.",
    prompt_tokens: int = 1250,
    completion_tokens: int = 80,
) -> SimpleNamespace:
    """Create a mock object matching google.genai.types.GenerateContentResponse."""
    payload = {
        "severity": severity,
        "confidence": confidence,
        "needs_review": needs_review,
        "visual_evidence": visual_evidence or ["hairline crack", "intact pavement"],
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
def labeler() -> VLMTeacherLabeler:
    """Create a VLMTeacherLabeler with a mocked genai.Client."""
    with patch("ml.vlm.prelabel_dataset.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        instance = VLMTeacherLabeler(
            api_key="test-fake-key",
            min_crop_px=32,
            review_confidence_threshold=0.75,
            max_retries=3,
            base_backoff_sec=1.0,
            max_backoff_sec=10.0,
        )
        yield instance


# ---------------------------------------------------------------------------
# 1. Pre-Inference 32x32px Resolution Gate
# ---------------------------------------------------------------------------


def test_resolution_gate_skips_api_call_for_small_crop(
    labeler: VLMTeacherLabeler, tmp_path: Path
) -> None:
    tiny_img = _write_png(tmp_path / "tiny_pothole.png", width=20, height=28)

    record = labeler.label_crop(
        {
            "object_id": "pothole_tiny_01",
            "class_name": "pothole",
            "crop_path": str(tiny_img),
        }
    )

    assert record["status"] == "ok"
    assert record["severity"] == "ungradable"
    assert record["confidence"] == 1.0
    assert record["needs_review"] is True
    assert record["review_reason"] == "resolution_below_32px (20x28)"
    assert record["skipped_api_call"] is True
    assert record["prompt_tokens"] == 0
    labeler.client.models.generate_content.assert_not_called()


def test_resolution_gate_allows_exact_32x32_crop(
    labeler: VLMTeacherLabeler, tmp_path: Path
) -> None:
    img_32 = _write_png(tmp_path / "exact_32.png", width=32, height=32)
    labeler.client.models.generate_content.return_value = _mock_gemini_response(
        severity="medium", confidence=0.88, needs_review=False
    )

    record = labeler.label_crop(
        {
            "object_id": "crack_32_01",
            "class_name": "transverse_crack",
            "crop_path": str(img_32),
        }
    )

    assert record["status"] == "ok"
    assert record["severity"] == "medium"
    assert record["needs_review"] is False
    assert record["review_reason"] == "auto_accepted"
    assert record["skipped_api_call"] is False
    labeler.client.models.generate_content.assert_called_once()


# ---------------------------------------------------------------------------
# 2. Transient 429 / 503 Exponential Backoff & Error Handling
# ---------------------------------------------------------------------------


def test_exponential_backoff_recovers_from_429_and_503(
    labeler: VLMTeacherLabeler, tmp_path: Path
) -> None:
    img_path = _write_png(tmp_path / "retry_crop.png", width=64, height=64)
    labeler.client.models.generate_content.side_effect = [
        _make_api_error(429, "Quota exceeded"),
        _make_api_error(503, "Service unavailable"),
        _mock_gemini_response(severity="high", confidence=0.92, needs_review=False),
    ]

    with (
        patch("ml.vlm.prelabel_dataset.time.sleep") as mock_sleep,
        patch("ml.vlm.prelabel_dataset.random.uniform", return_value=0.2),
    ):
        record = labeler.label_crop(
            {
                "object_id": "pothole_retry_01",
                "class_name": "pothole",
                "crop_path": str(img_path),
            }
        )

    assert record["status"] == "ok"
    assert record["severity"] == "high"
    assert record["retries_used"] == 2
    assert labeler.client.models.generate_content.call_count == 3
    delays = [call.args[0] for call in mock_sleep.call_args_list]
    assert delays == pytest.approx([1.2, 2.2])


def test_exhausted_retries_routes_item_to_error_review_queue(
    labeler: VLMTeacherLabeler, tmp_path: Path
) -> None:
    img_path = _write_png(tmp_path / "fail_crop.png", width=64, height=64)
    labeler.client.models.generate_content.side_effect = _make_api_error(503, "Overloaded")

    with (
        patch("ml.vlm.prelabel_dataset.time.sleep") as mock_sleep,
        patch("ml.vlm.prelabel_dataset.random.uniform", return_value=0.0),
    ):
        record = labeler.label_crop(
            {
                "object_id": "pothole_fail_01",
                "class_name": "pothole",
                "crop_path": str(img_path),
            }
        )

    assert record["status"] == "error"
    assert record["severity"] == "ungradable"
    assert record["needs_review"] is True
    assert "api_error:" in str(record["review_reason"])
    assert labeler.client.models.generate_content.call_count == 4
    assert [c.args[0] for c in mock_sleep.call_args_list] == pytest.approx([1.0, 2.0, 4.0])


def test_non_transient_401_fails_immediately_without_sleep(
    labeler: VLMTeacherLabeler, tmp_path: Path
) -> None:
    img_path = _write_png(tmp_path / "auth_fail.png", width=64, height=64)
    labeler.client.models.generate_content.side_effect = _make_api_error(401, "Invalid API key")

    with patch("ml.vlm.prelabel_dataset.time.sleep") as mock_sleep:
        record = labeler.label_crop(
            {
                "object_id": "pothole_auth_01",
                "class_name": "pothole",
                "crop_path": str(img_path),
            }
        )

    assert record["status"] == "error"
    assert record["needs_review"] is True
    assert labeler.client.models.generate_content.call_count == 1
    mock_sleep.assert_not_called()


# ---------------------------------------------------------------------------
# 3. Auto-Accepted vs. Human Review Queue CSV Splitting
# ---------------------------------------------------------------------------


def test_run_prelabeling_splits_auto_accepted_and_review_queue(
    labeler: VLMTeacherLabeler, tmp_path: Path
) -> None:
    crops_dir = tmp_path / "crops"
    out_dir = tmp_path / "out"

    p_auto_1 = _write_png(crops_dir / "c1.png", 64, 64)
    p_auto_2 = _write_png(crops_dir / "c2.png", 64, 64)
    p_low_conf = _write_png(crops_dir / "c3.png", 64, 64)
    p_ungradable = _write_png(crops_dir / "c4.png", 64, 64)
    p_tiny = _write_png(crops_dir / "c5.png", 16, 16)

    manifest_df = pd.DataFrame(
        [
            {"object_id": "obj_auto_low", "class_name": "transverse_crack", "crop_path": str(p_auto_1)},
            {"object_id": "obj_auto_high", "class_name": "pothole", "crop_path": str(p_auto_2)},
            {"object_id": "obj_low_conf", "class_name": "alligator_crack", "crop_path": str(p_low_conf)},
            {"object_id": "obj_ungradable", "class_name": "damaged_infrastructure", "crop_path": str(p_ungradable)},
            {"object_id": "obj_tiny", "class_name": "longitudinal_crack", "crop_path": str(p_tiny)},
        ]
    )

    responses_by_class = {
        "transverse_crack": _mock_gemini_response(severity="low", confidence=0.91, needs_review=False),
        "pothole": _mock_gemini_response(severity="high", confidence=0.88, needs_review=False),
        "alligator_crack": _mock_gemini_response(severity="medium", confidence=0.60, needs_review=False),
        "damaged_infrastructure": _mock_gemini_response(severity="ungradable", confidence=0.95, needs_review=False),
    }

    def _side_effect(model: str, contents: list, config: object) -> SimpleNamespace:
        prompt_text = contents[0]
        for cls_name, resp in responses_by_class.items():
            if f"Detected defect class: {cls_name}" in prompt_text:
                return resp
        raise AssertionError(f"Unexpected prompt: {prompt_text}")

    labeler.client.models.generate_content.side_effect = _side_effect

    asyncio.run(
        run_prelabeling(
            manifest_df=manifest_df,
            output_dir=out_dir,
            labeler=labeler,
            concurrency=2,
            resume=False,
        )
    )

    all_df = pd.read_csv(out_dir / "all_teacher_predictions.csv")
    auto_df = pd.read_csv(out_dir / "auto_accepted_labels.csv")
    review_df = pd.read_csv(out_dir / "review_queue.csv")

    assert len(all_df) == 5
    assert list(auto_df["object_id"]) == ["obj_auto_low", "obj_auto_high"]
    assert list(review_df["object_id"]) == ["obj_low_conf", "obj_ungradable", "obj_tiny"]
    assert "human_verified_severity" in review_df.columns
    assert "human_notes" in review_df.columns
    # Tiny crop skipped API call -> only 4 API calls made
    assert labeler.client.models.generate_content.call_count == 4


# ---------------------------------------------------------------------------
# 4. JSONL Checkpoint Resume
# ---------------------------------------------------------------------------


def test_run_prelabeling_resumes_from_existing_jsonl_checkpoint(
    labeler: VLMTeacherLabeler, tmp_path: Path
) -> None:
    crops_dir = tmp_path / "crops"
    out_dir = tmp_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    p1 = _write_png(crops_dir / "done.png", 64, 64)
    p2 = _write_png(crops_dir / "todo.png", 64, 64)

    manifest_df = pd.DataFrame(
        [
            {"object_id": "obj_done", "class_name": "pothole", "crop_path": str(p1)},
            {"object_id": "obj_todo", "class_name": "transverse_crack", "crop_path": str(p2)},
        ]
    )

    # Pre-seed checkpoint JSONL with obj_done already completed
    cached_record = {
        "object_id": "obj_done",
        "class_name": "pothole",
        "crop_path": str(p1),
        "teacher_model": "gemini-3.5-flash-lite",
        "status": "ok",
        "severity": "medium",
        "confidence": 0.89,
        "needs_review": False,
        "review_reason": "auto_accepted",
        "visual_evidence": "moderate spalling",
        "reason": "Cached prior run.",
        "latency_ms": 1100.0,
        "prompt_tokens": 1200,
        "completion_tokens": 70,
        "retries_used": 0,
        "skipped_api_call": False,
    }
    jsonl_path = out_dir / "raw_teacher_predictions.jsonl"
    jsonl_path.write_text(json.dumps(cached_record) + "\n", encoding="utf-8")

    labeler.client.models.generate_content.return_value = _mock_gemini_response(
        severity="low", confidence=0.93, needs_review=False
    )

    asyncio.run(
        run_prelabeling(
            manifest_df=manifest_df,
            output_dir=out_dir,
            labeler=labeler,
            concurrency=2,
            resume=True,
        )
    )

    # Only obj_todo should have triggered an API call
    assert labeler.client.models.generate_content.call_count == 1
    auto_df = pd.read_csv(out_dir / "auto_accepted_labels.csv")
    assert list(auto_df["object_id"]) == ["obj_done", "obj_todo"]
    assert list(auto_df["severity"]) == ["medium", "low"]


def test_load_manifest_scans_directory_structure(tmp_path: Path) -> None:
    _write_png(tmp_path / "pothole" / "p_001.jpg", 64, 64)
    _write_png(tmp_path / "alligator_crack" / "a_001.png", 64, 64)

    df = load_manifest(tmp_path)
    assert len(df) == 2
    assert set(df["class_name"]) == {"pothole", "alligator_crack"}
    assert set(df["object_id"]) == {"p_001", "a_001"}