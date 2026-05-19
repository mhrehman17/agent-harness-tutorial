#!/usr/bin/env python3
"""Minimal example — the simplest possible agent.

Demonstrates the basic flow with one tool. Run with:

    export ANTHROPIC_API_KEY=sk-ant-...
    python examples/minimal_agent.py
"""

from __future__ import annotations

import datetime

from agent_harness import Agent, AgentConfig, Tool


def current_time_executor(tool_input: dict) -> tuple[str, bool]:
    return datetime.datetime.now().isoformat(), False


def main() -> None:
    time_tool = Tool(
        name="current_time",
        description="Returns the current date and time as an ISO 8601 string.",
        input_schema={"type": "object", "properties": {}},
        executor=current_time_executor,
        parallel_safe=True,
    )

    agent = Agent(
        config=AgentConfig(
            system_prompt="You are a concise assistant.",
            max_iterations=5,
        ),
        tools=[time_tool],
    )

    result = agent.run("What time is it right now?")
    print(result.final_text)


if __name__ == "__main__":
    main()
