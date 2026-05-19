"""Tests for Tool and ToolRegistry."""

from __future__ import annotations

import pytest

from agent_harness import Tool, ToolRegistry


def _make_tool(name: str = "noop") -> Tool:
    return Tool(
        name=name,
        description="A no-op tool.",
        input_schema={"type": "object", "properties": {}},
        executor=lambda inp: ("ok", False),
    )


def test_registry_lookup() -> None:
    t = _make_tool("hello")
    r = ToolRegistry([t])
    assert r.by_name("hello") is t


def test_registry_rejects_duplicate_at_init() -> None:
    with pytest.raises(ValueError, match="Duplicate"):
        ToolRegistry([_make_tool("x"), _make_tool("x")])


def test_registry_rejects_duplicate_on_add() -> None:
    r = ToolRegistry([_make_tool("x")])
    with pytest.raises(ValueError, match="Duplicate"):
        r.add(_make_tool("x"))


def test_registry_unknown_tool() -> None:
    r = ToolRegistry([_make_tool("x")])
    with pytest.raises(KeyError):
        r.by_name("not-here")


def test_registry_execute() -> None:
    r = ToolRegistry([_make_tool("noop")])
    content, is_error = r.execute("noop", {})
    assert content == "ok"
    assert is_error is False


def test_api_schemas_format() -> None:
    r = ToolRegistry([_make_tool("foo")])
    schemas = r.api_schemas()
    assert schemas == [
        {
            "name": "foo",
            "description": "A no-op tool.",
            "input_schema": {"type": "object", "properties": {}},
        }
    ]


def test_registry_len_and_iter() -> None:
    tools = [_make_tool("a"), _make_tool("b")]
    r = ToolRegistry(tools)
    assert len(r) == 2
    assert list(r) == tools
