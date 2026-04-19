from functools import lru_cache
from openai import OpenAI
from . import config, db, embed


@lru_cache(maxsize=1)
def _openai() -> OpenAI:
    return OpenAI(api_key=config.require("OPENAI_API_KEY", config.OPENAI_API_KEY))


SYSTEM_PROMPT = (
    "You are a retrieval-augmented assistant. Answer the user's question using ONLY the "
    "retrieved context below. Cite sources inline as [title] when you use them. "
    "For image, video, or audio sources (where no text is available), describe what that "
    "source is and cite it by its title. If the context is insufficient, say so."
)


def _format_context(hits: list[dict]) -> str:
    lines = []
    for i, h in enumerate(hits, 1):
        doc = db.get_document(h["document_id"]) or {}
        filename = doc.get("filename", "unknown")
        title = (doc.get("title") or "").strip() or filename
        modality = h.get("modality", "?")
        sim = h.get("similarity", 0.0)
        if h.get("content"):
            body = h["content"]
        else:
            body = f"[{modality} file: {h.get('media_ref') or title}]"
        lines.append(f"[{i}] title={title} filename={filename} modality={modality} similarity={sim:.3f}\n{body}")
    return "\n\n".join(lines) if lines else "(no results)"


def answer(question: str, top_k: int | None = None) -> dict:
    k = top_k or config.TOP_K
    q_vec = embed.embed_text(question)
    hits = db.match(q_vec, k)

    # Enrich hits with title/filename for the UI.
    for h in hits:
        doc = db.get_document(h["document_id"]) or {}
        filename = doc.get("filename", "unknown")
        h["filename"] = filename
        h["title"] = (doc.get("title") or "").strip() or filename
        h["file_path"] = doc.get("file_path")

    context = _format_context(hits)
    prompt = f"Context:\n{context}\n\nQuestion: {question}"

    resp = _openai().responses.create(
        model=config.OPENAI_MODEL,
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return {"answer": resp.output_text, "hits": hits}
