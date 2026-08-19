"""Abstract base class for LLM client implementations.

Provides an interface for generating text and structured JSON responses
from LLMs (Gemini, Mock, etc.) with dependency inversion.
"""

from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class BaseLLMClient(ABC):
    """Abstract interface for LLM client providers."""

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate a raw text response from the LLM.

        Args:
            prompt: User/input prompt for the LLM.
            system_instruction: Optional system instruction guiding model behavior.

        Returns:
            The raw generated string response.

        Raises:
            LLMConnectionError: If the API endpoint is unreachable.
            LLMRateLimitError: If rate limits are exceeded.
            LLMResponseError: If the model returns an invalid or error response.
        """
        raise NotImplementedError

    @abstractmethod
    async def generate_json(
        self,
        prompt: str,
        schema: type[T],
        system_instruction: str | None = None,
    ) -> T:
        """Generate and parse a structured response validated against a Pydantic model.

        Args:
            prompt: User/input prompt for the LLM.
            schema: The Pydantic model class to validate the structured output against.
            system_instruction: Optional system instruction guiding model behavior.

        Returns:
            An instance of the schema populated with validated data from the model.

        Raises:
            LLMConnectionError: If the API endpoint is unreachable.
            LLMRateLimitError: If rate limits are exceeded.
            LLMResponseError: If the model response fails schema validation or JSON decoding.
        """
        raise NotImplementedError

    @abstractmethod
    async def extract_text_from_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/png",
    ) -> str:
        """Extract and transcribe text from an image using multimodal vision capabilities.

        Args:
            image_bytes: Raw bytes of the image file.
            mime_type: MIME type of the image (e.g. 'image/png', 'image/jpeg', 'image/webp').

        Returns:
            Transcribed text content from the image.
        """
        raise NotImplementedError
