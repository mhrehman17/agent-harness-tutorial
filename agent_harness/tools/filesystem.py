"""Filesystem tools for sandboxed file access.

Provides four tools:

- ``list_files``: enumerate a directory
- ``read_file``: read text content
- ``write_file``: create or overwrite a file
- ``edit_file``: targeted in-place edit by unique-string replacement

``edit_file`` deserves a note. For long files, asking the model to
rewrite the entire content via ``write_file`` is wasteful and error-
prone — it has to reproduce every line correctly. ``edit_file`` lets
the model specify only the change, with enough surrounding context
to make the target unique. This is the same pattern Claude Code uses
and it dramatically improves reliability.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple

from agent_harness._tool_core import Tool
from agent_harness.errors import SandboxEscapeError
from agent_harness.sandbox import ensure_sandbox, safe_path
from agent_harness.truncate import truncate


def _list_files(sandbox: Path, tool_input: Dict[str, Any]) -> Tuple[str, bool]:
    rel = tool_input.get("path", ".")
    try:
        target = safe_path(sandbox, rel)
    except SandboxEscapeError as e:
        return f"Error: {e}", True

    if not target.exists():
        return f"Error: path does not exist: {rel}", True
    if not target.is_dir():
        return f"Error: not a directory: {rel}", True

    items = []
    for item in sorted(target.iterdir()):
        marker = "/" if item.is_dir() else ""
        items.append(f"{item.name}{marker}")
    return ("\n".join(items) if items else "(empty directory)"), False


def _read_file(sandbox: Path, tool_input: Dict[str, Any]) -> Tuple[str, bool]:
    try:
        rel = tool_input["path"]
    except KeyError:
        return "Error: 'path' is required", True

    try:
        target = safe_path(sandbox, rel)
    except SandboxEscapeError as e:
        return f"Error: {e}", True

    if not target.is_file():
        return f"Error: not a file: {rel}", True

    try:
        content = target.read_text()
    except UnicodeDecodeError:
        return f"Error: file is not UTF-8 text: {rel}", True
    except OSError as e:
        return f"Error: could not read {rel}: {e}", True

    return truncate(content, max_chars=50_000), False


def _write_file(sandbox: Path, tool_input: Dict[str, Any]) -> Tuple[str, bool]:
    try:
        rel = tool_input["path"]
        content = tool_input["content"]
    except KeyError as e:
        return f"Error: missing required field: {e}", True

    try:
        target = safe_path(sandbox, rel)
    except SandboxEscapeError as e:
        return f"Error: {e}", True

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    except OSError as e:
        return f"Error: could not write {rel}: {e}", True

    return f"Wrote {len(content)} characters to {rel}", False


def _edit_file(sandbox: Path, tool_input: Dict[str, Any]) -> Tuple[str, bool]:
    try:
        rel = tool_input["path"]
        old = tool_input["old_string"]
        new = tool_input["new_string"]
    except KeyError as e:
        return f"Error: missing required field: {e}", True

    try:
        target = safe_path(sandbox, rel)
    except SandboxEscapeError as e:
        return f"Error: {e}", True

    if not target.is_file():
        return f"Error: not a file: {rel}", True

    content = target.read_text()
    count = content.count(old)
    if count == 0:
        preview = content[:300]
        return (
            f"Error: old_string not found in {rel}. "
            f"First 300 chars of file:\n{preview}"
        ), True
    if count > 1:
        return (
            f"Error: old_string appears {count} times in {rel}. "
            f"Add more surrounding context to make the match unique."
        ), True

    new_content = content.replace(old, new, 1)
    target.write_text(new_content)
    return f"Edited {rel} (1 replacement)", False


def filesystem_tools(sandbox_dir: Path) -> List[Tool]:
    """Build the filesystem tool set bound to ``sandbox_dir``.

    Args:
        sandbox_dir: Root directory. Created if it doesn't exist. All
            tools resolve paths against this directory and refuse
            operations that would escape it.

    Returns:
        A list of four ``Tool`` instances ready to register with an
        ``Agent``.

    Example:
        >>> from pathlib import Path
        >>> from agent_harness.tools import filesystem_tools
        >>> tools = filesystem_tools(Path("./sandbox"))
        >>> len(tools)
        4
        >>> [t.name for t in tools]
        ['list_files', 'read_file', 'write_file', 'edit_file']
    """
    sandbox = ensure_sandbox(sandbox_dir)

    return [
        Tool(
            name="list_files",
            description=(
                "Lists files and subdirectories at a relative path inside "
                "the sandbox. Use '.' for the sandbox root. Directories "
                "are marked with a trailing '/'. Returns one entry per line, "
                "or '(empty directory)' if the directory contains nothing."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "Relative path from sandbox root. Defaults to '.'"
                        ),
                    }
                },
            },
            executor=lambda inp: _list_files(sandbox, inp),
            parallel_safe=True,
        ),
        Tool(
            name="read_file",
            description=(
                "Reads the entire contents of a text file. Returns the "
                "file's content as a string. Files larger than 50,000 "
                "characters are head-tail truncated. For binary files, "
                "returns an error."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative path to the file.",
                    }
                },
                "required": ["path"],
            },
            executor=lambda inp: _read_file(sandbox, inp),
            parallel_safe=True,
        ),
        Tool(
            name="write_file",
            description=(
                "Writes content to a file, creating parent directories "
                "if needed. Overwrites the file if it exists. For small "
                "edits to existing files, prefer edit_file to avoid "
                "rewriting the whole content."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
            executor=lambda inp: _write_file(sandbox, inp),
            parallel_safe=False,
        ),
        Tool(
            name="edit_file",
            description=(
                "Replaces a single unique occurrence of old_string with "
                "new_string in an existing file. old_string must appear "
                "exactly once. Include enough surrounding context "
                "(usually 1-2 lines on each side) to make the match "
                "unique. Fails with a clear error if old_string is not "
                "found or appears multiple times."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_string": {
                        "type": "string",
                        "description": "Exact text to find. Must be unique in the file.",
                    },
                    "new_string": {
                        "type": "string",
                        "description": "Replacement text.",
                    },
                },
                "required": ["path", "old_string", "new_string"],
            },
            executor=lambda inp: _edit_file(sandbox, inp),
            parallel_safe=False,
        ),
    ]
