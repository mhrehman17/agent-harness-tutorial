"""Built-in tool implementations.

This subpackage exposes:

- ``Tool`` and ``ToolRegistry`` for building your own tools
- ``filesystem_tools(sandbox_dir)`` for sandboxed file access
- ``bash_tool(sandbox_dir)`` for sandboxed shell execution

The factory pattern (functions that return Tool instances) means you
configure tools once with their dependencies (the sandbox path) and
get back ready-to-use objects.
"""

from agent_harness._tool_core import Tool, ToolExecutor, ToolRegistry
from agent_harness.tools.bash import bash_tool
from agent_harness.tools.filesystem import filesystem_tools

__all__ = [
    "Tool",
    "ToolExecutor",
    "ToolRegistry",
    "bash_tool",
    "filesystem_tools",
]
