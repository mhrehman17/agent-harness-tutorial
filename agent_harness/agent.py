"""The Agent class — orchestrates the model-tool loop.

This is the core of the harness. Read it top to bottom; it's
intentionally one file so the control flow stays visible.

The loop:

1. Append the user task to the message history.
2. Call the Anthropic API with the history and tool schemas.
3. Inspect the response's ``stop_reason``:
   - ``end_turn``: extract final text, return.
   - ``tool_use``: execute each requested tool, append results, loop.
   - ``max_tokens``: surface as an error.
4. Hard-stop after ``max_iterations`` calls.

Errors during tool execution are converted to ``tool_result`` blocks
with ``is_error=True`` so the model can recover. Errors from the API
itself are retried (rate limits) or surfaced (everything else).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

import anthropic

from agent_harness._tool_core import Tool, ToolRegistry
from agent_harness.config import AgentConfig
from agent_harness.errors import APIError, IterationLimitError
from agent_harness.logging import NullLogger, TrajectoryLogger

# Type alias for the trajectory logger interface. Using Union rather
# than Protocol keeps it lightweight.
LoggerLike = Union[TrajectoryLogger, NullLogger]


@dataclass
class AgentResult:
    """Outcome of an agent run.

    Attributes:
        status: One of ``"completed"``, ``"max_iterations"``,
            ``"max_tokens"``, ``"api_error"``, ``"budget_exceeded"``.
        final_text: The model's final text response if completed.
        iterations: Number of model calls actually made.
        input_tokens: Total input tokens across all calls.
        output_tokens: Total output tokens across all calls.
        cache_creation_tokens: Tokens written to the prompt cache.
        cache_read_tokens: Tokens read from the prompt cache.
        messages: Full message history (useful for debugging).
        error: Error string if ``status`` indicates failure.
    """

    status: str
    final_text: Optional[str] = None
    iterations: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_tokens: int = 0
    cache_read_tokens: int = 0
    messages: List[Dict[str, Any]] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def succeeded(self) -> bool:
        return self.status == "completed"


class Agent:
    """A configured agent.

    Build once, run many times. Each call to ``run()`` is independent
    (its own message history) unless you pass ``messages=`` to continue
    a prior session.

    Args:
        config: Behavioral configuration.
        tools: Either a list of ``Tool`` instances or a ``ToolRegistry``.
        client: Optional pre-built Anthropic client. Useful for tests
            with a mock client. Defaults to ``anthropic.Anthropic()``.
        logger: Optional trajectory logger. Defaults to no-op.
        on_tool_call: Optional callback ``(tool_name, tool_input,
            content, is_error) -> None`` invoked after every tool
            call. Useful for live UIs.

    Example:
        >>> from pathlib import Path
        >>> from agent_harness import Agent, AgentConfig
        >>> from agent_harness.tools import filesystem_tools, bash_tool
        >>> sandbox = Path("./sandbox")
        >>> agent = Agent(
        ...     config=AgentConfig(system_prompt="You are a coding agent."),
        ...     tools=filesystem_tools(sandbox) + [bash_tool(sandbox)],
        ... )
        >>> # result = agent.run("List the files and report what you see.")
    """

    def __init__(
        self,
        config: AgentConfig,
        tools: Union[Sequence[Tool], ToolRegistry],
        client: Optional[anthropic.Anthropic] = None,
        logger: Optional[LoggerLike] = None,
        on_tool_call: Optional[
            Callable[[str, Dict[str, Any], str, bool], None]
        ] = None,
    ) -> None:
        self.config = config
        if isinstance(tools, ToolRegistry):
            self.registry = tools
        else:
            self.registry = ToolRegistry(list(tools))
        self.client = client or anthropic.Anthropic()
        self.logger: LoggerLike = logger or NullLogger()
        self.on_tool_call = on_tool_call

    # ---- public API --------------------------------------------------

    def run(
        self,
        task: str,
        messages: Optional[List[Dict[str, Any]]] = None,
    ) -> AgentResult:
        """Execute the agent loop until completion or a hard stop.

        Args:
            task: The user's request.
            messages: Optional prior message history to continue. The
                ``task`` is appended as a new user message.

        Returns:
            An ``AgentResult`` summarizing the outcome.
        """
        history: List[Dict[str, Any]] = list(messages or [])
        history.append({"role": "user", "content": task})

        result = AgentResult(status="unknown", messages=history)
        self.logger.log("session_start", task=task[:500])

        for iteration in range(self.config.max_iterations):
            result.iterations = iteration + 1
            self.logger.log("iter_start", iteration=iteration)

            # Token budget check
            total_used = result.input_tokens + result.output_tokens
            if (
                self.config.token_budget is not None
                and total_used >= self.config.token_budget
            ):
                result.status = "budget_exceeded"
                result.error = (
                    f"Token budget exceeded: {total_used} used, "
                    f"{self.config.token_budget} allowed"
                )
                self.logger.log("budget_exceeded", used=total_used)
                return result

            # ---- model call (with retry on rate limit) ----
            try:
                response = self._call_model(history)
            except APIError as e:
                result.status = "api_error"
                result.error = str(e)
                self.logger.log("api_error", error=str(e))
                return result

            self._update_token_counts(result, response)

            # Append the assistant's full content to history. The full
            # response.content list (text + tool_use blocks) is what
            # the API needs to match against tool_result blocks next.
            history.append({"role": "assistant", "content": response.content})

            # ---- dispatch based on stop_reason ----
            if response.stop_reason == "end_turn":
                result.status = "completed"
                result.final_text = self._extract_text(response.content)
                self.logger.log("completed", iterations=result.iterations)
                return result

            if response.stop_reason == "max_tokens":
                result.status = "max_tokens"
                result.error = "Model hit max_tokens limit before finishing."
                self.logger.log("max_tokens")
                return result

            if response.stop_reason == "tool_use":
                tool_results = self._execute_tools(response.content)
                history.append({"role": "user", "content": tool_results})
                continue

            # Unexpected stop reason — surface it rather than guessing.
            result.status = "unexpected_stop"
            result.error = f"Unexpected stop_reason: {response.stop_reason}"
            self.logger.log("unexpected_stop", stop_reason=response.stop_reason)
            return result

        # Loop exited without returning — hit iteration limit.
        result.status = "max_iterations"
        result.error = (
            f"Reached iteration limit of {self.config.max_iterations} "
            f"without completing."
        )
        self.logger.log("max_iterations", limit=self.config.max_iterations)
        return result

    # ---- internals ---------------------------------------------------

    def _call_model(self, messages: List[Dict[str, Any]]) -> Any:
        """Call the API with rate-limit retry. Raises APIError on failure."""
        kwargs: Dict[str, Any] = {
            "model": self.config.model,
            "max_tokens": self.config.max_tokens,
            "messages": messages,
            "tools": self.registry.api_schemas(),
        }
        if self.config.system_prompt:
            if self.config.cache_system_prompt:
                kwargs["system"] = [
                    {
                        "type": "text",
                        "text": self.config.system_prompt,
                        "cache_control": {"type": "ephemeral"},
                    }
                ]
            else:
                kwargs["system"] = self.config.system_prompt
        if self.config.thinking_budget_tokens:
            kwargs["thinking"] = {
                "type": "enabled",
                "budget_tokens": self.config.thinking_budget_tokens,
            }

        # Retry rate-limit errors with a fixed sleep. Everything else
        # is raised immediately — the agent loop can't usefully recover.
        attempts = 0
        while True:
            attempts += 1
            try:
                response = self.client.messages.create(**kwargs)
                self.logger.log(
                    "model_response",
                    stop_reason=response.stop_reason,
                    input_tokens=getattr(response.usage, "input_tokens", 0),
                    output_tokens=getattr(response.usage, "output_tokens", 0),
                )
                return response
            except anthropic.RateLimitError as e:
                if attempts >= 3:
                    raise APIError(f"Rate-limited after 3 attempts: {e}") from e
                self.logger.log("rate_limit", attempt=attempts)
                time.sleep(self.config.rate_limit_sleep_seconds)
            except anthropic.APIError as e:
                raise APIError(f"API error: {e}") from e

    def _execute_tools(self, content: List[Any]) -> List[Dict[str, Any]]:
        """Run every tool_use block in ``content``, returning tool_result list."""
        results: List[Dict[str, Any]] = []
        for block in content:
            if getattr(block, "type", None) != "tool_use":
                continue
            name = block.name
            tool_input = block.input
            try:
                tool_content, is_error = self.registry.execute(name, tool_input)
            except KeyError:
                tool_content = f"Error: unknown tool '{name}'"
                is_error = True
            except Exception as e:  # noqa: BLE001
                # Programmer error in a tool — surface it but keep going.
                tool_content = (
                    f"Error: tool '{name}' raised {type(e).__name__}: {e}"
                )
                is_error = True

            self.logger.log(
                "tool_call",
                tool=name,
                input=tool_input,
                is_error=is_error,
                preview=str(tool_content)[:200],
            )
            if self.on_tool_call:
                try:
                    self.on_tool_call(name, tool_input, tool_content, is_error)
                except Exception:  # noqa: BLE001
                    # Callback failures must not break the loop.
                    pass

            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": tool_content,
                    "is_error": is_error,
                }
            )
        return results

    def _update_token_counts(self, result: AgentResult, response: Any) -> None:
        usage = response.usage
        result.input_tokens += getattr(usage, "input_tokens", 0) or 0
        result.output_tokens += getattr(usage, "output_tokens", 0) or 0
        result.cache_creation_tokens += (
            getattr(usage, "cache_creation_input_tokens", 0) or 0
        )
        result.cache_read_tokens += (
            getattr(usage, "cache_read_input_tokens", 0) or 0
        )

    @staticmethod
    def _extract_text(content: List[Any]) -> str:
        for block in content:
            if getattr(block, "type", None) == "text":
                return block.text
        return ""
