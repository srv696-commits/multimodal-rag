from functools import lru_cache
from google import genai
from google.genai import types
from . import config


@lru_cache(maxsize=1)
def _client() -> genai.Client:
    return genai.Client(api_key=config.require("GEMINI_API_KEY", config.GEMINI_API_KEY))


def _embed_config() -> types.EmbedContentConfig:
    return types.EmbedContentConfig(output_dimensionality=config.EMBEDDING_DIM)


def embed_text(text: str) -> list[float]:
    res = _client().models.embed_content(
        model=config.GEMINI_EMBEDDING_MODEL,
        contents=text,
        config=_embed_config(),
    )
    return list(res.embeddings[0].values)


def embed_bytes(data: bytes, mime_type: str) -> list[float]:
    """Embed a single multimodal payload (image/video/audio/pdf) by MIME type."""
    part = types.Part.from_bytes(data=data, mime_type=mime_type)
    res = _client().models.embed_content(
        model=config.GEMINI_EMBEDDING_MODEL,
        contents=part,
        config=_embed_config(),
    )
    return list(res.embeddings[0].values)
