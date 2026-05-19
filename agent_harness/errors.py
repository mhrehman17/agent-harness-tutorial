"""Exception types used across the agent harness.

Keeping these in one place makes the package's failure modes explicit
and lets callers catch specific categories without depending on
implementation details.
"""

from __future__ import annotations


class AgentError(Exception):
    """Base class for all agent harness errors."""


class APIError(AgentError):
    """The Anthropic API returned an error we couldn't recover from.

    Transient errors (rate limits, 5xx) are retried internally; this
    is raised only when retries are exhausted or the error is not
    retryable.
    """


class IterationLimitError(AgentError):
    """The agent hit its iteration cap without completing the task."""


class ToolExecutionError(AgentError):
    """A tool's executor raised an unhandled exception.

    Normal tool failures should be reported via the (content, is_error)
    return value, not by raising. This exception covers programmer
    errors in tool implementations.
    """


class SandboxEscapeError(AgentError):
    """A path resolved outside the sandbox boundary."""
