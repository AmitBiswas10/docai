from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="queued")
    size_bytes: Mapped[int | None] = mapped_column(default=None)
    error: Mapped[str | None] = mapped_column(String(500), default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class Extraction(Base):
    """A separate table, so a Phase 1 database needs no migration."""

    __tablename__ = "extractions"

    document_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    page_count: Mapped[int]
    doc_type: Mapped[str | None] = mapped_column(String(20), default=None)
    fields: Mapped[dict | None] = mapped_column(JSON, default=None)


def init_db() -> None:
    Base.metadata.create_all(engine)
