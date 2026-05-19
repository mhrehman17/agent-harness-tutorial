"""End-to-end tests for the Agent loop.

These use ``FakeClient`` (from conftest) to script model responses,
so they're fast, deterministic, and run without an API key.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agent_harness import Agent, AgentConfig, Tool, ToolRegistry
from agent_harness.tools import filesystem_tools

from tests.conftest import (
    FakeClient,
    FakeResponse,
    FakeTextBlock,
    FakeToolUseBlock,
    FakeUsage,
    text_response,
    tool_call_response,
)


# ---- Trivial completion -----------------------------------------------

def test_agent_completes_without_tools() -> None:
    """A response with stop_reason=end_turn ends the loop immediately."""
    client = FakeClient.from_responses([text_response("done")])
    agent = Agent(
        config=AgentConfig(max_iterations=5),
        tools=[],
        client=client,
    )
    result = agent.run("hello")
    assert result.succeeded
    assert result.status == "completed"
    assert result.final_text == "done"
    assert result.iterations == 1


# ---- Tool use round trip ---------------------------------------------

def test_agent_calls_tool_then_completes(tmp_path: Path) -> None:
    """Script: one tool call, then a final text response."""
    (tmp_path / "file.txt").write_text("contents")

    client = FakeClient.from_responses(
        [
            tool_call_response(
                tool_name="read_file",
                tool_input={"path": "file.txt"},
                tool_id="tu_1",
            ),
            text_response("I read the file."),
        ]
    )
    agent = Agent(
        config=AgentConfig(max_iterations=5),
        tools=filesystem_tools(tmp_path),
        client=client,
    )
    result = agent.run("Read file.txt and summarize.")
    assert result.succeeded
    assert result.iterations == 2

    # Verify the harness sent a tool_result back on the second call
    second_call = client.messages.captured_calls[1]
    last_message = second_call["messages"][-1]
    assert last_message["role"] == "user"
    tool_results = last_message["content"]
    assert len(tool_results) == 1
    assert tool_results[0]["type"] == "tool_result"
    assert tool_results[0]["tool_use_id"] == "tu_1"
    assert "contents" in tool_results[0]["content"]
    assert tool_results[0]["is_error"] is False


def test_agent_handles_tool_error_flag(tmp_path: Path) -> None:
    """Tool errors set is_error=True on the result."""
    client = FakeClient.from_responses(
        [
            tool_call_response(
                tool_name="read_file",
                tool_input={"path": "missing.txt"},
                tool_id="tu_1",
            ),
            text_response("File didn't exist; I'll try something else."),
        ]
    )
    agent = Agent(
        config=AgentConfig(max_iterations=5),
        tools=filesystem_tools(tmp_path),
        client=client,
    )
    result = agent.run("Read missing.txt")
    assert result.succeeded

    second_call = client.messages.captured_calls[1]
    tool_results = second_call["messages"][-1]["content"]
    assert tool_results[0]["is_error"] is True


def test_agent_handles_unknown_tool(tmp_path: Path) -> None:
    """If the model calls a tool we don't have, return an error gracefully."""
    client = FakeClient.from_responses(
        [
            tool_call_response(
                tool_name="nonexistent_tool",
                tool_input={},
                tool_id="tu_1",
            ),
            text_response("oops"),
        ]
    )
    agent = Agent(
        config=AgentConfig(max_iterations=5),
        tools=filesystem_tools(tmp_path),
        client=client,
    )
    result = agent.run("do thing")
    assert result.succeeded

    tool_results = client.messages.captured_calls[1]["messages"][-1]["content"]
    assert tool_results[0]["is_error"] is True
    assert "unknown tool" in tool_results[0]["content"].lower()


# ---- Stop conditions --------------------------------------------------

def test_agent_respects_iteration_limit() -> None:
    """A model that never says end_turn should hit the iteration cap."""
    looping_tool_call = tool_call_response(
        tool_name="noop",
        tool_input={},
        tool_id="tu_1",
    )
    # Provide more responses than the iteration cap.
    client = FakeClient.from_responses([looping_tool_call] * 10)

    noop = Tool(
        name="noop",
        description="does nothing",
        input_schema={"type": "object", "properties": {}},
        executor=lambda inp: ("nothing happened", False),
    )

    agent = Agent(
        config=AgentConfig(max_iterations=3),
        tools=[noop],
        client=client,
    )
    result = agent.run("loop forever")
    assert not result.succeeded
    assert result.status == "max_iterations"
    assert result.iterations == 3


def test_agent_surfaces_max_tokens() -> None:
    client = FakeClient.from_responses(
        [
            FakeResponse(
                content=[FakeTextBlock("partial...")],
                stop_reason="max_tokens",
            )
        ]
    )
    agent = Agent(
        config=AgentConfig(max_iterations=5),
        tools=[],
        client=client,
    )
    result = agent.run("write a long thing")
    assert result.status == "max_tokens"
    assert result.error is not None


def test_agent_respects_token_budget() -> None:
    """If we cross the token budget mid-loop, stop with budget_exceeded."""
    # Each scripted response reports 200 input + 100 output = 300 tokens.
    big_usage = FakeUsage(input_tokens=200, output_tokens=100)
    loop = FakeResponse(
        content=[FakeToolUseBlock(id="t1", name="noop", input={})],
        stop_reason="tool_use",
        usage=big_usage,
    )
    client = FakeClient.from_responses([loop, loop, loop, text_response("done")])

    noop = Tool(
        name="noop",
        description="x",
        input_schema={"type": "object", "properties": {}},
        executor=lambda inp: ("ok", False),
    )
    agent = Agent(
        config=AgentConfig(max_iterations=10, token_budget=500),
        tools=[noop],
        client=client,
    )
    result = agent.run("burn budget")
    # First iteration uses 300; second iteration's budget check sees 300 < 500
    # and proceeds; usage becomes 600; third iteration sees 600 >= 500 and stops.
    assert result.status == "budget_exceeded"


# ---- Token usage accounting -----------------------------------------

def test_agent_accumulates_token_counts() -> None:
    usage1 = FakeUsage(input_tokens=100, output_tokens=20)
    usage2 = FakeUsage(input_tokens=150, output_tokens=30)
    client = FakeClient.from_responses(
        [
            FakeResponse(
                content=[FakeToolUseBlock(id="t1", name="noop", input={})],
                stop_reason="tool_use",
                usage=usage1,
            ),
            FakeResponse(
                content=[FakeTextBlock("done")],
                stop_reason="end_turn",
                usage=usage2,
            ),
        ]
    )
    noop = Tool(
        name="noop",
        description="x",
        input_schema={"type": "object", "properties": {}},
        executor=lambda inp: ("ok", False),
    )
    agent = Agent(
        config=AgentConfig(max_iterations=5),
        tools=[noop],
        client=client,
    )
    result = agent.run("test")
    assert result.input_tokens == 250
    assert result.output_tokens == 50


# ---- System prompt caching path -----------------------------------

def test_system_prompt_uses_cache_block() -> None:
    """With cache_system_prompt=True, the system kwarg is the cache-enabled list."""
    client = FakeClient.from_responses([text_response("done")])
    agent = Agent(
        config=AgentConfig(
            system_prompt="You are helpful.",
            cache_system_prompt=True,
        ),
        tools=[],
        client=client,
    )
    agent.run("hi")
    call = client.messages.captured_calls[0]
    assert isinstance(call["system"], list)
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_system_prompt_without_caching() -> None:
    client = FakeClient.from_responses([text_response("done")])
    agent = Agent(
        config=AgentConfig(
            system_prompt="You are helpful.",
            cache_system_prompt=False,
        ),
        tools=[],
        client=client,
    )
    agent.run("hi")
    call = client.messages.captured_calls[0]
    assert call["system"] == "You are helpful."


# ---- Callback for live UIs ----------------------------------------

def test_on_tool_call_callback_fires(tmp_path: Path) -> None:
    calls = []

    def cb(name, inp, content, is_error):
        calls.append((name, inp, is_error))

    client = FakeClient.from_responses(
        [
            tool_call_response("list_files", {}, "t1"),
            text_response("done"),
        ]
    )
    agent = Agent(
        config=AgentConfig(),
        tools=filesystem_tools(tmp_path),
        client=client,
        on_tool_call=cb,
    )
    agent.run("list")
    assert len(calls) == 1
    assert calls[0][0] == "list_files"
    assert calls[0][2] is False


def test_callback_exception_does_not_break_loop(tmp_path: Path) -> None:
    """Callback failures must not propagate into the agent loop."""
    def cb(*args, **kwargs):
        raise RuntimeError("ui crash")

    client = FakeClient.from_responses(
        [
            tool_call_response("list_files", {}, "t1"),
            text_response("done"),
        ]
    )
    agent = Agent(
        config=AgentConfig(),
        tools=filesystem_tools(tmp_path),
        client=client,
        on_tool_call=cb,
    )
    result = agent.run("list")
    assert result.succeeded


# ---- Trajectory logging --------------------------------------------

def test_trajectory_logger_records_events(tmp_path: Path) -> None:
    import json

    from agent_harness import TrajectoryLogger

    logger = TrajectoryLogger(tmp_path / "logs")
    client = FakeClient.from_responses(
        [
            tool_call_response("list_files", {}, "t1"),
            text_response("done"),
        ]
    )
    agent = Agent(
        config=AgentConfig(),
        tools=filesystem_tools(tmp_path / "sb"),
        client=client,
        logger=logger,
    )
    agent.run("list")

    events = [json.loads(line) for line in logger.path.read_text().splitlines()]
    event_types = [e["event"] for e in events]
    assert "session_start" in event_types
    assert "model_response" in event_types
    assert "tool_call" in event_types
    assert "completed" in event_types
