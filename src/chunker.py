import re
import math
from typing import List, Callable, Optional


def default_token_estimator(text: str) -> int:
    """
    Rough estimation: 1 token ≈ 4 chars.
    Returns at least 1 token if text is not empty.
    """
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4.0))


def chunk_text(
    text: str,
    max_tokens: int = 2000,
    token_func: Optional[Callable[[str], int]] = None
) -> List[str]:
    """
    Splits masked text into chunks based on double newlines (\\n\\n)
    while keeping the chunks below the max_tokens limit.
    """
    token_func = token_func or default_token_estimator

    if token_func(text) <= max_tokens:
        return [text]

    # Split keeping the delimiters (\\n\\n or more)
    # This results in: [text, delimiter, text, delimiter, ...]
    parts = re.split(r'(\n{2,})', text)

    chunks = []
    current_chunk = ""
    current_tokens = 0

    for i in range(0, len(parts), 2):
        paragraph = parts[i]
        delimiter = parts[i + 1] if i + 1 < len(parts) else ""

        segment = paragraph + delimiter
        segment_tokens = token_func(segment)

        if segment_tokens > max_tokens:
            # If a single paragraph is too large, fallback to single newline splitting
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""
                current_tokens = 0

            sub_chunks = _split_by_single_newline(segment, max_tokens, token_func)

            if sub_chunks:
                # Keep the last sub_chunk to combine with future paragraphs
                if len(sub_chunks) > 1:
                    chunks.extend(sub_chunks[:-1])
                current_chunk = sub_chunks[-1]
                current_tokens = token_func(current_chunk)
        else:
            if current_tokens + segment_tokens > max_tokens and current_chunk:
                chunks.append(current_chunk)
                current_chunk = segment
                current_tokens = segment_tokens
            else:
                current_chunk += segment
                current_tokens += segment_tokens

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def _split_by_single_newline(text: str, max_tokens: int, token_func: Callable[[str], int]) -> List[str]:
    """Fallback splitting by single newline."""
    parts = re.split(r'(\n)', text)

    chunks = []
    current_chunk = ""
    current_tokens = 0

    for i in range(0, len(parts), 2):
        line = parts[i]
        delimiter = parts[i + 1] if i + 1 < len(parts) else ""

        segment = line + delimiter
        segment_tokens = token_func(segment)

        if segment_tokens > max_tokens:
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""
                current_tokens = 0

            # Fallback to word split
            sub_chunks = _split_by_space(segment, max_tokens, token_func)
            if sub_chunks:
                if len(sub_chunks) > 1:
                    chunks.extend(sub_chunks[:-1])
                current_chunk = sub_chunks[-1]
                current_tokens = token_func(current_chunk)
        else:
            if current_tokens + segment_tokens > max_tokens and current_chunk:
                chunks.append(current_chunk)
                current_chunk = segment
                current_tokens = segment_tokens
            else:
                current_chunk += segment
                current_tokens += segment_tokens

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def _split_by_space(text: str, max_tokens: int, token_func: Callable[[str], int]) -> List[str]:
    """Fallback splitting by spaces for extremely long lines without newlines."""
    parts = re.split(r'( +)', text)

    chunks = []
    current_chunk = ""
    current_tokens = 0

    for i in range(0, len(parts), 2):
        word = parts[i]
        delimiter = parts[i + 1] if i + 1 < len(parts) else ""

        segment = word + delimiter
        segment_tokens = token_func(segment)

        if segment_tokens > max_tokens:
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""
                current_tokens = 0

            # Absolute worst case, just yield it to avoid infinite loops
            chunks.append(segment)
        else:
            if current_tokens + segment_tokens > max_tokens and current_chunk:
                chunks.append(current_chunk)
                current_chunk = segment
                current_tokens = segment_tokens
            else:
                current_chunk += segment
                current_tokens += segment_tokens

    if current_chunk:
        chunks.append(current_chunk)

    return chunks
