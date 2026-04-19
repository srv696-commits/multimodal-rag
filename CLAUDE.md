# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Run / dev

```bash
source .venv/bin/activate
streamlit run app.py                    # http://localhost:8501
```

No tests, no linter wired up. Python 3.11+ (venv was built with 3.14). Dependencies in `requirements.txt`.

When restarting the running server:
```bash
kill $(lsof -ti:8501) 2>/dev/null; .venv/bin/streamlit run app.py
```

## Architecture

Single-user Streamlit RAG app. Three moving parts:

1. **Gemini Embedding 2** (`gemini-embedding-2-preview`) — one embedding space for text, PDF bytes, image bytes, video bytes, audio bytes. Output dim **1536** (Matryoshka-truncated from 3072 because pgvector HNSW caps at 2000).
2. **Supabase / pgvector** — `documents` + `chunks` tables; HNSW cosine index; `match_chunks(embedding, k)` RPC does nearest-neighbour search. Schema has **RLS enabled**, so the app must use the `SUPABASE_SERVICE_ROLE_KEY` (bypasses RLS) — using the anon key will fail with "permission denied for table documents".
3. **OpenAI `gpt-5-codex`** via the Responses API — citation-enforcing system prompt, answers from retrieved context only.

Data flow:

```
file → ingest.classify()        # modality from extension
     → db.insert_document(title, filename, path, modality, bytes)
     → branch by modality:
         text  → chunking.chunk_text (~1500 char, 200 overlap) → embed.embed_text
         pdf   → chunking.pdf_page_groups (≤6 pages/call)      → embed.embed_bytes(pdf)
         media → raw bytes                                      → embed.embed_bytes(mime)
     → db.insert_chunk(doc_id, modality, idx, content|None, media_ref|None, vector)

question → embed.embed_text → db.match (RPC) → enrich hits with title/filename/path
        → query._format_context → OpenAI Responses API → answer + sources
```

If ingestion fails mid-way, `ingest.process_file` rolls back by deleting the document row (cascade drops chunks).

## Layout

- `app.py` — Streamlit UI. Sidebar nav (Chat / Upload / Library). Heavy inline CSS at top gives the Claude.ai look; don't strip it casually. Title is a **required** per-file input on upload.
- `src/config.py` — env loader. All knobs (`GEMINI_EMBEDDING_MODEL`, `EMBEDDING_DIM`, `OPENAI_MODEL`, `TOP_K`) are env-overridable.
- `src/db.py` — thin Supabase helpers. `insert_document` signature is `(title, filename, file_path, file_type, size_bytes)` — **title is first and required**.
- `src/embed.py` — Gemini client wrapper. `embed_text` and `embed_bytes(data, mime_type)` both return a 1536-float list.
- `src/chunking.py` — text chunker + PDF page batcher.
- `src/ingest.py` — modality router; `process_file(path, title)` is the single entry point.
- `src/query.py` — retrieval + LLM call. System prompt asks the model to cite by `[title]`.
- `migrations/` — checked-in SQL (also applied via Supabase MCP to project `bxpjbilvnzpnxjvlcsup`). Apply new migrations through the `mcp__supabase__apply_migration` tool rather than a local psql.
- `data/uploads/` — user-dropped files; also embeddable from disk via the Upload tab.

## Constraints / gotchas

- **Model ID**: the working Gemini model is `gemini-embedding-2-preview` (not `gemini-embedding-2`). Overridable via `GEMINI_EMBEDDING_MODEL`.
- **Schema changes** require a new `migrations/NNN_*.sql` file **and** a call to `mcp__supabase__apply_migration` — the local file alone does nothing.
- **Embedding dim is load-bearing**: `vector(1536)` is hard-coded in the schema and the HNSW index. Changing `EMBEDDING_DIM` without a migration that alters the column will fail at insert time.
- **Video limit**: Gemini Embedding 2 accepts ≤120s per call.
- **PDFs** are embedded as raw bytes (native PDF understanding), not OCR'd. The `content` column stores a text preview only so the LLM has something to cite.
- Streamlit theme/CSS lives in `.streamlit/config.toml` + the inline `<style>` block at the top of `app.py`; the two work together — change both when rethemeing.
