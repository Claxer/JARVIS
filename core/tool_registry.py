from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    handler: Callable[..., Any]
    read_only: bool = True
    requires_approval: bool = False


class ToolRegistry:
    """A fixed registry: callers can invoke registered tools, never arbitrary code."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not tool.name.isidentifier():
            raise ValueError("Tool names must be valid identifiers.")
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def execute(self, name: str, *, approved: bool = False, **kwargs: Any) -> Any:
        tool = self.get(name)
        if tool is None:
            raise KeyError(f"Unknown tool: {name}")
        if (tool.requires_approval or not tool.read_only) and not approved:
            raise PermissionError(f"Tool '{name}' requires explicit user approval.")
        return tool.handler(**kwargs)
