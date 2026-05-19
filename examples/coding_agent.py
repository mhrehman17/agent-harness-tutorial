#!/usr/bin/env python3
"""A coding agent that fixes bugs in a sandboxed Python project.

This is the canonical example: an agent that reads test files, runs
tests, identifies bugs, fixes them, and verifies the fix.

Usage:
    # Set up sandbox with a buggy file (or use scripts/seed_sandbox.py)
    cp examples/sandbox_seed/calculator_bug/* ./sandbox/

    # Run the agent
    export ANTHROPIC_API_KEY=sk-ant-...
    python examples/coding_agent.py "Fix the failing tests in calculator.py"

The first positional argument is the task. The sandbox path can be
overridden with --sandbox; defaults to ``./sandbox``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_harness import Agent, AgentConfig, TrajectoryLogger
from agent_harness.tools import bash_tool, filesystem_tools

SYSTEM_PROMPT = """You are a coding agent. You have access to a sandboxed Python project
via these tools: list_files, read_file, write_file, edit_file, bash.

Your workflow for fixing failing code:

1. Read the relevant test files to understand what's expected.
2. Run the tests to see what fails and how.
3. Read the implementation files involved.
4. Identify the bug. Think carefully — don't guess.
5. Fix the bug using edit_file for targeted changes (preferred) or
   write_file for whole-file rewrites.
6. Re-run the tests to confirm the fix.
7. Stop when all tests pass. Briefly report what you found and changed.

Guidelines:
- Be methodical. Read before writing.
- For edit_file, include enough surrounding context in old_string to
  make the match unique.
- Don't make unrelated changes. Fix the bug, nothing more.
- If a test failure surprises you, read the test carefully — it's
  usually correct.
- If you've tried the same fix twice without success, stop and
  reconsider rather than trying a third variation.
"""


def render_tool_call(name: str, tool_input: dict, content: str, is_error: bool) -> None:
    """Pretty-print a tool call for the live terminal UI."""
    marker = "✗" if is_error else "✓"
    args_preview = json.dumps(tool_input, ensure_ascii=False)[:120]
    print(f"\n  → {name}({args_preview})")
    content_preview = content[:300]
    if len(content) > 300:
        content_preview += "..."
    prefix = "    "
    indented = "\n".join(prefix + line for line in content_preview.splitlines())
    print(f"  {marker}{indented[1:]}" if indented else f"  {marker}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", help="Natural-language task for the agent.")
    parser.add_argument(
        "--sandbox",
        default="./sandbox",
        help="Sandbox directory (default: ./sandbox)",
    )
    parser.add_argument(
        "--log-dir",
        default="./agent_logs",
        help="Directory for JSONL trajectory logs (default: ./agent_logs)",
    )
    parser.add_argument(
        "--model",
        default="claude-opus-4-7",
        help="Model identifier (default: claude-opus-4-7)",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=25,
        help="Hard cap on loop iterations (default: 25)",
    )
    parser.add_argument(
        "--token-budget",
        type=int,
        default=None,
        help="Optional total token budget for the session.",
    )
    args = parser.parse_args()

    sandbox = Path(args.sandbox).resolve()
    log_dir = Path(args.log_dir).resolve()

    print(f"Task     : {args.task}")
    print(f"Sandbox  : {sandbox}")
    print(f"Model    : {args.model}")
    print()

    logger = TrajectoryLogger(log_dir)
    print(f"Session  : {logger.session_id}")
    print(f"Log file : {logger.path}")
    print()

    config = AgentConfig(
        model=args.model,
        system_prompt=SYSTEM_PROMPT,
        max_iterations=args.max_iterations,
        token_budget=args.token_budget,
    )

    tools = filesystem_tools(sandbox) + [bash_tool(sandbox)]

    agent = Agent(
        config=config,
        tools=tools,
        logger=logger,
        on_tool_call=render_tool_call,
    )

    result = agent.run(args.task)

    print("\n" + "=" * 60)
    print(f"Status      : {result.status}")
    print(f"Iterations  : {result.iterations}")
    print(
        f"Tokens      : {result.input_tokens:,} in, "
        f"{result.output_tokens:,} out"
    )
    if result.cache_read_tokens:
        print(f"Cache hits  : {result.cache_read_tokens:,} read")
    if result.final_text:
        print("\nFinal response:")
        print("-" * 60)
        print(result.final_text)
    if result.error:
        print(f"\nError: {result.error}")

    return 0 if result.succeeded else 1


if __name__ == "__main__":
    sys.exit(main())
