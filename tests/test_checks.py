from app.rag.answer import NOT_FOUND
from evals.checks import answer_ok, citation_ok, contains


def test_numbers_match_whole_words_only():
    assert contains("The total is Rs. 21,240.", "21240")
    assert not contains("Payment is due in 150 days", "15")


def test_not_found_questions():
    result = {"answer": NOT_FOUND, "citations": []}
    assert answer_ok(result, None)
    assert citation_ok(result, None, "a.pdf")
    assert not answer_ok({"answer": "Rs. 500", "citations": []}, None)
