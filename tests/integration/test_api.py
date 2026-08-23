"""Integration tests for FastAPI endpoints, middleware, and dependency injection."""

import io
import typing

import pytest
from fastapi.testclient import TestClient

from resume_analyzer.api.dependencies import provide_llm_client, provide_settings
from resume_analyzer.core.config import Settings
from resume_analyzer.core.exceptions import (
    LLMConnectionError,
    LLMRateLimitError,
    LLMResponseError,
)
from resume_analyzer.main import create_app
from resume_analyzer.services.llm.base import BaseLLMClient
from tests.fixtures.sample_resumes import (
    MOCK_ANALYSIS_RESULT,
    MOCK_COVER_LETTER_RESPONSE,
    SAMPLE_RESUME_TEXT,
    create_mock_pdf_bytes,
)


class MockLLM(BaseLLMClient):
    """Mock LLM client for API integration tests."""

    def __init__(self, error_to_raise: Exception | None = None) -> None:
        self.error_to_raise = error_to_raise

    async def generate_text(
        self, prompt: str, system_instruction: str | None = None
    ) -> str:
        if self.error_to_raise:
            raise self.error_to_raise
        return "Mock text"

    async def generate_json(
        self,
        prompt: str,
        schema: type,
        system_instruction: str | None = None,
    ) -> typing.Any:
        if self.error_to_raise:
            raise self.error_to_raise
        if getattr(schema, "__name__", "") == "CoverLetterResponse":
            return MOCK_COVER_LETTER_RESPONSE
        return MOCK_ANALYSIS_RESULT

    async def extract_text_from_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/png",
    ) -> str:
        if self.error_to_raise:
            raise self.error_to_raise
        return SAMPLE_RESUME_TEXT


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    """Create test client with mocked dependencies."""
    app = create_app(settings=test_settings)
    app.dependency_overrides[provide_settings] = lambda: test_settings
    app.dependency_overrides[provide_llm_client] = lambda: MockLLM()
    return TestClient(app)


def test_health_check_endpoints(client: TestClient) -> None:
    """Test both root /health and versioned /api/v1/health endpoints."""
    # Root /health
    res1 = client.get("/health")
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["status"] == "healthy"
    assert data1["environment"] == "testing"
    assert "version" in data1
    assert "timestamp" in data1

    # Versioned /api/v1/health
    res2 = client.get("/api/v1/health")
    assert res2.status_code == 200
    assert res2.json()["status"] == "healthy"


def test_middleware_headers(client: TestClient) -> None:
    """Test that custom middleware attaches X-Request-ID and X-Process-Time."""
    res = client.get("/health", headers={"X-Request-ID": "custom-req-777"})
    assert res.status_code == 200
    assert res.headers.get("X-Request-ID") == "custom-req-777"
    assert "X-Process-Time" in res.headers


def test_parse_pdf_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/parse with a valid PDF upload."""
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    files = {"file": ("resume.pdf", io.BytesIO(pdf_bytes), "application/pdf")}

    res = client.post("/api/v1/parse", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["contact_info"]["email"] == "alex.mercer@example.com"
    assert data["metadata"]["filename"] == "resume.pdf"
    assert "Experience" in data["detected_sections"]


def test_analyze_pdf_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/analyze with file and optional form fields."""
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    files = {"file": ("alex_resume.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    form_data = {
        "target_role": "Senior Backend Engineer",
        "job_description": "FastAPI, PostgreSQL, and AWS experience required.",
    }

    res = client.post("/api/v1/analyze", files=files, data=form_data)
    assert res.status_code == 200
    data = res.json()
    assert data["filename"] == "alex_resume.pdf"
    assert data["scores"]["overall"] == 88
    assert len(data["ats_checks"]) > 0
    assert data["target_role_fit"]["target_role"] == "Senior Backend Engineer"


def test_analyze_rate_limit_error(test_settings: Settings) -> None:
    """Test that LLMRateLimitError maps to HTTP 429 with Retry-After header."""
    app = create_app(settings=test_settings)
    app.dependency_overrides[provide_settings] = lambda: test_settings
    app.dependency_overrides[provide_llm_client] = lambda: MockLLM(
        error_to_raise=LLMRateLimitError("Rate limit reached")
    )
    custom_client = TestClient(app)

    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    files = {"file": ("resume.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    res = custom_client.post("/api/v1/analyze", files=files)

    assert res.status_code == 429
    assert res.headers.get("Retry-After") == "5"
    assert res.json()["error"]["code"] == "LLM_RATE_LIMIT"


def test_analyze_connection_error(test_settings: Settings) -> None:
    """Test that LLMConnectionError maps to HTTP 503."""
    app = create_app(settings=test_settings)
    app.dependency_overrides[provide_settings] = lambda: test_settings
    app.dependency_overrides[provide_llm_client] = lambda: MockLLM(
        error_to_raise=LLMConnectionError("Service unavailable")
    )
    custom_client = TestClient(app)

    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    files = {"file": ("resume.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    res = custom_client.post("/api/v1/analyze", files=files)

    assert res.status_code == 503
    assert res.json()["error"]["code"] == "LLM_SERVICE_UNAVAILABLE"


def test_analyze_response_error(test_settings: Settings) -> None:
    """Test that LLMResponseError maps to HTTP 502."""
    app = create_app(settings=test_settings)
    app.dependency_overrides[provide_settings] = lambda: test_settings
    app.dependency_overrides[provide_llm_client] = lambda: MockLLM(
        error_to_raise=LLMResponseError("Invalid JSON from LLM")
    )
    custom_client = TestClient(app)

    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    files = {"file": ("resume.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    res = custom_client.post("/api/v1/analyze", files=files)

    assert res.status_code == 502
    assert res.json()["error"]["code"] == "LLM_RESPONSE_ERROR"


def test_parse_empty_file_error(client: TestClient) -> None:
    """Test that uploading a 0-byte file returns 400 Bad Request."""
    files = {"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")}
    res = client.post("/api/v1/parse", files=files)
    assert res.status_code == 400
    data = res.json()
    assert data["error"]["code"] == "EMPTY_DOCUMENT"


def test_parse_unsupported_file_extension(client: TestClient) -> None:
    """Test that uploading a non-PDF file extension returns 415."""
    files = {"file": ("notes.txt", io.BytesIO(b"Hello world"), "text/plain")}
    res = client.post("/api/v1/parse", files=files)
    assert res.status_code == 415
    data = res.json()
    assert data["error"]["code"] == "UNSUPPORTED_FILE_TYPE"


def test_parse_corrupted_pdf_header(client: TestClient) -> None:
    """Test that uploading a malformed PDF returns 422 Unprocessable Entity."""
    files = {
        "file": ("bad.pdf", io.BytesIO(b"NOT A REAL PDF CONTENT"), "application/pdf")
    }
    res = client.post("/api/v1/parse", files=files)
    assert res.status_code == 422
    data = res.json()
    assert data["error"]["code"] == "FILE_PARSING_ERROR"


def test_root_dashboard_endpoint(client: TestClient) -> None:
    """Test GET / serves the HTML web dashboard."""
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers.get("content-type", "")
    assert "ResumeAI" in res.text


def test_static_assets_endpoints(client: TestClient) -> None:
    """Test that static CSS and JS assets are served properly."""
    res_css = client.get("/static/styles.css")
    assert res_css.status_code == 200
    assert "text/css" in res_css.headers.get("content-type", "")

    res_js = client.get("/static/app.js")
    assert res_js.status_code == 200
    assert "javascript" in res_js.headers.get("content-type", "")


def test_compare_resumes_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/compare with multiple resume files."""
    pdf1 = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    pdf2 = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)

    files = [
        ("files", ("candidate_a.pdf", io.BytesIO(pdf1), "application/pdf")),
        ("files", ("candidate_b.pdf", io.BytesIO(pdf2), "application/pdf")),
    ]
    data = {"target_role": "Staff Engineer"}

    res = client.post("/api/v1/compare", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["candidate_count"] == 2
    assert len(res_data["ranking"]) == 2
    assert res_data["target_role"] == "Staff Engineer"


def test_export_report_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/export/report renders printable HTML."""
    res = client.post("/api/v1/export/report", json=MOCK_ANALYSIS_RESULT.model_dump())
    assert res.status_code == 200
    assert "text/html" in res.headers.get("content-type", "")
    assert "ResumeAI Analysis Report" in res.text


def test_parse_image_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/parse with a PNG image resume."""
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    files = {"file": ("resume.png", io.BytesIO(png_bytes), "image/png")}

    res = client.post("/api/v1/parse", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["metadata"]["filename"] == "resume.png"
    assert data["contact_info"]["email"] == "alex.mercer@example.com"


def test_analyze_image_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/analyze with a JPEG image resume."""
    jpg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF"
    files = {"file": ("resume.jpg", io.BytesIO(jpg_bytes), "image/jpeg")}
    data = {"target_role": "Backend Engineer"}

    res = client.post("/api/v1/analyze", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["scores"]["overall"] == 88


def test_compare_mixed_resumes_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/compare with both PDF and image resumes."""
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"

    files = [
        ("files", ("candidate_pdf.pdf", io.BytesIO(pdf_bytes), "application/pdf")),
        ("files", ("candidate_img.png", io.BytesIO(png_bytes), "image/png")),
    ]
    data = {"target_role": "Principal Engineer"}

    res = client.post("/api/v1/compare", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["candidate_count"] == 2


def test_generate_cover_letter_endpoint(client: TestClient) -> None:
    """Test POST /api/v1/generate/cover-letter endpoint."""
    payload = {
        "resume_text": SAMPLE_RESUME_TEXT,
        "target_role": "Senior Backend Engineer",
        "company_name": "Acme Corp",
        "job_description": "FastAPI, PostgreSQL, and AWS required.",
        "tone": "professional",
        "applicant_name": "Alex Mercer",
    }

    res = client.post("/api/v1/generate/cover-letter", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["target_role"] == "Senior Backend Engineer"
    assert data["company_name"] == "Acme Corp"
    assert data["tone"] == "professional"
    assert "cover_letter_markdown" in data
    assert data["word_count"] > 0


def test_generate_cover_letter_validation_error(client: TestClient) -> None:
    """Test POST /api/v1/generate/cover-letter rejects invalid short text."""
    payload = {
        "resume_text": "too short",
        "target_role": "X",
    }
    res = client.post("/api/v1/generate/cover-letter", json=payload)
    assert res.status_code == 422
