"""Uploaded files: S3 when S3_BUCKET is set, otherwise local disk."""

import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from app.config import settings


@lru_cache
def _s3():
    import boto3

    return boto3.client("s3", region_name=settings.aws_region)


def path_for(doc_id: str) -> Path:
    return Path(settings.upload_dir) / f"{doc_id}.pdf"


def save(doc_id: str, data: bytes) -> None:
    if settings.s3_bucket:
        _s3().put_object(Bucket=settings.s3_bucket, Key=f"{doc_id}.pdf", Body=data)
        return
    path = path_for(doc_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


@contextmanager
def local_copy(doc_id: str) -> Iterator[Path]:
    """A file on disk to read from. S3 objects are downloaded to a temporary folder."""
    if not settings.s3_bucket:
        yield path_for(doc_id)
        return
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"{doc_id}.pdf"
        _s3().download_file(settings.s3_bucket, path.name, str(path))
        yield path
