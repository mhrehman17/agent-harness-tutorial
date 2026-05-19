"""Bash tool — sandboxed shell command execution.

**Security caveat**: ``cwd=`` is not a jail. The shell command can use
absolute paths, can ``cd`` elsewhere, can write outside the sandbox.
For untrusted code, run the agent inside a container with no network
access and restricted mounts. This tool is appropriate for trusted
codebases (your own project, CI tasks, etc.) but not for arbitrary
user-submitted code.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, Tuple

from agent_harness._tool_core import Tool
from agent_harness.sandbox import ensure_sandbox
from agent_harness.truncate import truncate


def _run_bash(
    sandbox: Path,
    timeout: int,
    tool_input: Dict[str, Any],
) -> Tuple[str, bool]:
    try:
        command = tool_input["command"]
    except KeyError:
        return "Error: 'command' is required", True

    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=sandbox,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout}s: {command}", True
    except OSError as e:
        return f"Error: could not execute command: {e}", True

    parts = [f"$ {command}"]
    if result.stdout:
        parts.append(f"--- stdout ---\n{result.stdout.rstrip()}")
    if result.stderr:
        parts.append(f"--- stderr ---\n{result.stderr.rstrip()}")
    parts.append(f"--- exit code: {result.returncode} ---")

    output = truncate("\n".join(parts), max_chars=8000)
    return output, result.returncode != 0


def bash_tool(sandbox_dir: Path, timeout: int = 30) -> Tool:
    """Build a bash execution tool bound to ``sandbox_dir``.

    Args:
        sandbox_dir: Working directory for commands. Created if needed.
        timeout: Per-command timeout in seconds. Commands exceeding
            this are killed and an error is returned.

    Returns:
        A single ``Tool`` instance.

    Example:
        >>> from pathlib import Path
        >>> from agent_harness.tools import bash_tool
        >>> tool = bash_tool(Path("./sandbox"))
        >>> tool.name
        'bash'
    """
    sandbox = ensure_sandbox(sandbox_dir)

    return Tool(
        name="bash",
        description=(
            f"Runs a bash command in the sandbox directory. Returns "
            f"stdout, stderr, and exit code. Stateless: each call "
            f"starts in the sandbox root with no preserved environment "
            f"(no persistent cd, no exported variables). For multi-step "
            f"shell logic, combine commands with && or ;. Per-command "
            f"timeout: {timeout} seconds."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The bash command to execute.",
                }
            },
            "required": ["command"],
        },
        executor=lambda inp: _run_bash(sandbox, timeout, inp),
        parallel_safe=False,  # commands often have side effects
    )
