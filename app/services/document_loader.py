"""
Takes a file saved on disk and pulls the raw text out of it.
Supports PDF, DOCX and TXT. This is the first step of the ingestion
pipeline: file -> raw text -> (next: chunking).
"""

from pypdf import PdfReader
from docx import Document as DocxDocument

from app.utils.logger import logger


def load_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        text_parts.append(page_text)
    return "\n".join(text_parts)


def load_docx(file_path: str) -> str:
    doc = DocxDocument(file_path)
    paragraphs = [p.text for p in doc.paragraphs]
    return "\n".join(paragraphs)


def load_txt(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def load_document_text(file_path: str, file_type: str) -> str:
    """Main entry point used by the ingestion service."""
    file_type = file_type.lower()

    if file_type == "pdf":
        text = load_pdf(file_path)
    elif file_type == "docx":
        text = load_docx(file_path)
    elif file_type == "txt":
        text = load_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    text = text.strip()
    if not text:
        raise ValueError(
            "No readable text found in this file. "
            "(If it's a scanned/image-only PDF, text extraction won't work.)"
        )

    logger.info(f"Loaded {len(text)} characters from {file_path}")
    return text
