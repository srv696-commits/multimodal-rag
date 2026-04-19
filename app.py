from pathlib import Path
import streamlit as st

from src import config, db, ingest, query

st.set_page_config(page_title="AI Assistant", layout="wide", initial_sidebar_state="expanded")

# --- Claude.ai-style CSS ---
st.markdown(
    """
    <style>
      /* Hide default Streamlit chrome */
      #MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }
      .stDeployButton { display: none; }

      /* Base typography — Claude uses a warm serif for body */
      html, body, [class*="css"] {
        font-family: "Söhne", "Charter", "Georgia", "Iowan Old Style", "Times New Roman", serif;
        -webkit-font-smoothing: antialiased;
      }
      code, pre, kbd, samp {
        font-family: "ui-monospace", "SF Mono", "Menlo", "Consolas", monospace;
      }

      /* Centered main column — Claude-style */
      section.main > div.block-container {
        max-width: 780px;
        padding-top: 3rem;
        padding-bottom: 6rem;
      }

      /* Sidebar: thin, dark, subtle */
      section[data-testid="stSidebar"] {
        background: #1A1917;
        border-right: 1px solid #2E2C2A;
        width: 240px !important;
      }
      section[data-testid="stSidebar"] .block-container {
        padding-top: 2rem;
      }
      .sidebar-brand {
        font-size: 1.15rem;
        font-weight: 600;
        letter-spacing: -0.01em;
        color: #F5F4EF;
        padding: 0 0.25rem 1.25rem;
        border-bottom: 1px solid #2E2C2A;
        margin-bottom: 1rem;
      }
      .sidebar-brand .dot {
        display: inline-block; width: 8px; height: 8px; border-radius: 50%;
        background: #CC785C; margin-right: 8px; vertical-align: middle;
      }

      /* Radio nav — make it look like a nav list */
      section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 2px; }
      section[data-testid="stSidebar"] div[role="radiogroup"] label {
        padding: 8px 12px;
        border-radius: 10px;
        cursor: pointer;
        color: #D8D5CC;
        font-family: "Söhne", "Georgia", serif;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background: #262624;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label[data-checked="true"] {
        background: #2E2C2A;
        color: #FFFFFF;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {
        display: none;  /* hide radio dot */
      }

      /* Buttons — rounded, gentle */
      .stButton > button, .stDownloadButton > button {
        border-radius: 10px;
        border: 1px solid #3A3836;
        background: #262624;
        color: #F5F4EF;
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: background 0.15s ease;
      }
      .stButton > button:hover { background: #2E2C2A; border-color: #4A4744; }
      .stButton > button[kind="primary"] {
        background: #CC785C;
        border-color: #CC785C;
        color: #1F1E1D;
      }
      .stButton > button[kind="primary"]:hover { background: #D88A6E; border-color: #D88A6E; }
      .stButton > button:disabled { opacity: 0.45; }

      /* Inputs */
      .stTextInput input, .stTextArea textarea, .stNumberInput input {
        border-radius: 10px !important;
        background: #262624 !important;
        border: 1px solid #3A3836 !important;
        color: #F5F4EF !important;
      }
      .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: #CC785C !important;
        box-shadow: 0 0 0 1px #CC785C !important;
      }

      /* Expander */
      .streamlit-expanderHeader, details > summary {
        border-radius: 10px !important;
        background: #262624 !important;
      }
      div[data-testid="stExpander"] {
        border: 1px solid #2E2C2A;
        border-radius: 12px;
        margin-bottom: 8px;
        background: #1F1E1D;
      }

      /* File uploader */
      section[data-testid="stFileUploadDropzone"] {
        border-radius: 12px;
        border: 1.5px dashed #3A3836;
        background: #201F1D;
      }

      /* Answer card */
      .answer-card {
        background: #262624;
        border: 1px solid #2E2C2A;
        border-radius: 16px;
        padding: 24px 28px;
        margin-top: 8px;
        line-height: 1.7;
        font-size: 1.02rem;
      }

      /* Library item */
      .lib-item {
        padding: 14px 16px;
        border: 1px solid #2E2C2A;
        border-radius: 12px;
        margin-bottom: 10px;
        background: #201F1D;
      }
      .lib-title { font-size: 1.05rem; font-weight: 600; color: #F5F4EF; }
      .lib-meta { font-size: 0.82rem; color: #9A968C; margin-top: 2px; font-family: "ui-monospace", monospace; }

      /* Page title */
      .page-title {
        font-size: 1.75rem;
        font-weight: 600;
        letter-spacing: -0.02em;
        margin-bottom: 0.25rem;
        color: #F5F4EF;
      }
      .page-sub { color: #9A968C; font-size: 0.92rem; margin-bottom: 2rem; }

      /* Source chip */
      .src-label { font-weight: 600; color: #F5F4EF; }
      .src-meta { color: #9A968C; font-size: 0.82rem; font-family: "ui-monospace", monospace; }

      /* Slider accent */
      div[data-baseweb="slider"] div[role="slider"] { background: #CC785C !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Sidebar nav ---
with st.sidebar:
    st.markdown('<div class="sidebar-brand"><span class="dot"></span>AI Assistant</div>', unsafe_allow_html=True)
    nav = st.radio("Navigation", ["Chat", "Upload", "Library"], label_visibility="collapsed")
    st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)
    st.caption(f"Model: `{config.GEMINI_EMBEDDING_MODEL}`")
    st.caption(f"LLM: `{config.OPENAI_MODEL}`")


# --- Chat ---
if nav == "Chat":
    st.markdown('<div class="page-title">Ask your library</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Multimodal retrieval across text, PDFs, images, video, and audio.</div>', unsafe_allow_html=True)

    question = st.text_area("Message", height=120, placeholder="Ask anything about your documents…", label_visibility="collapsed")
    c1, c2 = st.columns([1, 4])
    with c1:
        top_k = st.slider("Top K", 1, 20, config.TOP_K, label_visibility="collapsed")
    with c2:
        ask = st.button("Ask", type="primary", disabled=not question.strip(), use_container_width=False)

    if ask:
        with st.spinner("Retrieving + reasoning…"):
            try:
                result = query.answer(question, top_k=top_k)
            except Exception as e:
                st.error(str(e))
                result = None

        if result:
            st.markdown(f'<div class="answer-card">{result["answer"]}</div>', unsafe_allow_html=True)
            st.markdown("<div style='height: 1.5rem'></div>", unsafe_allow_html=True)
            st.markdown("##### Sources")
            for i, h in enumerate(result["hits"], 1):
                label = h.get("title") or h.get("filename") or "source"
                header = f"[{i}] {label}  ·  {h['modality']}  ·  sim {h['similarity']:.3f}"
                with st.expander(header):
                    if h.get("content"):
                        st.write(h["content"])
                    path = h.get("file_path")
                    if path and Path(path).exists():
                        m = h["modality"]
                        if m == "image":
                            st.image(path)
                        elif m == "video":
                            st.video(path)
                        elif m == "audio":
                            st.audio(path)
                        else:
                            st.caption(f"`{path}`")


# --- Upload ---
elif nav == "Upload":
    st.markdown('<div class="page-title">Upload & embed</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-sub">Files saved to <code>{config.UPLOAD_DIR}</code> and embedded into Supabase.</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Drop files (text, PDF, image, video, audio)",
        accept_multiple_files=True,
        type=None,
        label_visibility="collapsed",
    )

    titles: dict[str, str] = {}
    if uploaded:
        st.markdown("##### Title each document")
        for up in uploaded:
            titles[up.name] = st.text_input(
                f"Title for {up.name}",
                key=f"title-{up.name}",
                placeholder=f"e.g. Saurav's resume",
            )

        all_titled = all(t.strip() for t in titles.values())
        if not all_titled:
            st.caption("Enter a title for every file to enable embedding.")

        if st.button("Embed now", type="primary", disabled=not all_titled):
            progress = st.progress(0.0)
            for i, up in enumerate(uploaded, 1):
                dest = config.UPLOAD_DIR / up.name
                with open(dest, "wb") as f:
                    f.write(up.getbuffer())
                try:
                    with st.spinner(f"Embedding {up.name}…"):
                        result = ingest.process_file(dest, title=titles[up.name])
                    st.success(f"{titles[up.name]} — {result['chunks']} chunk(s) [{result['modality']}]")
                except Exception as e:
                    st.error(f"{up.name}: {e}")
                progress.progress(i / len(uploaded))
            progress.empty()

    st.markdown("<div style='height: 2rem'></div>", unsafe_allow_html=True)
    st.markdown("##### Or embed files already in `./data/uploads/`")
    existing = sorted([p for p in config.UPLOAD_DIR.iterdir() if p.is_file()])
    if not existing:
        st.caption("(empty)")
    else:
        chosen = st.multiselect("Select files", [p.name for p in existing], label_visibility="collapsed")
        existing_titles: dict[str, str] = {}
        for name in chosen:
            existing_titles[name] = st.text_input(
                f"Title for {name}", key=f"existing-title-{name}", placeholder="Document title"
            )
        all_titled = chosen and all(t.strip() for t in existing_titles.values())
        if st.button("Embed selected", disabled=not all_titled):
            for name in chosen:
                p = config.UPLOAD_DIR / name
                try:
                    with st.spinner(f"Embedding {name}…"):
                        result = ingest.process_file(p, title=existing_titles[name])
                    st.success(f"{existing_titles[name]} — {result['chunks']} chunk(s) [{result['modality']}]")
                except Exception as e:
                    st.error(f"{name}: {e}")


# --- Library ---
elif nav == "Library":
    st.markdown('<div class="page-title">Library</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">All embedded documents.</div>', unsafe_allow_html=True)

    docs = db.list_documents()
    if not docs:
        st.caption("No documents yet.")
    for d in docs:
        title = (d.get("title") or "").strip() or d["filename"]
        cols = st.columns([6, 1])
        with cols[0]:
            st.markdown(
                f'<div class="lib-item">'
                f'<div class="lib-title">{title}</div>'
                f'<div class="lib-meta">{d["filename"]}  ·  {d["file_type"]}  ·  {d["uploaded_at"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with cols[1]:
            st.markdown("<div style='height: 12px'></div>", unsafe_allow_html=True)
            if st.button("Delete", key=f"del-{d['id']}"):
                db.delete_document(d["id"])
                st.rerun()
