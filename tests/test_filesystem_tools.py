"""Tests for the filesystem tools."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent_harness.tools import filesystem_tools


@pytest.fixture
def fs_tools(tmp_path: Path):
    return {t.name: t for t in filesystem_tools(tmp_path)}


def test_list_empty_directory(fs_tools, tmp_path: Path) -> None:
    content, is_error = fs_tools["list_files"].executor({"path": "."})
    assert not is_error
    assert "empty" in content.lower()


def test_list_files_with_content(fs_tools, tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("hi")
    (tmp_path / "b.txt").write_text("hi")
    (tmp_path / "sub").mkdir()

    content, is_error = fs_tools["list_files"].executor({"path": "."})
    assert not is_error
    assert "a.txt" in content
    assert "b.txt" in content
    assert "sub/" in content


def test_list_files_default_path(fs_tools, tmp_path: Path) -> None:
    """Omitting 'path' defaults to '.'."""
    (tmp_path / "f.txt").write_text("hi")
    content, is_error = fs_tools["list_files"].executor({})
    assert not is_error
    assert "f.txt" in content


def test_list_files_nonexistent(fs_tools) -> None:
    content, is_error = fs_tools["list_files"].executor({"path": "ghost"})
    assert is_error
    assert "does not exist" in content


def test_read_file(fs_tools, tmp_path: Path) -> None:
    (tmp_path / "x.txt").write_text("hello world")
    content, is_error = fs_tools["read_file"].executor({"path": "x.txt"})
    assert not is_error
    assert content == "hello world"


def test_read_missing_file(fs_tools) -> None:
    content, is_error = fs_tools["read_file"].executor({"path": "ghost.txt"})
    assert is_error
    assert "not a file" in content


def test_read_requires_path(fs_tools) -> None:
    content, is_error = fs_tools["read_file"].executor({})
    assert is_error
    assert "required" in content


def test_write_file_creates(fs_tools, tmp_path: Path) -> None:
    content, is_error = fs_tools["write_file"].executor(
        {"path": "new.txt", "content": "data"}
    )
    assert not is_error
    assert (tmp_path / "new.txt").read_text() == "data"


def test_write_file_creates_subdirs(fs_tools, tmp_path: Path) -> None:
    content, is_error = fs_tools["write_file"].executor(
        {"path": "a/b/c.txt", "content": "deep"}
    )
    assert not is_error
    assert (tmp_path / "a" / "b" / "c.txt").read_text() == "deep"


def test_write_file_overwrites(fs_tools, tmp_path: Path) -> None:
    (tmp_path / "x.txt").write_text("original")
    fs_tools["write_file"].executor({"path": "x.txt", "content": "new"})
    assert (tmp_path / "x.txt").read_text() == "new"


def test_edit_file_unique_match(fs_tools, tmp_path: Path) -> None:
    (tmp_path / "code.py").write_text("def add(a, b):\n    return a - b\n")
    content, is_error = fs_tools["edit_file"].executor(
        {
            "path": "code.py",
            "old_string": "return a - b",
            "new_string": "return a + b",
        }
    )
    assert not is_error
    assert "a + b" in (tmp_path / "code.py").read_text()


def test_edit_file_not_found(fs_tools, tmp_path: Path) -> None:
    (tmp_path / "code.py").write_text("hello")
    content, is_error = fs_tools["edit_file"].executor(
        {
            "path": "code.py",
            "old_string": "missing",
            "new_string": "anything",
        }
    )
    assert is_error
    assert "not found" in content


def test_edit_file_ambiguous_match(fs_tools, tmp_path: Path) -> None:
    (tmp_path / "code.py").write_text("foo\nfoo\nfoo\n")
    content, is_error = fs_tools["edit_file"].executor(
        {
            "path": "code.py",
            "old_string": "foo",
            "new_string": "bar",
        }
    )
    assert is_error
    assert "3 times" in content


def test_sandbox_escape_via_absolute_path(fs_tools) -> None:
    content, is_error = fs_tools["read_file"].executor({"path": "/etc/passwd"})
    assert is_error


def test_sandbox_escape_via_traversal(fs_tools) -> None:
    content, is_error = fs_tools["read_file"].executor(
        {"path": "../../../etc/passwd"}
    )
    assert is_error
