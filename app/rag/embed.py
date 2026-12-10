from functools import lru_cache

from app.config import settings


@lru_cache
def _model():
    from fastembed import TextEmbedding  # slow import, only when needed

    return TextEmbedding(settings.embedding_model, threads=2)


def embed_texts(texts: list[str]) -> list[list[float]]:
    return [v.tolist() for v in _model().embed(texts, batch_size=16)]


def embed_query(text: str) -> list[float]:
    return next(iter(_model().query_embed(text))).tolist()
