"""Tests for the sandbox path resolution."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from agent_harness.errors import SandboxEscapeError
from agent_harness.sandbox import ensure_sandbox, safe_path


def test_safe_path_allows_simple_relative(tmp_path: Path) -> None:
    result = safe_path(tmp_path, "foo.txt")
    assert result == (tmp_path / "foo.txt").resolve()


def test_safe_path_allows_nested(tmp_path: Path) -> None:
    result = safe_path(tmp_path, "sub/dir/file.txt")
    assert result.is_relative_to(tmp_path.resolve())


def test_safe_path_rejects_absolute(tmp_path: Path) -> None:
    with pytest.raises(SandboxEscapeError, match="Absolute paths"):
        safe_path(tmp_path, "/etc/passwd")


def test_safe_path_rejects_parent_traversal(tmp_path: Path) -> None:
    with pytest.raises(SandboxEscapeError, match="escapes sandbox"):
        safe_path(tmp_path, "../../etc/passwd")


def test_safe_path_rejects_empty(tmp_path: Path) -> None:
    with pytest.raises(SandboxEscapeError):
        safe_path(tmp_path, "")


def test_safe_path_handles_dot(tmp_path: Path) -> None:
    """'.' should resolve to the sandbox root itself."""
    result = safe_path(tmp_path, ".")
    assert result == tmp_path.resolve()


def test_safe_path_rejects_symlink_escape(tmp_path: Path) -> None:
    """A symlink pointing outside the sandbox must not be followed."""
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("secret")
    try:
        link = tmp_path / "link"
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not supported here")

    with pytest.raises(SandboxEscapeError):
        safe_path(tmp_path, "link")


def test_ensure_sandbox_creates_directory(tmp_path: Path) -> None:
    target = tmp_path / "new" / "deep" / "sandbox"
    result = ensure_sandbox(target)
    assert result.is_dir()
    assert result == target.resolve()
