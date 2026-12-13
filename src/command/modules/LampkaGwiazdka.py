import logging

from command.IntentModule import IntentModule, CommandOutput
from helpers.Lamps import GWIAZDKA, set_power

logger = logging.getLogger(__name__)


class LampkaGwiazdka(IntentModule):
    schedulable = True

    @property
    def tool_name(self) -> str:
        return "lampka_gwiazdka"

    @property
    def tool_schema(self) -> dict:
        return {
            "name": "lampka_gwiazdka",
            "description": "Użytkownik chce włączyć lub wyłączyć lampkę gwiazdkę "
                           "(lampka w kształcie gwiazdki w salonie, wisząca w oknie). "
                           "Używaj tylko, gdy użytkownik wyraźnie wskazał gwiazdkę, salon lub okno.",
            "parameters": {
                "type": "object",
                "properties": {
                    "state": {
                        "type": "string",
                        "enum": ["on", "off"],
                        "description": "on — włącz gwiazdkę, off — wyłącz gwiazdkę",
                    }
                },
                "required": ["state"],
            },
        }

    def execute(self, args: dict = {}) -> CommandOutput:
        if args.get("state") == "on":
            set_power([GWIAZDKA], True)
            return CommandOutput('Włączam gwiazdkę', ['Gwiazdka włączona', 'Włączam gwiazdkę'])
        else:
            set_power([GWIAZDKA], False)
            return CommandOutput('Wyłączam gwiazdkę', ['Gwiazdka wyłączona', 'Wyłączam gwiazdkę'])
