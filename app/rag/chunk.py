from app.config import settings


def chunk_pages(pages: list[str]) -> list[dict]:
    """Split each page into overlapping pieces, remembering the page number."""
    size, overlap = settings.chunk_size, settings.chunk_overlap
    chunks = []
    for number, page in enumerate(pages, start=1):
        start = 0
        while start < len(page):
            end = min(start + size, len(page))
            if end < len(page):
                # Prefer to cut at a line break or space.
                cut = max(page.rfind("\n", start, end), page.rfind(" ", start, end))
                if cut > start + size // 2:
                    end = cut
            piece = page[start:end].strip()
            if piece:
                chunks.append({"page": number, "text": piece})
            if end == len(page):
                break
            start = end - overlap
    return chunks
