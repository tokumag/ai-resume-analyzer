"""Google Gemini LLM client implementation.

Communicates with Google Gemini API using structured response validation,
exponential backoff for rate limits, and custom exception handling.
Supports both native async httpx REST calls and google.generativeai SDK.
"""

import asyncio
import base64
import json
import logging
import re
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from resume_analyzer.core.config import Settings, get_settings
from resume_analyzer.core.exceptions import (
    LLMConnectionError,
    LLMError,
    LLMRateLimitError,
    LLMResponseError,
)
from resume_analyzer.services.llm.base import BaseLLMClient

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

# Regex to strip markdown code fences from JSON output
JSON_BLOCK_REGEX = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)

GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiClient(BaseLLMClient):
    """Client for Google Gemini API integration."""

    def __init__(
        self,
        settings: Settings | None = None,
        max_retries: int = 3,
        base_backoff_seconds: float = 2.0,
    ) -> None:
        """Initialize Gemini client.

        Args:
            settings: Application configuration settings.
            max_retries: Maximum retry attempts for transient errors.
            base_backoff_seconds: Initial backoff delay for exponential retry.
        """
        self.settings = settings or get_settings()
        self.max_retries = max_retries
        self.base_backoff_seconds = base_backoff_seconds

        if not self.settings.gemini_api_key:
            logger.warning(
                "Gemini API key is not set. Real API calls will fail unless configured.",
            )

    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate text from Gemini with automatic retry and error mapping."""
        return await self._execute_with_retry(
            prompt=prompt,
            system_instruction=system_instruction,
            is_json=False,
        )

    async def generate_json(
        self,
        prompt: str,
        schema: type[T],
        system_instruction: str | None = None,
    ) -> T:
        """Generate and parse structured JSON conforming to a Pydantic schema."""
        raw_text = await self._execute_with_retry(
            prompt=prompt,
            system_instruction=system_instruction,
            is_json=True,
        )

        return self._parse_json_to_schema(raw_text, schema)

    async def _execute_with_retry(
        self,
        prompt: str,
        system_instruction: str | None = None,
        is_json: bool = False,
        image_data: tuple[bytes, str] | None = None,
    ) -> str:
        """Execute Gemini generation call with exponential backoff on transient errors."""
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                return await self._call_gemini_api(
                    prompt=prompt,
                    system_instruction=system_instruction,
                    is_json=is_json,
                    image_data=image_data,
                )
            except LLMRateLimitError as e:
                last_error = e
                if attempt < self.max_retries:
                    delay = self.base_backoff_seconds * (2**attempt)
                    logger.warning(
                        "Gemini rate limit encountered. Retrying in %.1fs (attempt %d/%d)...",
                        delay,
                        attempt + 1,
                        self.max_retries,
                    )
                    await asyncio.sleep(delay)
                    continue
                raise

            except LLMConnectionError as e:
                last_error = e
                if attempt < self.max_retries:
                    delay = self.base_backoff_seconds * (2**attempt)
                    logger.warning(
                        "Gemini connection error. Retrying in %.1fs (attempt %d/%d)...",
                        delay,
                        attempt + 1,
                        self.max_retries,
                    )
                    await asyncio.sleep(delay)
                    continue
                raise

            except LLMError:
                raise

            except Exception as e:
                msg = f"Unexpected error during Gemini execution: {e}"
                raise LLMResponseError(msg, detail=str(e)) from e

        msg = f"Gemini request failed after {self.max_retries} retries. Last error: {last_error}"
        raise LLMResponseError(msg)

    async def extract_text_from_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/png",
    ) -> str:
        """Extract and transcribe text from an image using Gemini multimodal vision."""
        prompt = (
            "Transcribe all text from this resume image accurately, completely, and verbatim. "
            "Preserve sections, headers, bullet points, metrics, and contact info. "
            "Do not summarize or omit any information."
        )
        return await self._execute_with_retry(
            prompt=prompt,
            system_instruction="You are an expert OCR transcription engine specializing in resumes and CVs.",
            is_json=False,
            image_data=(image_bytes, mime_type),
        )

    async def _call_gemini_api(
        self,
        prompt: str,
        system_instruction: str | None,
        is_json: bool,
        image_data: tuple[bytes, str] | None = None,
    ) -> str:
        """Make HTTP request to Google Gemini API."""
        url = f"{GEMINI_API_BASE_URL}/{self.settings.gemini_model}:generateContent"
        params = {"key": self.settings.gemini_api_key}

        parts: list[dict[str, Any]] = []
        if image_data:
            img_bytes, mime = image_data
            parts.append(
                {
                    "inlineData": {
                        "mimeType": mime,
                        "data": base64.b64encode(img_bytes).decode("utf-8"),
                    }
                }
            )
        parts.append({"text": prompt})

        payload: dict[str, Any] = {
            "contents": [
                {
                    "parts": parts,
                },
            ],
            "generationConfig": {
                "temperature": 0.2 if is_json else 0.7,
            },
        }

        if is_json:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}],
            }

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(url, params=params, json=payload)
            except (httpx.ConnectError, httpx.TimeoutException) as e:
                msg = f"Failed to connect to Gemini API endpoint: {e}"
                raise LLMConnectionError(msg, detail=str(e)) from e

            if response.status_code == 429:
                msg = "Gemini API rate limit reached (HTTP 429)."
                raise LLMRateLimitError(msg, detail=response.text)

            if response.status_code in (500, 502, 503, 504):
                msg = f"Gemini API server error (HTTP {response.status_code})."
                raise LLMConnectionError(msg, detail=response.text)

            if response.status_code != 200:
                msg = f"Gemini API returned error HTTP {response.status_code}."
                raise LLMResponseError(msg, detail=response.text)

            try:
                res_data = response.json()
                candidates = res_data.get("candidates", [])
                if not candidates:
                    msg = "Gemini response contained no candidates."
                    raise LLMResponseError(msg, detail=response.text)

                parts = candidates[0].get("content", {}).get("parts", [])
                if not parts:
                    msg = "Gemini candidate contained no content parts."
                    raise LLMResponseError(msg, detail=response.text)

                text = parts[0].get("text", "")
                if not text:
                    msg = "Gemini returned empty text."
                    raise LLMResponseError(msg, detail=response.text)

                return str(text)

            except json.JSONDecodeError as e:
                msg = f"Failed to decode response JSON from Gemini API: {e}"
                raise LLMResponseError(msg, detail=response.text) from e

    def _parse_json_to_schema(self, raw_text: str, schema: type[T]) -> T:
        """Extract and parse JSON string into a Pydantic schema model."""
        # 1. Clean markdown code fences if present
        clean_text = raw_text.strip()
        fence_match = JSON_BLOCK_REGEX.search(clean_text)
        if fence_match:
            clean_text = fence_match.group(1).strip()

        # 2. Parse JSON
        try:
            parsed_data = json.loads(clean_text)
        except json.JSONDecodeError as e:
            logger.error(
                "Failed to decode JSON from Gemini output: %s\nRaw output:\n%s",
                e,
                raw_text,
            )
            msg = f"Failed to parse JSON response from LLM: {e}"
            raise LLMResponseError(msg, detail=raw_text) from e

        # 3. Validate against Pydantic schema
        try:
            return schema.model_validate(parsed_data)
        except ValidationError as e:
            logger.error(
                "LLM JSON schema validation failed: %s\nData:\n%s", e, parsed_data
            )
            msg = f"LLM output failed domain model validation: {e}"
            raise LLMResponseError(msg, detail=str(e)) from e
