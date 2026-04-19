-- Applied via Supabase MCP against project bxpjbilvnzpnxjvlcsup.
-- Checked in for reference / re-apply.

create extension if not exists vector;

create table if not exists documents (
    id            uuid primary key default gen_random_uuid(),
    filename      text not null,
    file_path     text not null,
    file_type     text not null,
    bytes         bigint,
    uploaded_at   timestamptz default now()
);

create table if not exists chunks (
    id            uuid primary key default gen_random_uuid(),
    document_id   uuid references documents(id) on delete cascade,
    modality      text not null,
    chunk_index   int  not null,
    content       text,
    media_ref     text,
    embedding     vector(1536) not null
);

create index if not exists chunks_embedding_hnsw
  on chunks using hnsw (embedding vector_cosine_ops);

create or replace function match_chunks(
    query_embedding vector(1536),
    match_count int default 5
) returns table (
    id uuid, document_id uuid, modality text, content text,
    media_ref text, similarity float
) language sql stable as $$
  select c.id, c.document_id, c.modality, c.content, c.media_ref,
         1 - (c.embedding <=> query_embedding) as similarity
  from chunks c
  order by c.embedding <=> query_embedding
  limit match_count;
$$;

alter table documents enable row level security;
alter table chunks enable row level security;
