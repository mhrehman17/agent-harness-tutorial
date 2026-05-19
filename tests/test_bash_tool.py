"""Tests for the bash tool.

These actually invoke a shell, so they're skipped on platforms
without one (Windows in CI mostly).
"""

from __future__ import annotations

import platform
from pathlib import Path

import pytest

from agent_harness.tools import bash_tool

requires_bash = pytest.mark.skipif(
    platform.system() == "Windows",
    reason="bash tool requires a POSIX shell",
)


@requires_bash
def test_bash_simple_command(tmp_path: Path) -> None:
    tool = bash_tool(tmp_path)
    content, is_error = tool.executor({"command": "echo hello"})
    assert not is_error
    assert "hello" in content
    assert "exit code: 0" in content


@requires_bash
def test_bash_non_zero_exit(tmp_path: Path) -> None:
    tool = bash_tool(tmp_path)
    content, is_error = tool.executor({"command": "exit 7"})
    assert is_error
    assert "exit code: 7" in content


@requires_bash
def test_bash_stderr_captured(tmp_path: Path) -> None:
    tool = bash_tool(tmp_path)
    content, is_error = tool.executor({"command": "echo problem >&2"})
    assert not is_error  # exit 0 despite stderr
    assert "stderr" in content
    assert "problem" in content


@requires_bash
def test_bash_runs_in_sandbox(tmp_path: Path) -> None:
    """pwd should report the sandbox directory."""
    tool = bash_tool(tmp_path)
    content, is_error = tool.executor({"command": "pwd"})
    assert not is_error
    assert str(tmp_path.resolve()) in content


@requires_bash
def test_bash_timeout(tmp_path: Path) -> None:
    tool = bash_tool(tmp_path, timeout=1)
    content, is_error = tool.executor({"command": "sleep 5"})
    assert is_error
    assert "timed out" in content


@requires_bash
def test_bash_requires_command(tmp_path: Path) -> None:
    tool = bash_tool(tmp_path)
    content, is_error = tool.executor({})
    assert is_error
    assert "required" in content
