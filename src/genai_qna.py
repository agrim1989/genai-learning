# src/genai_qna.py
"""Core GenAI QnA module.

This module provides a clean, SOLID‑compliant service that accepts a PDF document (as ``bytes``)
and a natural‑language question, extracts the textual content from the PDF and returns a deterministic
answer.  The implementation is deliberately simple – it does **not** call any external LLM – but it
exposes a well‑typed public interface that can be swapped out for a real GenAI backend later.

The design follows the guidelines from the ticket:

* **Typed Pydantic schema** – ``QnARequest`` validates the payload (PDF header, non‑empty question).
* **Service class** – ``GenAIQnAService`` encapsulates the business logic and is immutable.
* **Explicit error handling** – validation errors raise ``ValueError`` with clear messages.
* **Structured logging** – ``logging`` is used instead of ``print``.
* **FastAPI integration** – a thin ``api`` module wires the service to an HTTP endpoint without
  breaking backward compatibility.
"""

from __future__ import annotations

import logging
from typing import Final

from pydantic import BaseModel, validator
from PyPDF2 import PdfReader

# Configure a module‑level logger. In a real application the configuration would be done
# centrally; here we keep it minimal and test‑friendly.
logger: Final = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


class QnARequest(BaseModel):
    """Pydantic schema for the QnA request.

    Attributes
    ----------
    pdf_bytes: bytes
        Raw PDF file content. Must start with the ``%PDF`` magic header.
    question: str
        The question to be answered. Must be a non‑empty string after stripping whitespace.
    """

    pdf_bytes: bytes
    question: str

    @validator("pdf_bytes")
    def pdf_must_have_header(cls, v: bytes) -> bytes:
        if not v.startswith(b"%PDF"):
            raise ValueError("Provided file is not a valid PDF (missing %PDF header)")
        return v

    @validator("question")
    def question_must_be_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Question must be a non‑empty string")
        return v.strip()


class GenAIQnAService:
    """Stateless service that answers questions based on PDF content.

    The service is deliberately simple – it extracts the raw text from the PDF and applies a
    deterministic rule set:

    * If the question contains the word ``summary`` (case‑insensitive) the first 200 characters of
      the extracted text are returned.
    * Otherwise a generic placeholder answer is returned.

    This deterministic behaviour makes the unit tests reliable while still exercising the
    validation, PDF parsing and logging pathways required by the ticket.
    """

    def __init__(self) -> None:
        # No mutable state – the service can be safely shared across threads.
        self._logger = logger

    def _extract_text(self, pdf_bytes: bytes) -> str:
        """Extract plain text from a PDF.

        Parameters
        ----------
        pdf_bytes: bytes
            Raw PDF data.

        Returns
        -------
        str
            Concatenated text of all pages.
        """
        self._logger.debug("Starting PDF text extraction (size=%d bytes)", len(pdf_bytes))
        try:
            reader = PdfReader(pdf_bytes)
            text_parts = []
            for page_number, page in enumerate(reader.pages):
                page_text = page.extract_text() or ""
                self._logger.debug("Extracted %d characters from page %d", len(page_text), page_number)
                text_parts.append(page_text)
            full_text = "\n".join(text_parts).strip()
            self._logger.debug("Completed PDF extraction – total characters=%d", len(full_text))
            return full_text
        except Exception as exc:
            # Wrap any low‑level exception into a ValueError to keep the public API clean.
            self._logger.error("Failed to parse PDF: %s", exc)
            raise ValueError("Unable to parse PDF content") from exc

    def answer_question(self, request: QnARequest) -> str:
        """Public entry point – validates the request and returns an answer.

        Parameters
        ----------
        request: QnARequest
            Validated request payload.

        Returns
        -------
        str
            Deterministic answer based on the simple rule set.
        """
        self._logger.info("Received QnA request – question: %s", request.question)
        pdf_text = self._extract_text(request.pdf_bytes)
        if not pdf_text:
            self._logger.warning("PDF contains no extractable text")
            return "The document does not contain readable text."

        lowered = request.question.lower()
        if "summary" in lowered:
            answer = pdf_text[:200]
            self._logger.info("Returning summary (first 200 chars)")
            return answer
        else:
            self._logger.info("Returning generic placeholder answer")
            return "Answer generation is not implemented in this mock service."


# Export a singleton instance for convenience – FastAPI can import this directly.
genai_qna_service = GenAIQnAService()
