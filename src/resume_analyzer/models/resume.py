"""Domain models representing parsed resume components and structures.

These Pydantic models represent the extracted resume contents, structured
into standardized sections (contact info, work experience, education, skills,
projects, certifications, and document metadata).
"""

from pydantic import BaseModel, ConfigDict, Field


class ContactInfo(BaseModel):
    """Personal and contact information extracted from a resume."""

    model_config = ConfigDict(frozen=True)

    name: str | None = Field(default=None, description="Full name of the candidate")
    email: str | None = Field(default=None, description="Primary email address")
    phone: str | None = Field(default=None, description="Phone number")
    location: str | None = Field(
        default=None, description="City, State, Country or Region"
    )
    linkedin_url: str | None = Field(default=None, description="LinkedIn profile URL")
    github_url: str | None = Field(
        default=None, description="GitHub profile or portfolio URL"
    )
    portfolio_url: str | None = Field(
        default=None, description="Personal website or portfolio URL"
    )


class WorkExperience(BaseModel):
    """Work experience entry."""

    model_config = ConfigDict(frozen=True)

    company: str = Field(description="Company or organization name")
    role: str = Field(description="Job title or role")
    start_date: str | None = Field(
        default=None, description="Start date (e.g. 'Jan 2022', '2021')"
    )
    end_date: str | None = Field(
        default=None, description="End date (e.g. 'Present', 'Dec 2023')"
    )
    is_current: bool = Field(
        default=False, description="Whether this is the candidate's current position"
    )
    location: str | None = Field(
        default=None, description="Job location (City/State/Remote)"
    )
    bullet_points: list[str] = Field(
        default_factory=list, description="Responsibilities and achievements"
    )
    technologies: list[str] = Field(
        default_factory=list, description="Technologies or tools mentioned in role"
    )


class Education(BaseModel):
    """Education history entry."""

    model_config = ConfigDict(frozen=True)

    institution: str = Field(description="University, college, or school name")
    degree: str = Field(
        description="Degree level (e.g. 'Bachelor of Science', 'Master of Arts')"
    )
    field_of_study: str | None = Field(
        default=None, description="Major, field of study, or concentration"
    )
    graduation_date: str | None = Field(
        default=None, description="Graduation year or date string"
    )
    gpa: str | None = Field(default=None, description="Reported GPA or honors")
    honors: list[str] = Field(
        default_factory=list, description="Awards, dean's list, or accolades"
    )


class SkillCategory(BaseModel):
    """Categorized technical and soft skills."""

    model_config = ConfigDict(frozen=True)

    category: str = Field(
        description="Category name (e.g. 'Languages', 'Frameworks', 'DevOps')"
    )
    skills: list[str] = Field(
        default_factory=list, description="List of skills in this category"
    )


class Project(BaseModel):
    """Key project showcase."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(description="Project name or title")
    description: str | None = Field(
        default=None, description="Summary of project goals and implementation"
    )
    technologies: list[str] = Field(default_factory=list, description="Tech stack used")
    url: str | None = Field(default=None, description="Live link or repository URL")
    bullet_points: list[str] = Field(
        default_factory=list, description="Key features and achievements"
    )


class Certification(BaseModel):
    """Professional certifications and licenses."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(description="Certification name")
    issuer: str | None = Field(
        default=None, description="Issuing organization (e.g. AWS, Microsoft, Google)"
    )
    date_obtained: str | None = Field(
        default=None, description="Date obtained or expiration"
    )
    credential_id: str | None = Field(
        default=None, description="Credential ID or verification link"
    )


class DocumentMetadata(BaseModel):
    """Technical and structural metadata about the parsed PDF."""

    model_config = ConfigDict(frozen=True)

    filename: str = Field(description="Name of the parsed file")
    file_size_bytes: int = Field(description="File size in bytes")
    page_count: int = Field(description="Total number of pages")
    has_text_layer: bool = Field(
        description="Whether the document contains machine-readable text"
    )
    is_encrypted: bool = Field(
        default=False, description="Whether the PDF was password-protected"
    )
    word_count: int = Field(default=0, description="Total word count in document")
    character_count: int = Field(
        default=0, description="Total character count in document"
    )


class ParsedResume(BaseModel):
    """Complete parsed resume entity containing structured data and raw text."""

    model_config = ConfigDict(frozen=True)

    raw_text: str = Field(description="Complete raw text extracted from the document")
    metadata: DocumentMetadata = Field(description="Document metadata and statistics")
    contact_info: ContactInfo = Field(
        default_factory=ContactInfo, description="Extracted contact information"
    )
    summary: str | None = Field(
        default=None, description="Professional summary or objective statement"
    )
    work_experiences: list[WorkExperience] = Field(
        default_factory=list,
        description="Extracted work history entries",
    )
    education: list[Education] = Field(
        default_factory=list,
        description="Extracted educational background",
    )
    skills: list[SkillCategory] = Field(
        default_factory=list,
        description="Extracted skills grouped by category",
    )
    projects: list[Project] = Field(
        default_factory=list,
        description="Extracted personal or professional projects",
    )
    certifications: list[Certification] = Field(
        default_factory=list,
        description="Extracted licenses and certifications",
    )
    detected_sections: list[str] = Field(
        default_factory=list,
        description="List of detected section headers in reading order",
    )
