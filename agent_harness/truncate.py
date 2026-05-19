"""Text truncation utilities.

Used to bound tool outputs before they enter the conversation history.
A 50KB log dump teaches the model to ignore long outputs; better to
preserve the head and tail and note the gap.
"""

from __future__ import annotations


def truncate(
    text: str,
    max_chars: int = 8000,
    head_ratio: float = 0.35,
) -> str:
    """Head-and-tail truncate ``text`` to roughly ``max_chars``.

    For tool outputs, both ends usually matter: the top provides
    context, the bottom usually contains errors and final status.

    Args:
        text: Input string.
        max_chars: Approximate character limit. The output may be
            slightly longer due to the truncation marker.
        head_ratio: Fraction of ``max_chars`` to allocate to the head.
            Default 0.35 (35% head, 65% tail) since errors tend to
            appear near the end.

    Returns:
        Either the original string (if under the limit) or a
        head + marker + tail composition.

    Example:
        >>> truncate("a" * 100, max_chars=20)
        'aaaaaaa\\n\\n... [60 characters omitted] ...\\n\\naaaaaaaaaa'
    """
    if len(text) <= max_chars:
        return text

    head_chars = max(1, int(max_chars * head_ratio))
    tail_chars = max(1, max_chars - head_chars)
    omitted = len(text) - head_chars - tail_chars

    return (
        f"{text[:head_chars]}"
        f"\n\n... [{omitted} characters omitted] ...\n\n"
        f"{text[-tail_chars:]}"
    )
