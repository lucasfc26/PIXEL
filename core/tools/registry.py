"""Typed tool registry with validation, timeout and permission checks."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from typing import Any

from core.tools.types import PermissionLevel, ToolResult, ToolSpec


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"Ferramenta já registrada: {spec.name}")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def list_tools(self) -> list[ToolSpec]:
        return list(self._tools.values())

    def schemas(self) -> list[dict[str, Any]]:
        return [
            spec.schema()
            for spec in self._tools.values()
            if spec.permission is not PermissionLevel.BLOCKED
        ]

    def execute(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        confirmed: bool = False,
    ) -> ToolResult:
        spec = self._tools.get(name)
        if spec is None:
            return ToolResult(ok=False, tool=name, error=f"Ferramenta desconhecida: {name}")
        if spec.permission is PermissionLevel.BLOCKED:
            return ToolResult(ok=False, tool=name, error="Esta ação está bloqueada.")
        payload = arguments or {}
        error = _validate(spec, payload)
        if error:
            return ToolResult(ok=False, tool=name, error=error)
        if spec.permission is PermissionLevel.CONFIRMATION and not confirmed:
            return ToolResult(
                ok=False,
                tool=name,
                needs_confirmation=True,
                data={"arguments": payload},
                summary=(
                    f"A ação '{spec.name}' precisa de confirmação. "
                    "Diga sim para autorizar ou não para cancelar."
                ),
            )
        pool = ThreadPoolExecutor(max_workers=1)
        try:
            return pool.submit(spec.handler, payload).result(timeout=spec.timeout_seconds)
        except FutureTimeout:
            return ToolResult(ok=False, tool=name, error="A ferramenta excedeu o tempo limite.")
        except Exception as exc:  # noqa: BLE001
            return ToolResult(ok=False, tool=name, error=str(exc))
        finally:
            # Esperar a thread aqui anularia o tempo limite.
            pool.shutdown(wait=False)


def _validate(spec: ToolSpec, payload: dict[str, Any]) -> str | None:
    known = {parameter.name: parameter for parameter in spec.parameters}
    extra = set(payload) - set(known)
    if extra:
        return f"Parâmetros não permitidos: {', '.join(sorted(extra))}"
    for parameter in spec.parameters:
        if parameter.required and parameter.name not in payload:
            return f"Parâmetro obrigatório ausente: {parameter.name}"
        if parameter.name not in payload:
            continue
        value = payload[parameter.name]
        if not _matches_type(parameter.type, value):
            return f"Tipo inválido para {parameter.name}."
        if parameter.enum and str(value) not in parameter.enum:
            return f"Valor inválido para {parameter.name}."
    return None


def _matches_type(expected: str, value: Any) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    return False
