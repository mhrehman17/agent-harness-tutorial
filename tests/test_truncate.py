"""Tests for the truncate helper."""

from __future__ import annotations

from agent_harness.truncate import truncate


def test_truncate_passthrough() -> None:
    """Short text is returned unchanged."""
    assert truncate("hello", max_chars=100) == "hello"


def test_truncate_long_text() -> None:
    text = "a" * 500 + "b" * 500
    result = truncate(text, max_chars=200)
    assert len(result) < len(text)
    assert "[800 characters omitted]" in result


def test_truncate_preserves_head_and_tail() -> None:
    """Both ends of the original should survive."""
    text = "START" + "x" * 1000 + "END"
    result = truncate(text, max_chars=50)
    assert result.startswith("START")
    assert result.endswith("END")
    assert "omitted" in result


def test_truncate_at_exact_limit() -> None:
    """Boundary case: text exactly at max_chars stays whole."""
    text = "a" * 100
    assert truncate(text, max_chars=100) == text
