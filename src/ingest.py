from pathlib import Path
from . import db, embed, chunking

TEXT_EXT = {".txt", ".md", ".rst", ".py", ".js", ".ts", ".json", ".csv", ".log", ".html", ".xml"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".flac", ".ogg"}
PDF_EXT = {".pdf"}

MIME = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".gif": "image/gif",
    ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".mkv": "video/x-matroska",
    ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4",
    ".flac": "audio/flac", ".ogg": "audio/ogg",
    ".pdf": "application/pdf",
}


def classify(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in TEXT_EXT: return "text"
    if ext in PDF_EXT: return "pdf"
    if ext in IMAGE_EXT: return "image"
    if ext in VIDEO_EXT: return "video"
    if ext in AUDIO_EXT: return "audio"
    return "text"  # fall through: try as text


def process_file(path: Path, title: str) -> dict:
    """Ingest one file: insert document row, chunk + embed, insert chunks. Returns summary."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if not title or not title.strip():
        raise ValueError("title is required")

    modality = classify(path)
    size = path.stat().st_size
    doc_id = db.insert_document(title.strip(), path.name, str(path), modality, size)

    count = 0
    try:
        if modality == "text":
            text = path.read_text(encoding="utf-8", errors="replace")
            for idx, chunk in enumerate(chunking.chunk_text(text)):
                vec = embed.embed_text(chunk)
                db.insert_chunk(doc_id, "text", idx, chunk, None, vec)
                count += 1

        elif modality == "pdf":
            for idx, (start_p, end_p, pdf_bytes, preview) in enumerate(chunking.pdf_page_groups(path)):
                vec = embed.embed_bytes(pdf_bytes, "application/pdf")
                media_ref = f"{path.name}#pages={start_p}-{end_p}"
                db.insert_chunk(doc_id, "pdf", idx, preview or None, media_ref, vec)
                count += 1

        elif modality in ("image", "video", "audio"):
            mime = MIME.get(path.suffix.lower(), "application/octet-stream")
            data = path.read_bytes()
            vec = embed.embed_bytes(data, mime)
            db.insert_chunk(doc_id, modality, 0, None, str(path), vec)
            count += 1

        else:
            raise ValueError(f"Unsupported modality for {path.name}")

    except Exception:
        db.delete_document(doc_id)
        raise

    return {"document_id": doc_id, "modality": modality, "chunks": count, "filename": path.name, "title": title.strip()}
