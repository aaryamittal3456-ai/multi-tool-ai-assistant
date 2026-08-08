"""
file_reader.py
---------------
Extracts plain text from uploaded files (PDF, DOCX, TXT) so every AI
feature can work with a simple string, regardless of the original format.
"""

import io
from typing import Union

import pdfplumber
from docx import Document


def extract_text(file_bytes: bytes, filename: str) -> str:
    """
    Extract plain text from a file's raw bytes based on its extension.

    Args:
        file_bytes: Raw bytes of the uploaded file.
        filename: Original filename (used to detect type by extension).

    Returns:
        Extracted plain text. Empty string if nothing could be extracted.

    Raises:
        ValueError: if the file type is unsupported.
    """
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext == "pdf":
        return _extract_pdf(file_bytes)
    elif ext == "docx":
        return _extract_docx(file_bytes)
    elif ext == "txt":
        return file_bytes.decode("utf-8", errors="ignore")
    else:
        raise ValueError(f"Unsupported file type: .{ext}. Use PDF, DOCX, or TXT.")


def _extract_pdf(file_bytes: bytes) -> str:
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
