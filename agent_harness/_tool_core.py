"""Tool abstraction.

A ``Tool`` bundles three things:

1. A schema (name, description, JSON Schema input definition) that gets
   passed to the model.
2. An executor function ``(input_dict) -> (content_str, is_error_bool)``.
3. Optional metadata (whether it's safe to run in parallel with itself).

This separation lets tools be shared between agents and tested in
isolation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Tuple

ToolExecutor = Callable[[Dict[str, Any]], Tuple[str, bool]]


@dataclass
class Tool:
    """A single tool the model can call.

    The executor returns ``(content, is_error)``. ``content`` is the
    string the model will see; ``is_error`` flags failures so the API
    can mark the result accordingly.

    Attributes:
        name: Identifier the model uses to call the tool. snake_case.
        description: Documentation the model sees. Write it like docs
            for an intelligent reader who has never seen this tool.
        input_schema: JSON Schema describing accepted arguments.
        executor: Callable that runs the tool. Receives the parsed
            input dict, returns ``(content, is_error)``.
        parallel_safe: If True, this tool may run concurrently with
            other parallel-safe tools in the same turn. Default False
            for safety.
    """

    name: str
    description: str
    input_schema: Dict[str, Any]
    executor: ToolExecutor
    parallel_safe: bool = False

    def to_api_schema(self) -> Dict[str, Any]:
        """Return the dict the Anthropic API expects in ``tools=[...]``."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


@dataclass
class ToolRegistry:
    """Collection of tools keyed by name.

    Wraps a list with name-based lookup and execution. Raises
    ``KeyError`` for unknown tool names rather than returning silent
    errors — unknown tools indicate a bug in the harness, not a model
    mistake.
    """

    tools: List[Tool] = field(default_factory=list)

    def __post_init__(self) -> None:
        seen = set()
        for t in self.tools:
            if t.name in seen:
                raise ValueError(f"Duplicate tool name: {t.name}")
            seen.add(t.name)

    def add(self, tool: Tool) -> None:
        if any(t.name == tool.name for t in self.tools):
            raise ValueError(f"Duplicate tool name: {tool.name}")
        self.tools.append(tool)

    def by_name(self, name: str) -> Tool:
        for t in self.tools:
            if t.name == name:
                return t
        raise KeyError(f"No such tool: {name}")

    def execute(self, name: str, tool_input: Dict[str, Any]) -> Tuple[str, bool]:
        """Run a tool by name. Returns ``(content, is_error)``."""
        tool = self.by_name(name)
        return tool.executor(tool_input)

    def api_schemas(self) -> List[Dict[str, Any]]:
        """Return the list of schemas to pass to ``tools=`` on the API."""
        return [t.to_api_schema() for t in self.tools]

    def __iter__(self):
        return iter(self.tools)

    def __len__(self) -> int:
        return len(self.tools)
