from functools import lru_cache
from supabase import create_client, Client
from . import config


@lru_cache(maxsize=1)
def client() -> Client:
    url = config.require("SUPABASE_URL", config.SUPABASE_URL)
    key = config.require("SUPABASE_SERVICE_ROLE_KEY", config.SUPABASE_SERVICE_ROLE_KEY)
    return create_client(url, key)


def insert_document(title: str, filename: str, file_path: str, file_type: str, size_bytes: int) -> str:
    res = client().table("documents").insert({
        "title": title,
        "filename": filename,
        "file_path": file_path,
        "file_type": file_type,
        "bytes": size_bytes,
    }).execute()
    return res.data[0]["id"]


def insert_chunk(document_id: str, modality: str, chunk_index: int,
                 content: str | None, media_ref: str | None, embedding: list[float]) -> None:
    client().table("chunks").insert({
        "document_id": document_id,
        "modality": modality,
        "chunk_index": chunk_index,
        "content": content,
        "media_ref": media_ref,
        "embedding": embedding,
    }).execute()


def list_documents() -> list[dict]:
    res = client().table("documents").select("*").order("uploaded_at", desc=True).execute()
    return res.data or []


def delete_document(document_id: str) -> None:
    client().table("documents").delete().eq("id", document_id).execute()


def match(query_embedding: list[float], top_k: int) -> list[dict]:
    res = client().rpc("match_chunks", {
        "query_embedding": query_embedding,
        "match_count": top_k,
    }).execute()
    return res.data or []


def get_document(document_id: str) -> dict | None:
    res = client().table("documents").select("*").eq("id", document_id).limit(1).execute()
    return (res.data or [None])[0]
