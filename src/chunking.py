from pathlib import Path
from pypdf import PdfReader, PdfWriter
from io import BytesIO


def chunk_text(text: str, chunk_size: int = 1500, overlap: int = 200) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks


def pdf_page_groups(pdf_path: Path, pages_per_group: int = 6) -> list[tuple[int, int, bytes, str]]:
    """Yield (start_page, end_page, pdf_bytes, text_preview) groups of <=6 pages each."""
    reader = PdfReader(str(pdf_path))
    total = len(reader.pages)
    out = []
    for start in range(0, total, pages_per_group):
        end = min(start + pages_per_group, total)
        writer = PdfWriter()
        preview_parts = []
        for i in range(start, end):
            writer.add_page(reader.pages[i])
            try:
                preview_parts.append(reader.pages[i].extract_text() or "")
            except Exception:
                preview_parts.append("")
        buf = BytesIO()
        writer.write(buf)
        preview = "\n".join(preview_parts).strip()[:2000]
        out.append((start + 1, end, buf.getvalue(), preview))
    return out
