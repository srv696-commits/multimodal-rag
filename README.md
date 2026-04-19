# Multimodal RAG — Gemini Embedding 2 + Supabase + gpt-5-codex

A local RAG app that embeds text, PDFs, images, videos, and audio with **Gemini Embedding 2**, stores vectors in **Supabase (pgvector)**, and answers questions with **OpenAI `gpt-5-codex`**. Streamlit GUI.

## 1. Where to upload your documents

- **Via the GUI**: open the **Upload & Embed** tab, drag files in, click **Embed now**.
- **Via the filesystem**: drop files directly into `./data/uploads/`, then use the "Embed files already in ./data/uploads/" section.

Supported types:
- Text/code: `.txt`, `.md`, `.rst`, `.py`, `.js`, `.ts`, `.json`, `.csv`, `.log`, `.html`, `.xml`
- PDF: `.pdf` (processed in groups of ≤6 pages per Gemini call)
- Images: `.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`
- Videos: `.mp4`, `.mov`, `.webm`, `.mkv` (≤120s per file for best results)
- Audio: `.mp3`, `.wav`, `.m4a`, `.flac`, `.ogg`

## 2. How documents are processed and embedded

1. The file is classified by extension into a modality (`text | pdf | image | video | audio`).
2. A row is inserted into the `documents` table (filename, path, modality, bytes).
3. Depending on modality:
   - **Text**: split into ~1500-char chunks with 200-char overlap; each chunk is embedded with `gemini-embedding-2-preview` as text.
   - **PDF**: pages are grouped into batches of up to 6; each batch is sent as raw PDF bytes to Gemini Embedding 2 (native PDF understanding). Extracted text is stored as a preview for the LLM to cite.
   - **Image / Video / Audio**: the raw bytes are sent directly to Gemini Embedding 2 at the corresponding MIME type. No transcription or captioning needed — the embeddings live in the same space as text.
4. Each resulting 1536-dim vector is written to the `chunks` table with `modality`, `chunk_index`, optional `content` (for text/PDF previews), and `media_ref`.
5. An HNSW cosine index on `chunks.embedding` makes nearest-neighbor search fast.

`EMBEDDING_DIM` defaults to **1536** (Matryoshka-truncated from 3072) because pgvector's HNSW index caps at 2000 dims.

## 3. How to run queries

1. Open the **Query** tab in the GUI.
2. Type a question, choose Top-K, press **Ask**.
3. The app:
   - Embeds the question with Gemini Embedding 2 (text mode).
   - Calls the Postgres function `match_chunks(embedding, k)` via Supabase RPC to get the nearest chunks.
   - Builds a context string (text content for text/PDF; filename+modality tag for image/video/audio).
   - Sends it to `gpt-5-codex` via the OpenAI Responses API with a citation-enforcing system prompt.
   - Renders the answer and a collapsible **Sources** list showing similarity, preview text, and inline preview for image/video/audio.

## 4. Setup

### Prerequisites
- Python 3.11+
- A Supabase project (already created: ref `bxpjbilvnzpnxjvlcsup`, URL pre-filled in `.env`)
- API keys for Gemini, OpenAI, and Supabase service-role

### Install
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configure
Edit `.env` (already created from `.env.example`):

```
GEMINI_API_KEY=<your Google AI Studio key>
OPENAI_API_KEY=<your OpenAI key>
SUPABASE_URL=https://bxpjbilvnzpnxjvlcsup.supabase.co   # pre-filled
SUPABASE_SERVICE_ROLE_KEY=<from Supabase dashboard → Project Settings → API>
SUPABASE_PROJECT_REF=bxpjbilvnzpnxjvlcsup               # pre-filled
```

The service-role key is required because the schema has RLS enabled (service role bypasses RLS).

Get your service-role key:
- Supabase dashboard → your `gemini-rag` project → **Project Settings → API** → *Service role key*.

### Run
```bash
streamlit run app.py
```

Open http://localhost:8501.

## 5. Project structure

```
.
├── app.py                      # Streamlit GUI
├── requirements.txt
├── .env / .env.example
├── migrations/001_init.sql     # pgvector schema (also applied via Supabase MCP)
├── src/
│   ├── config.py               # env loader
│   ├── db.py                   # Supabase client + insert/search helpers
│   ├── embed.py                # Gemini Embedding 2 wrapper (text + bytes)
│   ├── chunking.py             # text chunker + PDF page grouping
│   ├── ingest.py               # modality router: file → chunks → embeddings → DB
│   └── query.py                # embed query → match_chunks → gpt-5-codex
└── data/uploads/               # drop files here
```

## 6. Troubleshooting

- **`Missing required env var`** — fill the blanks in `.env`.
- **`permission denied for table documents`** — you put the anon key in `SUPABASE_SERVICE_ROLE_KEY`. Paste the service-role key instead.
- **Embedding fails for a large video** — Gemini Embedding 2 handles up to 120s of video per call. Trim the clip or split it.
- **Model ID rejected** — override with `GEMINI_EMBEDDING_MODEL=...` in `.env` if the API uses a different identifier in your region/account.
