from pathlib import Path

from pypdf import PdfReader


class UnreadableDocument(ValueError):
    """The file itself is the problem, so retrying will not help."""


def extract_pages(path: Path) -> list[str]:
    try:
        pages = [(page.extract_text() or "").strip() for page in PdfReader(path).pages]
    except OSError:
        raise
    except Exception as exc:
        raise UnreadableDocument("Could not read this PDF (damaged or password-protected)") from exc
    if not any(pages):
        raise UnreadableDocument("No text found. Scanned PDFs are not supported yet")
    return pages
