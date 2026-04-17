import pytest
from src.chunker import chunk_text

def dummy_estimator(text: str) -> int:
    return len(text)

def test_chunker_basic():
    # Basic paragraph splitting
    text = "Paragraph 1.\n\nParagraph 2.\n\nParagraph 3."
    chunks = chunk_text(text, max_tokens=15, token_func=dummy_estimator)

    # 15 chars fits "Paragraph 1.\n\n" (14 chars)
    # The newlines are preserved in the chunks.
    # Total length: len("Paragraph 1.\n\n") = 14
    assert len(chunks) == 3
    assert chunks[0] == "Paragraph 1.\n\n"
    assert chunks[1] == "Paragraph 2.\n\n"
    assert chunks[2] == "Paragraph 3."
    assert "".join(chunks) == text

def test_chunker_recombination():
    # If chunks are small enough, they should be combined
    text = "P1.\n\nP2.\n\nP3."
    # len("P1.\n\n") = 5. Total = 13
    chunks = chunk_text(text, max_tokens=12, token_func=dummy_estimator)

    assert len(chunks) == 2
    assert chunks[0] == "P1.\n\nP2.\n\n"  # Length 10
    assert chunks[1] == "P3."
    assert "".join(chunks) == text

def test_chunker_fallback_single_newline():
    # A single paragraph that is too long, but contains single newlines
    text = "Long paragraph line 1.\nLong paragraph line 2."
    chunks = chunk_text(text, max_tokens=25, token_func=dummy_estimator)

    # "Long paragraph line 1.\n" is 23 chars
    # "Long paragraph line 2." is 22 chars
    assert len(chunks) == 2
    assert chunks[0] == "Long paragraph line 1.\n"
    assert chunks[1] == "Long paragraph line 2."
    assert "".join(chunks) == text

def test_chunker_fallback_space():
    # A single paragraph that is too long, and contains no newlines
    text = "This is a very long sentence with no newlines."
    chunks = chunk_text(text, max_tokens=15, token_func=dummy_estimator)

    assert len(chunks) > 1
    assert "".join(chunks) == text

def test_chunker_large_text_no_split_needed():
    text = "Short text."
    chunks = chunk_text(text, max_tokens=100, token_func=dummy_estimator)

    assert len(chunks) == 1
    assert chunks[0] == "Short text."

def test_chunker_empty_string():
    text = ""
    chunks = chunk_text(text, max_tokens=100)
    # the function logic: if token_func(text) <= max_tokens: return [text]
    assert chunks == [""]
