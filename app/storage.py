"""Local disk storage. Phase 4 replaces these two functions with S3."""

from pathlib import Path

from app.config import settings


def path_for(doc_id: str) -> Path:
    return Path(settings.upload_dir) / f"{doc_id}.pdf"


def save(doc_id: str, data: bytes) -> None:
    path = path_for(doc_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
