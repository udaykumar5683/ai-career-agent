from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document
from pypdf import PdfReader


class ResumeParserError(Exception):
    pass


def parse_resume(file_name: str, file_bytes: bytes) -> str:
    suffix = Path(file_name).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if suffix == ".docx":
        document = Document(BytesIO(file_bytes))
        return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()
    if suffix == ".txt":
        return file_bytes.decode("utf-8", errors="ignore").strip()
    raise ResumeParserError("Unsupported file format. Please upload PDF, DOCX, or TXT.")
