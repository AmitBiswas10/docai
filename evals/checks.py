import re

from app.rag.answer import NOT_FOUND


def normalize(value) -> str:
    if isinstance(value, list):
        value = " ".join(map(str, value))
    return " ".join(str(value or "").lower().replace(",", "").split())


def contains(actual, expected: str) -> bool:
    # Whole-word match, so an expected "15" is not satisfied by "150".
    pattern = rf"(?<!\w){re.escape(normalize(expected))}(?!\w)"
    return re.search(pattern, normalize(actual)) is not None


def answer_ok(result: dict, expected: str | None) -> bool:
    if expected is None:
        return NOT_FOUND.lower().rstrip(".") in result["answer"].lower()
    return contains(result["answer"], expected)


def citation_ok(result: dict, expected: str | None, filename: str) -> bool:
    if expected is None:
        return not result["citations"]
    return any(c["filename"] == filename for c in result["citations"])
