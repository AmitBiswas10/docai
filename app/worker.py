import logging

from celery import Celery

from app import storage
from app.config import settings
from app.db import Document, Extraction, SessionLocal
from app.rag import chunk, embed, extract, fields, store

log = logging.getLogger(__name__)

celery_app = Celery("docai", broker=settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,  # redeliver the job if a worker dies mid-task
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
)


if settings.sqs_queue_url:
    queue = settings.sqs_queue_url.rsplit("/", 1)[-1]
    celery_app.conf.update(
        broker_url="sqs://",  # credentials come from the server's IAM role
        task_default_queue=queue,
        broker_transport_options={
            "region": settings.aws_region,
            "predefined_queues": {queue: {"url": settings.sqs_queue_url}},
            "visibility_timeout": 3600,
            "wait_time_seconds": 20,
        },
        worker_enable_remote_control=False,  # it would need extra queues
    )


def _update(doc_id: str, **values) -> None:
    with SessionLocal.begin() as session:
        doc = session.get(Document, doc_id)
        if doc is None:
            return
        for key, value in values.items():
            setattr(doc, key, value)


def _process(doc_id: str) -> int:
    with SessionLocal() as session:
        filename = session.get(Document, doc_id).filename
    with storage.local_copy(doc_id) as path:
        pages = extract.extract_pages(path)
        size = path.stat().st_size
    chunks = chunk.chunk_pages(pages)
    vectors = embed.embed_texts([c["text"] for c in chunks])
    store.save_chunks(doc_id, filename, chunks, vectors)

    doc_type, values = fields.extract_fields("\n\n".join(pages))
    with SessionLocal.begin() as session:
        session.merge(
            Extraction(document_id=doc_id, page_count=len(pages), doc_type=doc_type, fields=values)
        )
    return size


@celery_app.task(bind=True, max_retries=3, default_retry_delay=20)
def process_document(self, doc_id: str) -> None:
    _update(doc_id, status="processing", error=None)
    try:
        size = _process(doc_id)
    except extract.UnreadableDocument as exc:
        _update(doc_id, status="failed", error=str(exc))
        return
    except Exception as exc:
        log.exception("Processing %s failed", doc_id)
        if self.request.retries >= self.max_retries:
            _update(doc_id, status="failed", error=f"{type(exc).__name__}: {exc}"[:500])
            raise
        raise self.retry(exc=exc)
    _update(doc_id, status="done", size_bytes=size)
