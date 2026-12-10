"""Run the real pipeline on the sample documents and fail if quality is too low.

    python -m evals.run_eval                  # exact checks (gate the build)
    python -m evals.run_eval --faithfulness   # also ask DeepEval's judge (report only)
"""

import argparse
import os
import sys
import tempfile
from pathlib import Path

from qdrant_client import QdrantClient

from app.config import settings
from app.rag import answer, chunk, embed, extract, fields, store
from evals.checks import answer_ok, citation_ok, contains
from evals.dataset import DOCUMENTS
from samples.make_samples import make_pdf

# Starting values. Raise them once you know your model's real scores.
THRESHOLDS = {"document type": 0.75, "fields": 0.70, "answers": 0.70, "citations": 0.70}


def index(document: dict, folder: Path) -> str:
    path = folder / document["name"]
    path.write_bytes(make_pdf(document["lines"]))
    pages = extract.extract_pages(path)
    chunks = chunk.chunk_pages(pages)
    vectors = embed.embed_texts([c["text"] for c in chunks])
    store.save_chunks(document["name"], document["name"], chunks, vectors)
    return "\n\n".join(pages)


def faithfulness_metric():
    from deepeval.metrics import FaithfulnessMetric
    from deepeval.models import OllamaModel

    judge = OllamaModel(
        model=os.getenv("JUDGE_MODEL", "qwen2.5:3b"),
        base_url=settings.ollama_url,
        temperature=0,
    )
    return FaithfulnessMetric(model=judge, threshold=0.7, async_mode=False, include_reason=False)


def judge_score(metric, question: str, result: dict, doc_id: str) -> float | None:
    from deepeval.test_case import LLMTestCase

    context = [hit["text"] for hit in store.search(embed.embed_query(question), doc_id)]
    case = LLMTestCase(input=question, actual_output=result["answer"], retrieval_context=context)
    try:
        metric.measure(case, _show_indicator=False)
        return metric.score
    except Exception as exc:  # a small judge sometimes returns unreadable output
        print(f"  judge skipped: {type(exc).__name__}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--faithfulness", action="store_true")
    args = parser.parse_args()

    memory = QdrantClient(":memory:")
    store.client = lambda: memory  # no Qdrant server needed

    results = {name: [] for name in THRESHOLDS}
    failures, judged = [], []
    metric = faithfulness_metric() if args.faithfulness else None

    def record(name: str, ok: bool, detail: str) -> None:
        results[name].append(ok)
        if not ok:
            failures.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as tmp:
        for document in DOCUMENTS:
            name = document["name"]
            print(f"== {name}")
            text = index(document, Path(tmp))

            try:
                doc_type, values = fields.extract_fields(text)
            except ValueError:
                doc_type, values = None, {}
            record("document type", doc_type == document["doc_type"], f"{name} -> {doc_type}")
            for key, expected in document["fields"].items():
                record("fields", contains(values.get(key), expected), f"{name} {key}={values.get(key)!r}")

            for question, expected in document["questions"]:
                try:
                    result = answer.ask(question, name)
                except ValueError:
                    result = {"answer": "(unreadable reply)", "citations": []}
                ok = answer_ok(result, expected)
                record("answers", ok, f"{name} '{question}' -> {result['answer']!r}")
                record("citations", citation_ok(result, expected, name), f"{name} '{question}'")
                if metric and expected is not None:
                    score = judge_score(metric, question, result, name)
                    if score is not None:
                        judged.append(score)

    lines = [f"## Evaluation: {settings.llm_model}", "", "| Check | Score | Minimum |", "|---|---|---|"]
    passed = True
    for name, values in results.items():
        score = sum(values) / len(values)
        passed &= score >= THRESHOLDS[name]
        lines.append(f"| {name} | {score:.0%} ({sum(values)}/{len(values)}) | {THRESHOLDS[name]:.0%} |")
    if judged:
        lines.append(f"| faithfulness (DeepEval, {len(judged)} judged) | {sum(judged) / len(judged):.0%} | report only |")
    lines += ["", f"**{'PASSED' if passed else 'FAILED'}**"]
    if failures:
        lines += ["", "### Misses", *[f"- {f}" for f in failures]]
    report = "\n".join(lines) + "\n"

    print("\n" + report)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(report)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
