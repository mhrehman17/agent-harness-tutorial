"""Agent harness — a teaching implementation of an LLM agent loop.

This package accompanies the conference tutorial "Building Agent Harnesses."
It's intentionally readable rather than maximally clever: you should be able
to read every module top to bottom and understand what's happening.

Public API:

    from agent_harness import Agent, AgentConfig
    from agent_harness.tools import filesystem_tools, bash_tool

    agent = Agent(
        config=AgentConfig(system_prompt="..."),
        tools=filesystem_tools(sandbox_dir) + [bash_tool(sandbox_dir)],
    )
    result = agent.run("Fix the failing tests in test_module.py")

For a runnable example, see ``examples/coding_agent.py``.
"""

from agent_harness.agent import Agent, AgentResult
from agent_harness.config import AgentConfig
from agent_harness.errors import (
    AgentError,
    APIError,
    IterationLimitError,
    SandboxEscapeError,
    ToolExecutionError,
)
from agent_harness.logging import TrajectoryLogger
from agent_harness.tools import Tool, ToolRegistry, bash_tool, filesystem_tools

__version__ = "0.1.0"

__all__ = [
    "Agent",
    "AgentConfig",
    "AgentError",
    "AgentResult",
    "APIError",
    "IterationLimitError",
    "SandboxEscapeError",
    "Tool",
    "ToolExecutionError",
    "ToolRegistry",
    "TrajectoryLogger",
    "bash_tool",
    "filesystem_tools",
]
