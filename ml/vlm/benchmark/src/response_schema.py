"""Strict Pydantic validation and parsing for VLM severity assessment responses."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

AllowedSeverity = Literal["low", "medium", "high", "ungradable"]


class SeverityAssessment(BaseModel):
    """Validated structured output expected from every VLM."""

    model_config = ConfigDict(strict=True)

    severity: AllowedSeverity
    confidence: float = Field(ge=0.0, le=1.0)
    visual_evidence: list[str]
    reason: str
    needs_review: bool

    @field_validator("confidence", mode="before")
    @classmethod
    def check_numeric_confidence(cls, value: object) -> float:
        # Reject booleans (which are subclasses of int in Python) and non-numeric strings
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"confidence must be a float between 0 and 1, got {type(value).__name__}")
        return float(value)

    @field_validator("visual_evidence")
    @classmethod
    def check_evidence_items(cls, value: list[str]) -> list[str]:
        if not all(isinstance(item, str) for item in value):
            raise TypeError("All items in visual_evidence must be strings")
        return value


def load_prompt_template(prompt_path: str | Path) -> str:
    """Load the external severity prompt template from disk."""
    path = Path(prompt_path)
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


def render_severity_prompt(template: str, class_name: str) -> str:
    """Inject the target damage category into the prompt template."""
    if "{CLASS_NAME}" not in template:
        raise ValueError("Prompt template is missing the '{CLASS_NAME}' placeholder.")
    return template.replace("{CLASS_NAME}", class_name)


def extract_json_payload(raw_text: str) -> str:
    """Strip optional markdown code fences around JSON output without mutating values."""
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n(.*?)\n```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def parse_and_validate_response(raw_text: str) -> tuple[SeverityAssessment | None, str | None]:
    """Parse raw VLM text into a strictly validated SeverityAssessment.

    Returns:
        (parsed_model, None) on success.
        (None, error_message) on malformed JSON or schema violation.
    """
    if not raw_text or not raw_text.strip():
        return None, "Empty response text from model"

    json_str = extract_json_payload(raw_text)
    try:
        payload = json.loads(json_str)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON: {exc}"

    if not isinstance(payload, dict):
        return None, f"Expected JSON object at root, got {type(payload).__name__}"

    # Normalize lowercase string for severity check before strict validation
    if isinstance(payload.get("severity"), str):
        payload["severity"] = payload["severity"].strip().lower()

    try:
        validated = SeverityAssessment.model_validate(payload)
        return validated, None
    except ValidationError as exc:
        return None, f"Schema validation failed: {exc.errors()}"
    