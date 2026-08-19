"""PDF Resume Parser Service.

Extracts text, structural sections, contact information, and metadata
from PDF resume documents using PyMuPDF (fitz) or pypdf.
"""

import io
import re
from pathlib import Path

from resume_analyzer.core.config import Settings, get_settings
from resume_analyzer.core.exceptions import (
    EmptyDocumentError,
    FileParsingError,
)
from resume_analyzer.models.resume import (
    ContactInfo,
    DocumentMetadata,
    ParsedResume,
    SkillCategory,
)
from resume_analyzer.services.llm.base import BaseLLMClient
from resume_analyzer.utils.file_validators import (
    validate_document_file,
    validate_pdf_file,
)

# Regex Patterns for Contact Extraction
EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
)
PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}",
)
LINKEDIN_REGEX = re.compile(
    r"(?:https?:\/\/)?(?:www\.)?linkedin\.com\/in\/[a-zA-Z0-9_-]+(?:\/)?",
    re.IGNORECASE,
)
GITHUB_REGEX = re.compile(
    r"(?:https?:\/\/)?(?:www\.)?github\.com\/[a-zA-Z0-9_-]+(?:\/)?",
    re.IGNORECASE,
)
URL_REGEX = re.compile(
    r"https?:\/\/(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&//=]*)",
    re.IGNORECASE,
)

# Common Section Header Patterns
SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "Summary": re.compile(
        r"^(?:professional\s+)?(?:summary|profile|about\s+me|objective)", re.IGNORECASE
    ),
    "Experience": re.compile(
        r"^(?:work|professional|relevant|employment|career)\s+(?:experience|history)|^(?:experience|work\s+history)",
        re.IGNORECASE,
    ),
    "Education": re.compile(
        r"^(?:education|academic\s+background|qualifications)", re.IGNORECASE
    ),
    "Skills": re.compile(
        r"^(?:skills|technical\s+skills|core\s+competencies|technologies|skills\s+&\s+tools)",
        re.IGNORECASE,
    ),
    "Projects": re.compile(
        r"^(?:projects|key\s+projects|personal\s+projects|academic\s+projects)",
        re.IGNORECASE,
    ),
    "Certifications": re.compile(
        r"^(?:certifications|licenses|courses|certifications\s+&\s+licenses)",
        re.IGNORECASE,
    ),
}


class PDFParserService:
    """Service for parsing PDF and Image resumes into structured domain objects."""

    def __init__(
        self,
        settings: Settings | None = None,
        llm: BaseLLMClient | None = None,
    ) -> None:
        """Initialize parser service.

        Args:
            settings: Application settings. If None, uses default settings.
            llm: Optional LLM client for image multimodal OCR.
        """
        self.settings = settings or get_settings()
        self.llm = llm

    async def parse_document(
        self, content: bytes, filename: str = "resume.pdf"
    ) -> ParsedResume:
        """Parse raw document binary bytes (PDF or Image) into a ParsedResume object.

        Args:
            content: Raw binary bytes of the file.
            filename: Name of the uploaded file for metadata tracking.

        Returns:
            ParsedResume containing extracted text, sections, and metadata.
        """
        mime_type = validate_document_file(
            content=content,
            filename=filename,
            max_size_bytes=self.settings.max_file_size_bytes,
        )

        if mime_type == "application/pdf":
            return self.parse_bytes(content, filename=filename)

        return await self.parse_image(content, filename=filename, mime_type=mime_type)

    async def parse_image(
        self,
        content: bytes,
        filename: str = "resume.png",
        mime_type: str = "image/png",
    ) -> ParsedResume:
        """Parse resume from an image file using multimodal vision OCR.

        Args:
            content: Raw binary bytes of the image.
            filename: Filename for metadata.
            mime_type: Image MIME type (e.g. 'image/png', 'image/jpeg', 'image/webp').

        Returns:
            ParsedResume populated with transcribed text and parsed sections.
        """
        if self.llm is None:
            from resume_analyzer.services.llm.gemini import GeminiClient

            llm_client: BaseLLMClient = GeminiClient(settings=self.settings)
        else:
            llm_client = self.llm

        raw_text = await llm_client.extract_text_from_image(
            content, mime_type=mime_type
        )
        cleaned_text = self._clean_text(raw_text)

        if not cleaned_text or len(cleaned_text.strip()) < 20:
            msg = (
                f"No machine-readable text could be extracted from image '{filename}'. "
                "Ensure the image is clear and contains readable text."
            )
            raise EmptyDocumentError(msg)

        contact_info = self._extract_contact_info(cleaned_text)
        detected_sections, raw_sections = self._extract_sections(cleaned_text)
        skills_categories = self._parse_skills(raw_sections.get("Skills", ""))
        word_count = len(cleaned_text.split())

        metadata = DocumentMetadata(
            filename=filename,
            file_size_bytes=len(content),
            page_count=1,
            has_text_layer=True,
            is_encrypted=False,
            word_count=word_count,
            character_count=len(cleaned_text),
        )

        return ParsedResume(
            raw_text=cleaned_text,
            metadata=metadata,
            contact_info=contact_info,
            summary=raw_sections.get("Summary"),
            skills=skills_categories,
            detected_sections=detected_sections,
        )

    def parse_file(self, file_path: Path | str) -> ParsedResume:
        """Parse a PDF file from a filesystem path.

        Args:
            file_path: Path to the PDF file.

        Returns:
            ParsedResume with extracted text and structured sections.

        Raises:
            FileParsingError: If reading or parsing the file fails.
        """
        path = Path(file_path)
        if not path.exists():
            msg = f"File not found at path: {file_path}"
            raise FileParsingError(msg)

        try:
            content = path.read_bytes()
        except OSError as e:
            msg = f"Failed to read file from path {file_path}: {e}"
            raise FileParsingError(msg) from e

        return self.parse_bytes(content, filename=path.name)

    def parse_bytes(self, content: bytes, filename: str = "resume.pdf") -> ParsedResume:
        """Parse raw PDF binary bytes into a ParsedResume object.

        Args:
            content: Raw binary bytes of the PDF.
            filename: Name of the uploaded file for metadata tracking.

        Returns:
            ParsedResume containing extracted text, sections, and metadata.

        Raises:
            EmptyDocumentError: If the document contains no extractable text layer.
            FileParsingError: If PDF decoding or reading fails.
        """
        # Validate format, magic bytes, and size
        validate_pdf_file(
            content=content,
            filename=filename,
            max_size_bytes=self.settings.max_file_size_bytes,
        )

        page_count, raw_text_parts, is_encrypted = self._extract_pdf_pages(
            content, filename
        )

        if is_encrypted:
            msg = f"The PDF file '{filename}' is password-protected or encrypted."
            raise FileParsingError(msg)

        if page_count == 0:
            msg = f"PDF document '{filename}' contains 0 pages."
            raise EmptyDocumentError(msg)

        full_text = "\n\n".join(part for part in raw_text_parts if part)
        cleaned_text = self._clean_text(full_text)

        if not cleaned_text or len(cleaned_text.strip()) < 20:
            msg = (
                f"No machine-readable text could be extracted from '{filename}'. "
                "The document may be a scanned image or empty. Please upload a searchable PDF."
            )
            raise EmptyDocumentError(msg)

        # Metadata extraction
        words = cleaned_text.split()
        metadata = DocumentMetadata(
            filename=filename,
            file_size_bytes=len(content),
            page_count=page_count,
            has_text_layer=True,
            is_encrypted=False,
            word_count=len(words),
            character_count=len(cleaned_text),
        )

        # Contact and Structural Section Detection
        contact_info = self._extract_contact_info(cleaned_text)
        detected_sections, raw_sections = self._extract_sections(cleaned_text)

        # Parse skills section if detected
        skills_categories = self._parse_skills(raw_sections.get("Skills", ""))

        return ParsedResume(
            raw_text=cleaned_text,
            metadata=metadata,
            contact_info=contact_info,
            summary=raw_sections.get("Summary"),
            skills=skills_categories,
            detected_sections=detected_sections,
        )

    def _extract_pdf_pages(
        self, content: bytes, filename: str
    ) -> tuple[int, list[str], bool]:
        """Extract text page by page using fitz (PyMuPDF) or pypdf fallback."""
        # Try PyMuPDF (fitz) first
        try:
            import fitz

            try:
                doc = fitz.open(stream=content, filetype="pdf")
                if doc.is_encrypted:
                    doc.close()
                    return len(doc), [], True

                page_count = len(doc)
                pages_text = [doc[i].get_text("text") or "" for i in range(page_count)]
                doc.close()
                return page_count, pages_text, False
            except Exception as e:
                msg = f"Could not parse PDF document '{filename}': {e}"
                raise FileParsingError(msg, detail=str(e)) from e

        except ImportError:
            pass

        # Fallback to pypdf
        try:
            import pypdf

            try:
                reader = pypdf.PdfReader(io.BytesIO(content))
                if reader.is_encrypted:
                    return len(reader.pages), [], True

                page_count = len(reader.pages)
                pages_text = [page.extract_text() or "" for page in reader.pages]
                return page_count, pages_text, False
            except Exception as e:
                msg = f"Could not parse PDF document '{filename}': {e}"
                raise FileParsingError(msg, detail=str(e)) from e

        except ImportError as e:
            msg = "No supported PDF engine (PyMuPDF or pypdf) is installed."
            raise FileParsingError(msg) from e

    def _clean_text(self, text: str) -> str:
        """Normalize line breaks, spaces, and control characters."""
        # Replace non-breaking spaces and unusual whitespace
        text = text.replace("\xa0", " ").replace("\u200b", "")
        # Normalize multiple spaces per line
        text = re.sub(r"[ \t]+", " ", text)
        # Normalize 3+ newlines to 2 newlines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _extract_contact_info(self, text: str) -> ContactInfo:
        """Extract personal details, email, phone, and links from text."""
        # Email
        email_match = EMAIL_REGEX.search(text)
        email = email_match.group(0) if email_match else None

        # Phone
        phone_match = PHONE_REGEX.search(text)
        phone = phone_match.group(0).strip() if phone_match else None

        # LinkedIn
        linkedin_match = LINKEDIN_REGEX.search(text)
        linkedin_url = linkedin_match.group(0) if linkedin_match else None
        if linkedin_url and not linkedin_url.startswith("http"):
            linkedin_url = f"https://{linkedin_url}"

        # GitHub
        github_match = GITHUB_REGEX.search(text)
        github_url = github_match.group(0) if github_match else None
        if github_url and not github_url.startswith("http"):
            github_url = f"https://{github_url}"

        # Name heuristic: Usually the first non-empty line of the resume
        first_lines = [line.strip() for line in text.split("\n") if line.strip()]
        candidate_name: str | None = None
        for line in first_lines[:3]:
            # If line is short, doesn't contain email, phone, or URL, likely candidate name
            if len(line) < 50 and not any(
                x in line for x in ("@", "http", "www.", "+1")
            ):
                candidate_name = line
                break

        return ContactInfo(
            name=candidate_name,
            email=email,
            phone=phone,
            linkedin_url=linkedin_url,
            github_url=github_url,
        )

    def _extract_sections(self, text: str) -> tuple[list[str], dict[str, str]]:
        """Identify section headers and split content into raw section blocks."""
        lines = text.split("\n")
        detected_sections: list[str] = []
        section_boundaries: list[tuple[str, int]] = []

        for idx, raw_line in enumerate(lines):
            line = raw_line.strip()
            if not line or len(line) > 50:
                continue

            # Strip trailing colons or dashes from headers
            cleaned_header = re.sub(r"[:\-_]+$", "", line).strip()

            for sec_name, pattern in SECTION_PATTERNS.items():
                if pattern.match(cleaned_header) and sec_name not in [
                    s[0] for s in section_boundaries
                ]:
                    section_boundaries.append((sec_name, idx))
                    detected_sections.append(sec_name)
                    break

        # Slice text between section boundaries
        raw_sections: dict[str, str] = {}
        for i, (sec_name, start_idx) in enumerate(section_boundaries):
            end_idx = (
                section_boundaries[i + 1][1]
                if i + 1 < len(section_boundaries)
                else len(lines)
            )
            section_content = "\n".join(lines[start_idx + 1 : end_idx]).strip()
            raw_sections[sec_name] = section_content

        return detected_sections, raw_sections

    def _parse_skills(self, skills_text: str) -> list[SkillCategory]:
        """Parse raw skills section text into categorized skill entries."""
        if not skills_text:
            return []

        categories: list[SkillCategory] = []
        lines = [line.strip() for line in skills_text.split("\n") if line.strip()]

        for line in lines:
            # Check for "Category: skill1, skill2" pattern
            if ":" in line:
                cat_name, items_str = line.split(":", 1)
                items = [
                    item.strip()
                    for item in re.split(r"[,|•·/]", items_str)
                    if item.strip()
                ]
                if items:
                    categories.append(
                        SkillCategory(category=cat_name.strip(), skills=items)
                    )
            else:
                items = [
                    item.strip() for item in re.split(r"[,|•·/]", line) if item.strip()
                ]
                if items:
                    categories.append(
                        SkillCategory(category="Technical Skills", skills=items)
                    )

        return categories


# Alias for backward and forward compatibility
DocumentParserService = PDFParserService
