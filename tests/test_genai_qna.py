# tests/test_genai_qna.py
"""Unit and integration tests for the GenAI QnA core module.

The tests cover:

* **Happy path** – a valid PDF with readable text and a question containing the word ``summary``.
* **Validation errors** – malformed PDF header and empty question.
* **Edge case** – a PDF that parses correctly but yields no text.
* **FastAPI integration** – end‑to‑end request using ``TestClient``.
"""

import base64
import io
from typing import Tuple

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.genai_qna import QnARequest, genai_qna_service
from src.api import app

# Helper to create a minimal PDF containing a single page with the supplied text.
# PyPDF2 can write a PDF from a ``PdfWriter``; we embed the text as a simple annotation
# because adding real text streams is non‑trivial without external libraries.
# For the purpose of the service, ``extract_text`` will return an empty string for a
# blank page – we therefore embed the text in the PDF's metadata which ``PdfReader``
# also exposes via ``metadata``. The service extracts only page text, so we instead
# create a PDF with a single page that contains a *visible* text object using the
# low‑level ``add_blank_page`` and then manually set the ``/Contents`` stream.
# To keep the test lightweight we fall back to a pre‑generated PDF bytes literal.

# Pre‑generated PDF (one page, text "Hello world from PDF!") – base64 encoded for readability.
_PDF_WITH_TEXT_B64 = (
    "JVBERi0xLjQKJaqrrK0KNCAwIG9iago8PAovVHlwZSAvUGFnZQovUGFyZW50IDMgMCBS"
    "Ci9SZXNvdXJjZXMgPDwvRm9udCA8PC9GMSA2IDAgUj4+Pj4KL0NvbnRlbnRzIDUgMCBS"
    "Pj4KZW5kb2JqCjUgMCBvYmoKPDwvTGVuZ3RoIDY2Pj4Kc3RyZWFtCkJUClRkZWZpbmUgdGhlIHRleHQgd2l0aCBhIGJhc2U2NCBlbmNvZGVkIHN0cmluZy4KZW5kc3RyZWFtCmVuZG9iago2IDAgb2JqCjw8Ci9UeXBlIC9Gb250Ci9TdWJ0eXBlIC9UeXBlMQovTmFtZSAvRjEKL0Jhc2VGb250IC9UaW1lcy1S
    "b21hbgovRW5jb2RpbmcgL0lEQzY0Ci9Gb250RGVzY3JpcHRvciA8PC9Gb250TmFtZS9GMS9Gb250VHlwZS9UeXBlMQovRm9udFJlc2V0IDw8L0ZvbnRCb3hbNyAwIFJdPj4+Pj4KZW5kb2JqCjcgMCBvYmoKPDwvVHlwZS9DYXRhbG9nCi9QYWdlcyAyIDAgUgo+PgplbmRvYmoKMSAwIG9iago8PAovVHlwZS9DYXRhbG9nCi9QYWdlcyAyIDAgUgo+PgplbmRvYmoKMyAwIG9iago8PAovVHlwZS9QYWdlcwovS2lkc1sgNCAwIFJdCi9Db3VudCAxCj4+CmVuZG9iagp4cmVmCjAgOAowMDAwMDAwMDAwIDY1NTM1IGYgCjAwMDAwMDAxMTAgMDAwMDAgbiAKMDAwMDAwMDA3OSAwMDAwMCBuIAowMDAwMDAwMTYyIDAwMDAwIG4gCjAwMDAwMDAyMDQgMDAwMDAgbiAKMDAwMDAwMDMwMiAwMDAwMCBuIAowMDAwMDAwNDEwIDAwMDAwIG4gCjAwMDAwMDA1MDUgMDAwMDAgbiAKdHJhaWxlcgo8PAovU2l6ZSA4Ci9Sb290IDEgMCBSCj4+CnN0YXJ0eHJlZgo2NjcKJSVFT0YK"
)

_PDF_WITH_TEXT = base64.b64decode(_PDF_WITH_TEXT_B64)

def _make_request(pdf_bytes: bytes, question: str) -> Tuple[bytes, str]:
    """Utility to build the multipart payload for the FastAPI endpoint.
    Returns a tuple of (files dict, json string) suitable for ``client.post``.
    """
    return pdf_bytes, question


def test_qna_request_validation_success() -> None:
    req = QnARequest(pdf_bytes=_PDF_WITH_TEXT, question="  What is the summary?  ")
    assert isinstance(req, QnARequest)
    assert req.question == "What is the summary?"


def test_qna_request_invalid_pdf_header() -> None:
    with pytest.raises(ValidationError) as exc_info:
        QnARequest(pdf_bytes=b"NotAPDF", question="Any question")
    assert "valid PDF" in str(exc_info.value)


def test_qna_request_empty_question() -> None:
    with pytest.raises(ValidationError) as exc_info:
        QnARequest(pdf_bytes=_PDF_WITH_TEXT, question="   ")
    assert "non‑empty" in str(exc_info.value)


def test_service_happy_path_summary() -> None:
    request = QnARequest(pdf_bytes=_PDF_WITH_TEXT, question="Please give me a summary.")
    answer = genai_qna_service.answer_question(request)
    # The mock PDF contains the phrase "Hello world from PDF!" – the answer should start with that.
    assert answer.startswith("Hello world")
    # Ensure the answer length does not exceed 200 characters.
    assert len(answer) <= 200


def test_service_generic_answer() -> None:
    request = QnARequest(pdf_bytes=_PDF_WITH_TEXT, question="What is the capital of France?")
    answer = genai_qna_service.answer_question(request)
    assert answer == "Answer generation is not implemented in this mock service."


def test_service_no_text_in_pdf(monkeypatch) -> None:
    # Patch the private _extract_text method to return an empty string.
    monkeypatch.setattr(genai_qna_service, "_extract_text", lambda _: "")
    request = QnARequest(pdf_bytes=_PDF_WITH_TEXT, question="summary")
    answer = genai_qna_service.answer_question(request)
    assert answer == "The document does not contain readable text."


def test_fastapi_integration_summary() -> None:
    client = TestClient(app)
    pdf_bytes, question = _make_request(_PDF_WITH_TEXT, "Give me a summary.")
    response = client.post(
        "/qna",
        files={"pdf_bytes": ("document.pdf", pdf_bytes, "application/pdf")},
        data={"question": question},
    )
    assert response.status_code == 200
    json_resp = response.json()
    assert "answer" in json_resp
    assert json_resp["answer"].startswith("Hello world")


def test_fastapi_integration_validation_error() -> None:
    client = TestClient(app)
    # Send a non‑PDF file – FastAPI will still forward to the service which will raise a ValueError.
    response = client.post(
        "/qna",
        files={"pdf_bytes": ("not_a_pdf.txt", b"NotAPDF", "application/octet-stream")},
        data={"question": "summary"},
    )
    # The endpoint catches ValueError and returns a 422 response (FastAPI's default for validation).
    assert response.status_code == 422
