"""Typed contracts for PIXEL tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Callable


class PermissionLevel(StrEnum):
    AUTOMATIC = "automatic"
    CONFIRMATION = "confirmation"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class ToolParameter:
    name: str
    type: str
    description: str
    required: bool = False
    enum: tuple[str, ...] | None = None


@dataclass
class ToolResult:
    ok: bool
    tool: str
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    needs_confirmation: bool = False
    summary: str = ""

    def as_text(self) -> str:
        if self.needs_confirmation:
            return self.summary or "Esta ação precisa de confirmação do usuário."
        if not self.ok:
            return self.error or "A ferramenta falhou."
        return self.summary or str(self.data)


ToolHandler = Callable[[dict[str, Any]], ToolResult]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    category: str
    permission: PermissionLevel
    timeout_seconds: float
    parameters: tuple[ToolParameter, ...]
    handler: ToolHandler

    def schema(self) -> dict[str, Any]:
        properties: dict[str, Any] = {}
        required: list[str] = []
        for parameter in self.parameters:
            item: dict[str, Any] = {
                "type": parameter.type,
                "description": parameter.description,
            }
            if parameter.enum:
                item["enum"] = list(parameter.enum)
            properties[parameter.name] = item
            if parameter.required:
                required.append(parameter.name)
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            },
        }
