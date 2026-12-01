"""Provider-specific VLM adapters behind a unified benchmark interface."""

from __future__ import annotations

import base64
import io
import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from response_schema import SeverityAssessment


class TechnicalAPIError(RuntimeError):
    """Raised on transient/technical API failures eligible for retry."""


@dataclass
class VLMCallResult:
    """Raw response and execution telemetry returned by a VLM adapter."""

    raw_text: str
    latency_ms: int
    prompt_tokens: int | None
    completion_tokens: int | None
    estimated_cost_usd: float | None
    retries_used: int
    error: str | None = None


def encode_image_jpeg_base64(image_path: Path, min_dim: int = 32) -> tuple[str, bytes]:
    """Load an image crop, pad with neutral border if < min_dim without stretching,
    and return both base64 string and raw JPEG bytes.
    """
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        if w < min_dim or h < min_dim:
            new_w = max(w, min_dim)
            new_h = max(h, min_dim)
            padded = Image.new("RGB", (new_w, new_h), color=(0, 0, 0))
            padded.paste(rgb, ((new_w - w) // 2, (new_h - h) // 2))
            rgb = padded

        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=95)
        raw_bytes = buf.getvalue()
    return base64.b64encode(raw_bytes).decode("utf-8"), raw_bytes


def compute_cost_usd(
    prompt_tokens: int | None,
    completion_tokens: int | None,
    input_price_per_m: float | None,
    output_price_per_m: float | None,
) -> float | None:
    """Calculate exact USD cost when token counts and pricing are known."""
    if (
        prompt_tokens is None
        or completion_tokens is None
        or input_price_per_m is None
        or output_price_per_m is None
    ):
        return None
    cost = (prompt_tokens / 1_000_000.0) * float(input_price_per_m) + (
        completion_tokens / 1_000_000.0
    ) * float(output_price_per_m)
    return round(cost, 8)


class BaseVLMAdapter(ABC):
    """Abstract interface that all VLM provider adapters must implement."""

    def __init__(
        self,
        model_cfg: dict[str, Any],
        benchmark_cfg: dict[str, Any],
    ) -> None:
        self.name: str = str(model_cfg["name"])
        self.model_id: str = str(model_cfg["model_id"])
        self.provider: str = str(model_cfg["provider"]).lower()
        self.api_key_env: str = str(model_cfg["api_key_env"])
        self.base_url: str | None = model_cfg.get("base_url")
        self.input_price_per_m: float | None = model_cfg.get("input_price_per_million_tokens")
        self.output_price_per_m: float | None = model_cfg.get("output_price_per_million_tokens")

        self.max_retries: int = int(benchmark_cfg.get("max_retries", 3))
        self.timeout_seconds: float = float(benchmark_cfg.get("timeout_seconds", 60))
        self.temperature: float = float(benchmark_cfg.get("temperature", 0.0))
        self.max_output_tokens: int = int(benchmark_cfg.get("max_output_tokens", 512))

        api_key = os.environ.get(self.api_key_env)
        if not api_key:
            raise EnvironmentError(
                f"Missing API key environment variable '{self.api_key_env}' for model '{self.name}'."
            )
        self.api_key: str = api_key

    @abstractmethod
    def _invoke_once(
        self, image_path: Path, prompt: str
    ) -> tuple[str, int | None, int | None]:
        """Execute a single API call.

        Returns:
            (raw_text, prompt_tokens, completion_tokens)
        Raises:
            TechnicalAPIError on transient network/HTTP/rate-limit failures.
        """

    def predict(self, image_path: Path, prompt: str) -> VLMCallResult:
        """Execute inference with retries on technical failures only."""
        last_error: str | None = None
        for attempt in range(self.max_retries + 1):
            start_ns = time.perf_counter_ns()
            try:
                raw_text, p_tokens, c_tokens = self._invoke_once(image_path, prompt)
                latency_ms = int(round((time.perf_counter_ns() - start_ns) / 1_000_000))
                cost = compute_cost_usd(
                    p_tokens, c_tokens, self.input_price_per_m, self.output_price_per_m
                )
                return VLMCallResult(
                    raw_text=raw_text,
                    latency_ms=latency_ms,
                    prompt_tokens=p_tokens,
                    completion_tokens=c_tokens,
                    estimated_cost_usd=cost,
                    retries_used=attempt,
                    error=None,
                )
            except TechnicalAPIError as exc:
                latency_ms = int(round((time.perf_counter_ns() - start_ns) / 1_000_000))
                last_error = str(exc)
                if attempt < self.max_retries:
                    backoff = min(2 ** attempt, 16)
                    time.sleep(backoff)
                    continue
                return VLMCallResult(
                    raw_text="",
                    latency_ms=latency_ms,
                    prompt_tokens=None,
                    completion_tokens=None,
                    estimated_cost_usd=None,
                    retries_used=attempt,
                    error=f"Technical API failure after {attempt + 1} attempts: {last_error}",
                )
            except Exception as exc:
                latency_ms = int(round((time.perf_counter_ns() - start_ns) / 1_000_000))
                return VLMCallResult(
                    raw_text="",
                    latency_ms=latency_ms,
                    prompt_tokens=None,
                    completion_tokens=None,
                    estimated_cost_usd=None,
                    retries_used=attempt,
                    error=f"Non-retryable client error: {exc}",
                )

        return VLMCallResult(
            raw_text="",
            latency_ms=0,
            prompt_tokens=None,
            completion_tokens=None,
            estimated_cost_usd=None,
            retries_used=self.max_retries,
            error=last_error or "Unknown API failure",
        )


class GeminiVLMAdapter(BaseVLMAdapter):
    """Adapter for Google Gemini models via the official `google-genai` SDK."""

    def __init__(self, model_cfg: dict[str, Any], benchmark_cfg: dict[str, Any]) -> None:
        super().__init__(model_cfg, benchmark_cfg)
        from google import genai

        self._client = genai.Client(
            api_key=self.api_key,
            http_options={"timeout": int(self.timeout_seconds * 1000)},
        )

    def _invoke_once(
        self, image_path: Path, prompt: str
    ) -> tuple[str, int | None, int | None]:
        from google.genai import errors as genai_errors
        from google.genai import types

        _, raw_bytes = encode_image_jpeg_base64(image_path)

        try:
            response = self._client.models.generate_content(
                model=self.model_id,
                contents=[
                    types.Part.from_bytes(data=raw_bytes, mime_type="image/jpeg"),
                    prompt,
                ],
                config=types.GenerateContentConfig(
                    temperature=self.temperature,
                    max_output_tokens=self.max_output_tokens,
                    response_mime_type="application/json",
                    response_schema=SeverityAssessment,
                ),
            )
        except genai_errors.APIError as exc:
            # Retry rate limits (429) and server errors (5xx); fail fast on 400/401/403
            if exc.code in (408, 429, 500, 502, 503, 504):
                raise TechnicalAPIError(f"Gemini APIError {exc.code}: {exc.message}") from exc
            raise
        except Exception as exc:
            raise TechnicalAPIError(f"Gemini transport error: {exc}") from exc

        raw_text = response.text or ""
        usage = getattr(response, "usage_metadata", None)
        p_tokens = getattr(usage, "prompt_token_count", None) if usage else None
        c_tokens = getattr(usage, "candidates_token_count", None) if usage else None
        return raw_text, p_tokens, c_tokens


class OpenAIVLMAdapter(BaseVLMAdapter):
    """Adapter for OpenAI and OpenAI-compatible vision endpoints (e.g., OpenRouter, Groq)."""

    def __init__(self, model_cfg: dict[str, Any], benchmark_cfg: dict[str, Any]) -> None:
        super().__init__(model_cfg, benchmark_cfg)
        from openai import OpenAI

        self._client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            max_retries=0,  # Retries managed centrally by BaseVLMAdapter
        )

    def _invoke_once(
        self, image_path: Path, prompt: str
    ) -> tuple[str, int | None, int | None]:
        import openai

        b64_img, _ = encode_image_jpeg_base64(image_path)
        schema = SeverityAssessment.model_json_schema()

        try:
            response = self._client.chat.completions.create(
                model=self.model_id,
                temperature=self.temperature,
                max_tokens=self.max_output_tokens,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{b64_img}",
                                    "detail": "high",
                                },
                            },
                        ],
                    }
                ],
                response_format={"type": "json_object"},
            )
        except (
            openai.APIConnectionError,
            openai.APITimeoutError,
            openai.RateLimitError,
            openai.InternalServerError,
        ) as exc:
            raise TechnicalAPIError(f"OpenAI-compatible transient error: {exc}") from exc

        message = response.choices[0].message
        if getattr(message, "refusal", None):
            raise RuntimeError(f"Model refusal: {message.refusal}")

        raw_text = message.content or ""
        usage = response.usage
        p_tokens = getattr(usage, "prompt_tokens", None) if usage else None
        c_tokens = getattr(usage, "completion_tokens", None) if usage else None
        return raw_text, p_tokens, c_tokens


class AnthropicVLMAdapter(BaseVLMAdapter):
    """Adapter for Anthropic Claude vision models via the official `anthropic` SDK."""

    def __init__(self, model_cfg: dict[str, Any], benchmark_cfg: dict[str, Any]) -> None:
        super().__init__(model_cfg, benchmark_cfg)
        import anthropic

        self._client = anthropic.Anthropic(
            api_key=self.api_key,
            timeout=self.timeout_seconds,
            max_retries=0,
        )

    def _invoke_once(
        self, image_path: Path, prompt: str
    ) -> tuple[str, int | None, int | None]:
        import anthropic

        b64_img, _ = encode_image_jpeg_base64(image_path)
        schema = SeverityAssessment.model_json_schema()

        try:
            response = self._client.messages.create(
                model=self.model_id,
                max_tokens=self.max_output_tokens,
                temperature=self.temperature,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": b64_img,
                                },
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
                output_config={
                    "format": {
                        "type": "json_schema",
                        "schema": schema,
                    }
                },
            )
        except (
            anthropic.APIConnectionError,
            anthropic.APITimeoutError,
            anthropic.RateLimitError,
            anthropic.InternalServerError,
        ) as exc:
            raise TechnicalAPIError(f"Anthropic transient error: {exc}") from exc

        text_blocks = [
            block.text for block in response.content if getattr(block, "type", "") == "text"
        ]
        raw_text = "\n".join(text_blocks).strip()
        usage = response.usage
        p_tokens = getattr(usage, "input_tokens", None) if usage else None
        c_tokens = getattr(usage, "output_tokens", None) if usage else None
        return raw_text, p_tokens, c_tokens


def create_vlm_adapter(
    model_cfg: dict[str, Any], benchmark_cfg: dict[str, Any]
) -> BaseVLMAdapter:
    """Factory returning the appropriate provider adapter from config.yaml."""
    provider = str(model_cfg["provider"]).strip().lower()
    if provider in ("google", "gemini"):
        return GeminiVLMAdapter(model_cfg, benchmark_cfg)
    if provider in ("openai", "openai_compatible", "openrouter", "groq"):
        return OpenAIVLMAdapter(model_cfg, benchmark_cfg)
    if provider == "anthropic":
        return AnthropicVLMAdapter(model_cfg, benchmark_cfg)
    raise ValueError(
        f"Unsupported VLM provider '{provider}' for model '{model_cfg.get('name')}'. "
        "Expected one of: google, openai, openai_compatible, openrouter, groq, anthropic."
    )