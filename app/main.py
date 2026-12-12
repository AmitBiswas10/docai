import secrets
import uuid
from contextlib import asynccontextmanager

import httpx
import redis
from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field
from sqlalchemy import text

from app import storage
from app.config import settings
from app.db import Document, Extraction, SessionLocal, engine, init_db
from app import agent as agent_graph
from app.rag import answer
from app.worker import process_document


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="DocAI", lifespan=lifespan)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_key(key: str | None = Depends(api_key_header)) -> None:
    if settings.api_key and not secrets.compare_digest(
        (key or "").encode(), settings.api_key.encode()
    ):
        raise HTTPException(401, "Missing or wrong API key")


protected = [Depends(require_key)]


def _serialize(doc: Document) -> dict:
    return {
        "id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "size_bytes": doc.size_bytes,
        "error": doc.error,
        "created_at": doc.created_at.isoformat(),
    }


@app.get("/health")
def health() -> dict:
    def check(fn) -> bool:
        try:
            fn()
            return True
        except Exception:
            return False

    def postgres():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

    def redis_ping():
        redis.from_url(settings.redis_url, socket_timeout=2).ping()

    def sqs_ping():
        import boto3

        boto3.client("sqs", region_name=settings.aws_region).get_queue_attributes(
            QueueUrl=settings.sqs_queue_url, AttributeNames=["QueueArn"]
        )

    queue_name, queue_check = (
        ("sqs", sqs_ping) if settings.sqs_queue_url else ("redis", redis_ping)
    )

    return {
        "database": check(postgres),
        queue_name: check(queue_check),
        "qdrant": check(
            lambda: httpx.get(f"{settings.qdrant_url}/healthz", timeout=2).raise_for_status()
        ),
        "ollama": check(
            lambda: httpx.get(
                f"{settings.ollama_url}/api/version", timeout=2, trust_env=False
            ).raise_for_status()
        ),
    }


@app.post("/documents", status_code=202, dependencies=protected)
def upload(file: UploadFile) -> dict:
    limit = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"File is larger than {settings.max_upload_mb} MB")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(415, "Only PDF files are supported")

    doc = Document(id=uuid.uuid4().hex, filename=(file.filename or "upload.pdf")[:255])
    storage.save(doc.id, data)
    with SessionLocal.begin() as session:
        session.add(doc)

    try:
        process_document.delay(doc.id)
    except Exception as exc:
        with SessionLocal.begin() as session:
            stored = session.get(Document, doc.id)
            stored.status, stored.error = "failed", "Could not queue the job"
        raise HTTPException(503, "Queue is unavailable") from exc

    return _serialize(doc)


@app.get("/documents/{doc_id}", dependencies=protected)
def get_document(doc_id: str) -> dict:
    with SessionLocal() as session:
        doc = session.get(Document, doc_id)
        if doc is None:
            raise HTTPException(404, "Document not found")
        extraction = session.get(Extraction, doc_id)
        return _serialize(doc) | {
            "page_count": extraction.page_count if extraction else None,
            "doc_type": extraction.doc_type if extraction else None,
            "fields": extraction.fields if extraction else None,
        }


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    document_id: str | None = None  # leave out to search every document


@app.post("/ask", dependencies=protected)
def ask(body: Question) -> dict:
    doc_id = body.document_id
    if doc_id in ("", "string"):  # Swagger UI's placeholder value
        doc_id = None
    try:
        return answer.ask(body.question, doc_id)
    except httpx.HTTPError as exc:
        raise HTTPException(503, f"The language model is unavailable: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(502, "The model returned an unreadable reply. Try again") from exc


@app.post("/agent", dependencies=protected)
def ask_agent(body: Question) -> dict:
    """Like /ask, but an agent first decides whether to search, read fields or ask back."""
    doc_id = None if body.document_id in (None, "", "string") else body.document_id
    try:
        return agent_graph.run(body.question, doc_id)
    except httpx.HTTPError as exc:
        raise HTTPException(503, f"The language model is unavailable: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(502, "The model returned an unreadable reply. Try again") from exc
