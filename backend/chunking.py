
import re


def _find_chunk_end(text: str, start: int, chunk_size: int) -> int:
    """Find a natural text boundary near the chunk limit."""

    max_end = min(start + chunk_size, len(text))

    if max_end == len(text):
        return max_end

    section = text[start:max_end]
    minimum_length = int(chunk_size * 0.6)

    # Prefer paragraph boundaries.
    paragraph_breaks = list(re.finditer(r"\n\s*\n", section))

    for match in reversed(paragraph_breaks):
        if match.end() >= minimum_length:
            return start + match.end()

    # Otherwise prefer sentence endings.
    sentence_breaks = list(re.finditer(r"[.!?](?:\s|$)", section))

    for match in reversed(sentence_breaks):
        if match.end() >= minimum_length:
            return start + match.end()

    # Finally, break at whitespace.
    whitespace_breaks = list(re.finditer(r"\s+", section))

    for match in reversed(whitespace_breaks):
        if match.end() >= minimum_length:
            return start + match.end()

    return max_end


def chunk_pages(
    pages: list[dict],
    chunk_size: int = 800,
    overlap: int = 150,
) -> list[dict]:
    """Split PDF pages into overlapping chunks with natural boundaries."""

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks = []

    for page in pages:
        text = page["text"]
        page_number = page["page"]
        start = 0

        while start < len(text):
            end = _find_chunk_end(text, start, chunk_size)

            content = text[start:end].strip()

            if content:
                chunks.append({
                    "chunk_id": len(chunks) + 1,
                    "page": page_number,
                    "text": content,
                    "start_char": start,
                    "end_char": end,
                })

            if end == len(text):
                break

            # Keep overlap but try not to restart inside a word.
            next_start = max(start + 1, end - overlap)

            if next_start > 0 and next_start < len(text):
                if (
                    not text[next_start - 1].isspace()
                    and not text[next_start].isspace()
                ):
                    match = re.search(r"\s+", text[next_start:end])

                    if match:
                        next_start += match.end()

            start = next_start

    return chunks
