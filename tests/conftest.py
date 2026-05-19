"""Test fixtures.

The most important piece here is ``FakeClient`` — a stand-in for
``anthropic.Anthropic`` that lets us script model responses. Real
API calls are slow, expensive, and non-deterministic; the fake makes
the agent loop testable end-to-end.

Real-API tests live behind ``@pytest.mark.live`` and are skipped by
default. Run them explicitly with ``pytest -m live``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class FakeTextBlock:
    text: str
    type: str = "text"


@dataclass
class FakeToolUseBlock:
    id: str
    name: str
    input: Dict[str, Any]
    type: str = "tool_use"


@dataclass
class FakeUsage:
    input_tokens: int = 100
    output_tokens: int = 50
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0


@dataclass
class FakeResponse:
    """Mimics ``anthropic.types.Message``."""

    content: List[Any]
    stop_reason: str
    usage: FakeUsage = field(default_factory=FakeUsage)


@dataclass
class FakeMessages:
    """Mimics ``client.messages``."""

    scripted: List[FakeResponse]
    captured_calls: List[Dict[str, Any]] = field(default_factory=list)
    cursor: int = 0

    def create(self, **kwargs: Any) -> FakeResponse:
        """Return the next scripted response, recording the call kwargs.

        We deep-copy ``messages`` because the Agent reuses the same
        list across iterations, mutating it as the loop progresses.
        Without copying, every captured_call would point at the same
        final state. A real network call effectively serializes the
        message list at send time, so deep-copy here matches that
        semantic for tests.
        """
        import copy

        captured = dict(kwargs)
        if "messages" in captured:
            captured["messages"] = copy.deepcopy(captured["messages"])
        self.captured_calls.append(captured)
        if self.cursor >= len(self.scripted):
            raise RuntimeError(
                f"FakeClient ran out of scripted responses "
                f"(call #{self.cursor + 1} requested)"
            )
        response = self.scripted[self.cursor]
        self.cursor += 1
        return response


@dataclass
class FakeClient:
    """A minimal stand-in for ``anthropic.Anthropic``.

    Construct with a list of scripted ``FakeResponse`` objects in the
    order they should be returned.

    Example:
        >>> from tests.conftest import (
        ...     FakeClient, FakeResponse, FakeTextBlock
        ... )
        >>> client = FakeClient.from_responses([
        ...     FakeResponse(
        ...         content=[FakeTextBlock("hello")],
        ...         stop_reason="end_turn",
        ...     ),
        ... ])
    """

    messages: FakeMessages

    @classmethod
    def from_responses(cls, responses: List[FakeResponse]) -> "FakeClient":
        return cls(messages=FakeMessages(scripted=list(responses)))


# ---- helpers for terser test code -------------------------------------

def text_response(text: str) -> FakeResponse:
    return FakeResponse(
        content=[FakeTextBlock(text=text)],
        stop_reason="end_turn",
    )


def tool_call_response(
    tool_name: str,
    tool_input: Optional[Dict[str, Any]] = None,
    tool_id: str = "toolu_001",
    leading_text: Optional[str] = None,
) -> FakeResponse:
    blocks: List[Any] = []
    if leading_text:
        blocks.append(FakeTextBlock(text=leading_text))
    blocks.append(
        FakeToolUseBlock(
            id=tool_id,
            name=tool_name,
            input=tool_input or {},
        )
    )
    return FakeResponse(content=blocks, stop_reason="tool_use")
