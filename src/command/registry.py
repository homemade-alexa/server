"""Globalny dostęp do załadowanych modułów i routera.

Potrzebny zadaniom schedulera (APScheduler zapisuje w bazie tylko nazwę narzędzia,
nie instancję modułu) oraz modułowi `Zaplanuj`, który rozwiązuje komendę przez router.
Wypełniany przez `Interpreter.__init__`.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from command.IntentModule import IntentModule
    from command.LLMRouter import LLMRouter

_modules: dict[str, IntentModule] = {}
_router: LLMRouter | None = None


def register(modules: list[IntentModule], router: LLMRouter) -> None:
    global _router
    _modules.clear()
    _modules.update({m.tool_name: m for m in modules})
    _router = router


def get_module(tool_name: str) -> IntentModule | None:
    return _modules.get(tool_name)


def get_router() -> LLMRouter:
    if _router is None:
        raise RuntimeError("Interpreter not initialised — command registry is empty")
    return _router
