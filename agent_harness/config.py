"""Configuration for an Agent.

We use a dataclass rather than scattered keyword arguments so that
configurations can be saved, diffed, and reused across runs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class AgentConfig:
    """Runtime configuration for an Agent.

    Attributes:
        model: Anthropic model identifier. Defaults to Opus 4.7.
        max_tokens: Cap on output tokens per turn.
        max_iterations: Hard ceiling on agent loop iterations. Prevents
            runaway sessions. Each iteration is one model call.
        system_prompt: Top-level instructions for the agent. Cached
            via prompt caching when ``cache_system_prompt`` is True.
        cache_system_prompt: If True, mark the system prompt as
            cacheable. Reduces cost on multi-turn runs.
        token_budget: Optional cap on total (input + output) tokens
            across the session. ``None`` means no budget.
        rate_limit_sleep_seconds: How long to sleep when the API
            returns a rate-limit error before retrying.
        max_tool_output_chars: Tool outputs longer than this are
            head-tail truncated before being added to history.
        thinking_budget_tokens: If non-zero, enables extended thinking
            with the given budget. ``0`` disables thinking.

    Example:
        >>> from agent_harness import AgentConfig
        >>> cfg = AgentConfig(
        ...     model="claude-opus-4-7",
        ...     max_iterations=20,
        ...     system_prompt="You are a coding assistant.",
        ... )
    """

    model: str = "claude-opus-4-7"
    max_tokens: int = 4096
    max_iterations: int = 25
    system_prompt: str = ""
    cache_system_prompt: bool = True
    token_budget: Optional[int] = None
    rate_limit_sleep_seconds: int = 30
    max_tool_output_chars: int = 8000
    thinking_budget_tokens: int = 0

    # Reserved for future use. Kept here so tests can pin a deterministic
    # client without subclassing.
    extra: dict = field(default_factory=dict)
