from app.utils.text import answer_from_context, chunk_text, normalize_whitespace, rank_chunks, summarize_text, tokenize


def test_normalize_and_tokenize() -> None:
    assert normalize_whitespace("Hello\n\n   world") == "Hello world"
    assert tokenize("Gemini API v1") == {"gemini", "api", "v1"}


def test_chunk_and_summary() -> None:
    text = "First sentence. Second sentence! Third sentence? Fourth sentence."
    chunks = chunk_text(text, max_chars=40)
    assert len(chunks) >= 2
    assert summarize_text(text, max_sentences=2) == "First sentence. Second sentence!"


def test_rank_and_answer() -> None:
    ranked = rank_chunks(
        "What is the release date?",
        [(0, "The release date is Friday.", None, None), (1, "Nothing here.", None, None)],
    )
    assert ranked[0].chunk_index == 0
    assert answer_from_context("What is the release date?", ["The release date is Friday."])
