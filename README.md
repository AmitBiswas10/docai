# DocAI

An AI document-processing service. Upload a PDF, and it extracts structured fields and answers
questions about it in plain language, **with citations to the page** the answer came from.

It runs on open models from Hugging Face on your own hardware (no paid model API), and it is built
the way a production service is: automated quality checks on every pull request, infrastructure as
code, a job queue, and logs you can read.

> Demo video: **TODO: paste link**

## Architecture

```mermaid
flowchart LR
    U[User] -->|upload PDF| API[FastAPI]
    API -->|save file| S3[(S3 / local disk)]
    API -->|enqueue job| Q[[SQS / Redis]]
    Q --> W[Celery worker]
    W -->|read file| S3
    W -->|text, chunks, embeddings| QD[(Qdrant)]
    W -->|structured fields| PG[(Postgres)]
    W -.->|field extraction| LLM[Ollama: Qwen 2.5 1.5B]
    U -->|question| API
    API --> AG{LangGraph agent}
    AG -->|search| QD
    AG -->|fields| PG
    AG -->|clarify| U
    QD -->|relevant chunks| LLM
    LLM -->|answer from those chunks only| API
```

**Upload (asynchronous):** the API answers straight away and a worker does the slow work, so a large
file never blocks anyone. A failed job is retried; after repeated failures it goes to a dead-letter queue.

**Question (fast):** the question is embedded, Qdrant returns the closest chunks, and the model answers
from those chunks only. Source numbers the model invents are discarded.

**Agent:** `POST /agent` first decides whether to *search* the text, *return the extracted fields*, or
*ask a clarifying question*. See `app/agent.py`.

| Part | Choice |
|---|---|
| API | FastAPI, API-key header on every data endpoint |
| Queue | Celery on Redis locally, SQS on AWS |
| Storage | Local disk locally, S3 on AWS |
| Search | Qdrant, embeddings `BAAI/bge-small-en-v1.5` |
| Model | Qwen 2.5 1.5B Instruct (Hugging Face GGUF) served by Ollama, CPU only |
| Agent | LangGraph, optional LangSmith traces |
| Tests | pytest, DeepEval, GitHub Actions |
| Infrastructure | Terraform: EC2, S3, SQS, IAM, CloudWatch Logs |

## Evaluation

On every pull request GitHub Actions runs the unit tests, then runs the real pipeline (real model,
real embeddings) on made-up invoices and resumes in `evals/dataset.py`. **The build fails if any score
drops below its minimum.**

| Check | Score | Minimum |
|---|---|---|
| Document type | 100% (4/4) | 75% |
| Extracted fields | 100% (12/12) | 70% |
| Answers | 100% (15/15) | 70% |
| Citations | 100% (15/15) | 70% |
| Faithfulness (DeepEval) | 37% | report only |

Read these numbers carefully:

- The set is small and easy (four one-page documents with clear labels). Treat it as a **regression
  check**, not as proof of accuracy.
- The faithfulness score comes from a small local judge model. It disagrees with the exact checks
  (15 of 15 answers correct), so it is reported but does not decide pass or fail.
- A deliberately bad prompt fails the build: **TODO: add screenshot `docs/img/failed-build.png`**

## What it looks like

| | |
|---|---|
| Cited answer | TODO `docs/img/answer.png` |
| Health check on AWS | TODO `docs/img/health.png` |
| CloudWatch logs | TODO `docs/img/cloudwatch.png` |
| S3 and SQS | TODO `docs/img/s3.png`, `docs/img/sqs.png` |

## Run it locally

Needs Docker Desktop and about 10 GB of free disk. The first start downloads the models.

```bash
cp .env.example .env
docker compose up --build
```

Open http://localhost:8000/docs, upload `samples/invoice.pdf`, wait for status `done`, then call
`/ask` or `/agent`. Run the tests with `pip install -r requirements-dev.txt && pytest`.

Optional agent traces: put `LANGSMITH_TRACING=true` and a `LANGSMITH_API_KEY` in `.env`.

## Deploy to AWS

```bash
cd infra
terraform init
terraform apply -var "my_ip=<your public IPv4>"
terraform destroy -var "my_ip=<your public IPv4>"   # remove everything
```

Details are in [`infra/README.md`](infra/README.md). The server is reachable only from your IP.
If that is not possible on your network, use a Session Manager tunnel to port 8000 instead.

## Cost

**TODO: fill in your own numbers.** Running on a `m7i-flex.large` in Mumbai while testing used about
**TODO** of the AWS credits (balance before: **TODO**, after: **TODO**). The stack is destroyed when
not in use. The models run on CPU, so there is no per-request model cost.

## Known limitations

- **Small model, real mistakes.** On a real, messy GST invoice, asked for a *bank account number*
  that was not in the document, the model returned the GSTIN instead of saying it was not found.
  That case is now a test, and the prompt tells the model to check labels. A larger model would help.
- Text-based PDFs only (no OCR for scans).
- Field extraction reads only the first 6000 characters of a document.
- Plain HTTP on AWS: use made-up documents only.
- On CPU, answers take seconds to a minute.

## Project layout

```
app/        API, worker, agent, RAG steps (extract, chunk, embed, store, answer)
evals/      evaluation dataset, checks, runner
infra/      Terraform for AWS
tests/      unit tests
samples/    made-up PDFs
```
