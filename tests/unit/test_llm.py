"""Unit tests for LLM abstraction, prompt formatting, and Gemini client parsing."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from pydantic import BaseModel

from resume_analyzer.core.config import Settings
from resume_analyzer.core.exceptions import (
    LLMConnectionError,
    LLMRateLimitError,
    LLMResponseError,
)
from resume_analyzer.services.llm.base import BaseLLMClient
from resume_analyzer.services.llm.gemini import GeminiClient
from resume_analyzer.services.llm.prompts import (
    build_resume_analysis_prompt,
)


class DummySchema(BaseModel):
    name: str
    score: int


class MockLLMClient(BaseLLMClient):
    """Mock implementation for deterministic testing."""

    def __init__(
        self, response_data: BaseModel | None = None, response_text: str = ""
    ) -> None:
        self.response_data = response_data
        self.response_text = response_text

    async def generate_text(
        self, prompt: str, system_instruction: str | None = None
    ) -> str:
        return self.response_text

    async def generate_json(
        self,
        prompt: str,
        schema: type[DummySchema],
        system_instruction: str | None = None,
    ) -> DummySchema:
        if self.response_data:
            return self.response_data  # type: ignore[return-value]
        return schema(name="Mock", score=90)

    async def extract_text_from_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/png",
    ) -> str:
        return (
            self.response_text or "John Doe\nEmail: john@example.com\nPython Developer"
        )


@pytest.mark.asyncio
async def test_mock_llm_client() -> None:
    """Test BaseLLMClient interface with MockLLMClient."""
    mock = MockLLMClient(response_text="Hello from mock")
    text = await mock.generate_text("Hi")
    assert text == "Hello from mock"

    obj = await mock.generate_json("Hi", schema=DummySchema)
    assert obj.name == "Mock"
    assert obj.score == 90


def test_build_resume_analysis_prompt() -> None:
    """Test prompt building with and without target role."""
    prompt = build_resume_analysis_prompt(
        resume_text="Sample resume text here",
        target_role="Principal Architect",
        job_description="Must know Kubernetes and Go.",
    )
    assert "Sample resume text here" in prompt
    assert "Target Role: Principal Architect" in prompt
    assert "Must know Kubernetes and Go." in prompt
    assert "RESUME CONTENT START" in prompt


def test_build_resume_analysis_prompt_minimal() -> None:
    """Test prompt construction without target role."""
    prompt = build_resume_analysis_prompt(resume_text="Simple resume")
    assert "Simple resume" in prompt
    assert "TARGET ROLE SPECIFICATIONS" not in prompt


def test_gemini_parse_clean_json(test_settings: Settings) -> None:
    """Test parsing clean JSON into Pydantic schema."""
    client = GeminiClient(settings=test_settings)
    raw = '{"name": "Alice", "score": 95}'
    result = client._parse_json_to_schema(raw, DummySchema)
    assert result.name == "Alice"
    assert result.score == 95


def test_gemini_parse_fenced_json(test_settings: Settings) -> None:
    """Test parsing JSON enclosed in markdown code fences."""
    client = GeminiClient(settings=test_settings)
    raw = '```json\n{"name": "Bob", "score": 88}\n```'
    result = client._parse_json_to_schema(raw, DummySchema)
    assert result.name == "Bob"
    assert result.score == 88


def test_gemini_parse_invalid_json(test_settings: Settings) -> None:
    """Test that malformed JSON raises LLMResponseError."""
    client = GeminiClient(settings=test_settings)
    with pytest.raises(LLMResponseError) as exc_info:
        client._parse_json_to_schema("This is not json {", DummySchema)
    assert "Failed to parse JSON" in str(exc_info.value)


def test_gemini_parse_schema_mismatch(test_settings: Settings) -> None:
    """Test that JSON missing required schema fields raises LLMResponseError."""
    client = GeminiClient(settings=test_settings)
    with pytest.raises(LLMResponseError) as exc_info:
        client._parse_json_to_schema('{"wrong_key": 123}', DummySchema)
    assert "domain model validation" in str(exc_info.value)


@pytest.mark.asyncio
async def test_gemini_generate_text_success(test_settings: Settings) -> None:
    """Test GeminiClient generate_text with successful HTTP response."""
    client = GeminiClient(settings=test_settings)
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": "Hello world from Gemini"}]}}]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        result = await client.generate_text("Hi", system_instruction="Be helpful")
        assert result == "Hello world from Gemini"


@pytest.mark.asyncio
async def test_gemini_generate_json_success(test_settings: Settings) -> None:
    """Test GeminiClient generate_json with structured output."""
    client = GeminiClient(settings=test_settings)
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "candidates": [
            {"content": {"parts": [{"text": '{"name": "Carol", "score": 99}'}]}}
        ]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        result = await client.generate_json("Hi", schema=DummySchema)
        assert result.name == "Carol"
        assert result.score == 99


@pytest.mark.asyncio
async def test_gemini_rate_limit_retry(test_settings: Settings) -> None:
    """Test GeminiClient exponential backoff on HTTP 429."""
    client = GeminiClient(
        settings=test_settings, max_retries=1, base_backoff_seconds=0.01
    )
    mock_429 = MagicMock()
    mock_429.status_code = 429
    mock_429.text = "Quota exceeded"

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_429
        with pytest.raises(LLMRateLimitError):
            await client.generate_text("Hi")


@pytest.mark.asyncio
async def test_gemini_connection_error(test_settings: Settings) -> None:
    """Test GeminiClient error mapping on network failure."""
    client = GeminiClient(settings=test_settings, max_retries=0)

    with (
        patch(
            "httpx.AsyncClient.post", side_effect=httpx.ConnectError("Network is down")
        ),
        pytest.raises(LLMConnectionError),
    ):
        await client.generate_text("Hi")


@pytest.mark.asyncio
async def test_gemini_extract_text_from_image(test_settings: Settings) -> None:
    """Test extract_text_from_image sends multimodal payload."""
    client = GeminiClient(settings=test_settings, max_retries=0)
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "candidates": [
            {"content": {"parts": [{"text": "Alice Mercer\nPython Engineer"}]}}
        ]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        result = await client.extract_text_from_image(b"\x89PNG\r\n\x1a\n", "image/png")
        assert "Alice Mercer" in result
        assert "Python Engineer" in result
