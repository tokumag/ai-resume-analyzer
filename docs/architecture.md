# Architecture Documentation

AI-powered resume analysis service built with FastAPI, PyMuPDF, and Google Gemini.

---

## 1. System Overview

The **AI Resume Analyzer** provides structured resume evaluation, deterministic ATS compatibility checks, section-by-section scoring, and actionable rewrite recommendations.

```
Client (Web / Mobile / CLI)
          │
          │ Multipart / JSON
          ▼
┌──────────────────────────────────────────────────────────┐
│                      FastAPI App                         │
│  - Request Timing (X-Process-Time)                       │
│  - Request Tracing (X-Request-ID)                        │
│  - Domain Exception Handlers (400, 413, 415, 422, 502)   │
│  - CORS Middleware                                       │
└─────────┬──────────────────────────────────────┬─────────┘
          │                                      │
          ▼ POST /api/v1/parse                   ▼ POST /api/v1/analyze
┌────────────────────────────┐         ┌────────────────────────────────┐
│      PDFParserService      │         │     ResumeAnalysisService      │
│  - Header signature checks │         │  - Orchestrator Engine         │
│  - PyMuPDF text extraction │         │  - Deterministic ATS Rules     │
│  - Contact info regex      │         │  - LLM Evaluation Aggregation  │
│  - Section header detection│         └───────────────┬────────────────┘
└─────────┬──────────────────┘                         │
          │                                            ▼
          │                               ┌─────────────────────────────┐
          │                               │        GeminiClient         │
          │                               │  - Google Gemini 2.0 Flash  │
          │                               │  - Structured JSON schema   │
          │                               │  - Exponential backoff (429)│
          │                               └─────────────────────────────┘
          ▼
┌──────────────────────────────────────────────────────────┐
│                   Domain Models Layer                    │
│  - ParsedResume (ContactInfo, WorkExperience, Education) │
│  - AnalysisResult (Scores, Sections, ATS, Suggestions)   │
└──────────────────────────────────────────────────────────┘
```

---

## 2. Core Components

### 2.1 API & Middleware Layer (`resume_analyzer.api`)
- **FastAPI Factory**: `create_app()` enables clean test isolation and dependency overrides.
- **`RequestContextMiddleware`**: Instruments every request with `X-Request-ID` and timing header `X-Process-Time`.
- **Global Exception Handlers**: Maps domain exceptions (`EmptyDocumentError`, `FileParsingError`, `LLMRateLimitError`) directly to standardized HTTP status codes.

### 2.2 Parser Service (`resume_analyzer.services.parser`)
- **PyMuPDF (`fitz`)**: Fast, memory-efficient PDF text and block layout extraction.
- **Magic Bytes & Header Validation**: Validates `%PDF-` signature and enforces maximum file upload limits.
- **Regex Extraction**:
  - Email addresses
  - Phone numbers (international and domestic formats)
  - LinkedIn, GitHub, and Portfolio URLs
  - Standard resume section headers (Summary, Experience, Education, Skills, Projects, Certifications)

### 2.3 LLM Client Layer (`resume_analyzer.services.llm`)
- **`BaseLLMClient`**: Abstract interface decoupling the service from specific LLM providers.
- **`GeminiClient`**: Google Gemini integration supporting:
  - Strict JSON schema responses
  - Exponential backoff retry on HTTP 429 (Resource Exhausted) and 503 (Service Unavailable)
  - Markdown fence sanitization
  - Pydantic schema validation

### 2.4 Resume Analysis Engine (`resume_analyzer.services.analyzer`)
- **Hybrid Scoring**: Combines deterministic rule-based checks (contact completeness, page count, word density, action verb ratios, metrics detection) with deep semantic LLM analysis.
- **Role Alignment**: Compares resume credentials against optional `target_role` and `job_description` inputs.

---

## 3. Scoring Rubric & Dimensions

| Dimension | Description | Target / Criteria |
|---|---|---|
| **Impact (0–100)** | Measurable outcomes and quantifiable achievements | Percentage improvements, revenue, scale ($/%) |
| **Brevity (0–100)** | Conciseness and fluff removal | 350–800 words, no filler phrases |
| **Style (0–100)** | Professional voice and action-oriented phrasing | Strong active verbs, past/present consistency |
| **Structure (0–100)** | Layout, organization, and section order | Standard headers, clear logical sequence |
| **Skills Match (0–100)** | Tech stack relevance and breadth | Domain-relevant tools and competencies |
| **Overall (0–100)** | Weighted holistic score | Weighted average of core subscores |

---

## 4. Security & Error Handling

1. **Sandboxed File Ingestion**: File content is processed in-memory as byte streams without unsafe disk writes.
2. **Size Enforcement**: Stream size validated before parsing (default 10 MB maximum).
3. **Secret Protection**: `GEMINI_API_KEY` is loaded securely via Pydantic Settings and never logged or exposed in client responses.
4. **Standardized Error Envelope**:
```json
{
  "error": {
    "code": "FILE_TOO_LARGE",
    "message": "File exceeds maximum allowed size of 10.0 MB."
  }
}
```
