# DocAI

AI document-processing service: upload documents, extract structured data, ask questions with citations.

**Status:** Phase 2 (RAG core). PDFs are read, indexed and queried with local Hugging Face models.

## Run

Needs Docker Desktop. The first start downloads several GB (Ollama image and models).

```bash
cp .env.example .env          # skip if you already have .env
docker compose up --build
```

Open http://localhost:8000/docs

## Try it

1. `GET /health` shows `true` for all four services.
2. `POST /documents` with `samples/invoice.pdf`.
3. `GET /documents/{id}` until status is `done`. The first one is slow: models are loading.
4. `POST /ask` with `{"question": "What is the total amount due?", "document_id": "<id>"}`

Watch progress: `docker compose logs -f worker ollama-pull`

Documents uploaded in Phase 1 were not indexed; upload them again.

## Limits

- Text-based PDFs only (no OCR).
- Field extraction reads the first 6000 characters.
- A 1.5B model on CPU is slow and makes mistakes. Check answers against the citations.

## Test without Docker

```bash
pip install -r requirements-dev.txt
pytest
```
