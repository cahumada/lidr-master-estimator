from __future__ import annotations

import io
from dataclasses import dataclass

from docx import Document
from pypdf import PdfReader


@dataclass(slots=True)
class AttachmentPayload:
    filename: str
    content_type: str
    data: bytes


def extract_text_from_attachments(attachments: list[AttachmentPayload]) -> str:
    blocks: list[str] = []
    for attachment in attachments:
        ext = attachment.filename.lower().rsplit(".", 1)[-1] if "." in attachment.filename else ""
        if ext == "pdf":
            text = _extract_pdf_text(attachment.data)
        elif ext == "docx":
            text = _extract_docx_text(attachment.data)
        else:
            raise ValueError(f"Adjunto no soportado: {attachment.filename}. Solo PDF y DOCX.")
        if text.strip():
            blocks.append(f"--- attachment: {attachment.filename} ---\n{text.strip()}")
    return "\n\n".join(blocks).strip()


def _extract_pdf_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    return "\n".join(page for page in pages if page)


def _extract_docx_text(data: bytes) -> str:
    document = Document(io.BytesIO(data))
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    return "\n".join(paragraphs)
