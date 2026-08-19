# API Reference Documentation

Complete guide to all REST endpoints provided by the **AI Resume Analyzer API**.

Base URL: `http://localhost:8000`  
Interactive OpenAPI UI: `http://localhost:8000/docs`  
ReDoc UI: `http://localhost:8000/redoc`

---

## 1. Health Check

### `GET /health` | `GET /api/v1/health`
Returns the status and configuration metadata of the API service.

#### Request
```bash
curl -X GET "http://localhost:8000/health"
```

#### Response (`200 OK`)
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "environment": "development",
  "model": "gemini-2.0-flash",
  "timestamp": "2026-08-19T10:45:00.000000+00:00"
}
```

---

## 2. Parse Resume (Extract Text & Sections)

### `POST /api/v1/parse`
Extracts structured sections, contact information, skills, and metadata from an uploaded PDF without invoking the LLM.

#### Request (`multipart/form-data`)
| Parameter | Type | Required | Description |
|---|---|---|---|
| `file` | Binary (PDF) | Yes | Uploaded resume PDF file |

```bash
curl -X POST "http://localhost:8000/api/v1/parse" \
  -F "file=@/path/to/resume.pdf"
```

#### Response (`200 OK`)
```json
{
  "raw_text": "Alex Mercer\nSenior Backend Engineer\nalex.mercer@example.com...",
  "metadata": {
    "filename": "resume.pdf",
    "file_size_bytes": 1048576,
    "page_count": 1,
    "has_text_layer": true,
    "is_encrypted": false,
    "word_count": 482,
    "character_count": 3210
  },
  "contact_info": {
    "name": "Alex Mercer",
    "email": "alex.mercer@example.com",
    "phone": "(555) 234-5678",
    "location": null,
    "linkedin_url": "https://linkedin.com/in/alex-mercer",
    "github_url": "https://github.com/alexmercer",
    "portfolio_url": null
  },
  "summary": "Results-driven Software Engineer with 6+ years experience...",
  "work_experiences": [],
  "education": [],
  "skills": [
    {
      "category": "Languages",
      "skills": ["Python", "Go", "TypeScript", "SQL"]
    }
  ],
  "projects": [],
  "certifications": [],
  "detected_sections": ["Summary", "Experience", "Skills", "Education"]
}
```

---

## 3. Analyze Resume with AI

### `POST /api/v1/analyze`
Performs comprehensive AI analysis using Google Gemini and deterministic ATS checks.

#### Request (`multipart/form-data`)
| Parameter | Type | Required | Description |
|---|---|---|---|
| `file` | Binary (PDF) | Yes | Uploaded resume PDF file |
| `target_role` | String (Form) | No | Target job title (e.g. `Senior Staff Engineer`) |
| `job_description` | String (Form) | No | Target job requirements & description text |

```bash
curl -X POST "http://localhost:8000/api/v1/analyze" \
  -F "file=@/path/to/resume.pdf" \
  -F "target_role=Senior Python Engineer" \
  -F "job_description=Seeking 5+ years experience in FastAPI, distributed systems, and PostgreSQL."
```

#### Response (`200 OK`)
```json
{
  "id": "c8b6b063-ec91-4c6e-826f-4024b898ec15",
  "timestamp": "2026-08-19T10:45:30.123456+00:00",
  "filename": "resume.pdf",
  "summary": "Strong engineering profile with excellent backend experience. Resume features solid metrics but would benefit from greater emphasis on distributed systems architecture.",
  "scores": {
    "overall": 86,
    "impact": 88,
    "brevity": 85,
    "style": 90,
    "structure": 84,
    "skills_match": 83
  },
  "section_feedbacks": [
    {
      "section_name": "Work Experience",
      "score": 88,
      "strengths": ["Clear quantifiable metrics for latency reductions (35%)"],
      "weaknesses": ["First role uses passive phrasing ('responsible for')"],
      "recommendations": ["Lead all bullets with active verbs like 'Architected' or 'Engineered'"]
    }
  ],
  "ats_checks": [
    {
      "passed": true,
      "category": "Contact Information",
      "rule_name": "Email Address Found",
      "issue": null,
      "suggestion": null,
      "severity": "critical"
    },
    {
      "passed": true,
      "category": "Structure",
      "rule_name": "Standard Section Headers",
      "issue": null,
      "suggestion": null,
      "severity": "high"
    }
  ],
  "suggestions": [
    {
      "priority": 1,
      "category": "impact",
      "title": "Quantify data pipeline throughput",
      "current_text": "Worked on data ingestion pipelines.",
      "improved_text": "Engineered real-time Kafka ingestion pipeline processing 50M+ events/day with 99.99% uptime.",
      "rationale": "Demonstrates technical scale, reliability, and business impact."
    }
  ],
  "keyword_analysis": {
    "found_keywords": ["FastAPI", "Python", "Docker", "PostgreSQL", "Git"],
    "missing_keywords": ["Kubernetes", "Redis", "Distributed Systems", "CI/CD"],
    "recommended_keywords": ["gRPC", "Terraform", "Prometheus", "OpenTelemetry"],
    "match_percentage": 78
  },
  "target_role_fit": {
    "target_role": "Senior Python Engineer",
    "alignment_score": 85,
    "key_strengths": ["Strong Python core and API design experience"],
    "critical_gaps": ["No explicit mention of Kubernetes orchestration"],
    "tailoring_advice": ["Highlight microservices containerization experience in your recent role"]
  }
}
```

---

## 4. Multi-Resume Comparison (`POST /api/v1/compare`)

Concurrently compares and ranks multiple candidate resumes against a target job role.

### Request Format
- **Content-Type**: `multipart/form-data`
- **Fields**:
  - `files`: Two or more PDF resume files.
  - `target_role` *(optional)*: Target job title.
  - `job_description` *(optional)*: Job requirements text.

### Example Response (`200 OK`)
```json
{
  "id": "c7a8b9e0-1234-4567-89ab-cdef01234567",
  "timestamp": "2026-08-19T18:00:00Z",
  "target_role": "Staff Engineer",
  "candidate_count": 2,
  "top_ranked_candidate": "alice_resume.pdf",
  "ranking": [
    {
      "rank": 1,
      "filename": "alice_resume.pdf",
      "candidate_name": "Alice Mercer",
      "overall_score": 95,
      "alignment_score": 92,
      "top_strengths": ["Strong distributed systems leadership", "Quantified $120K cost reduction"],
      "critical_gaps": [],
      "analysis_id": "3a7e4b2c-8899-4c12-b5e1-7890abcdef12"
    },
    {
      "rank": 2,
      "filename": "bob_resume.pdf",
      "candidate_name": "Bob Vance",
      "overall_score": 78,
      "alignment_score": 75,
      "top_strengths": ["Solid Python API foundation"],
      "critical_gaps": ["Lacks cloud architecture metrics"],
      "analysis_id": "9f8e7d6c-5544-3b21-a0e2-1234567890ab"
    }
  ],
  "comparative_summary": "Evaluated 2 candidate resumes against Staff Engineer. Top candidate is alice_resume.pdf with an overall score of 95/100 and 92% role alignment."
}
```

---

## 5. Report Export (`POST /api/v1/export/report`)

Accepts an `AnalysisResult` JSON payload and renders a self-contained, standalone printable HTML document with print styling (`@media print`).

---

## 6. Error Responses

| Status Code | Error Code | Description |
|---|---|---|
| `400 Bad Request` | `EMPTY_DOCUMENT` | Uploaded document is empty or has no readable text layer |
| `413 Content Too Large` | `FILE_TOO_LARGE` | Uploaded file exceeds configured `MAX_FILE_SIZE_MB` limit |
| `415 Unsupported Media Type` | `UNSUPPORTED_FILE_TYPE` | Uploaded file is not a supported PDF |
| `422 Unprocessable Entity` | `FILE_PARSING_ERROR` | PDF stream corrupted, password-protected, or malformed |
| `429 Too Many Requests` | `LLM_RATE_LIMIT` | Upstream Gemini rate limit reached (includes `Retry-After`) |
| `502 Bad Gateway` | `LLM_RESPONSE_ERROR` | Upstream Gemini returned an unparseable response |
| `503 Service Unavailable` | `LLM_SERVICE_UNAVAILABLE`| Upstream Gemini service is unreachable |
| `500 Internal Server Error` | `APPLICATION_ERROR` | Unexpected server error |
