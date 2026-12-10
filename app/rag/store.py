import uuid
from functools import lru_cache

from qdrant_client import QdrantClient, models

from app.config import settings


@lru_cache
def client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url)


def _only(doc_id: str) -> models.Filter:
    return models.Filter(
        must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=doc_id))]
    )


def save_chunks(doc_id: str, filename: str, chunks: list[dict], vectors: list[list[float]]) -> None:
    db = client()
    if not db.collection_exists(settings.collection):
        db.create_collection(
            settings.collection,
            vectors_config=models.VectorParams(
                size=len(vectors[0]), distance=models.Distance.COSINE
            ),
        )
    # Delete first, so a retried job does not leave duplicates.
    db.delete(settings.collection, points_selector=_only(doc_id))
    db.upsert(
        settings.collection,
        points=[
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc_id}:{i}")),
                vector=vector,
                payload={"document_id": doc_id, "filename": filename, **chunk},
            )
            for i, (chunk, vector) in enumerate(zip(chunks, vectors))
        ],
    )


def search(vector: list[float], doc_id: str | None = None) -> list[dict]:
    db = client()
    if not db.collection_exists(settings.collection):
        return []
    result = db.query_points(
        settings.collection,
        query=vector,
        query_filter=_only(doc_id) if doc_id else None,
        limit=settings.top_k,
        with_payload=True,
    )
    return [{**point.payload, "score": round(point.score, 3)} for point in result.points]
