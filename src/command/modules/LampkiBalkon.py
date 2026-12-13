import logging

from command.IntentModule import IntentModule, CommandOutput
from helpers.Lamps import BALKON, set_power

logger = logging.getLogger(__name__)


class LampkiBalkon(IntentModule):
    schedulable = True

    @property
    def tool_name(self) -> str:
        return "lampki_balkon"

    @property
    def tool_schema(self) -> dict:
        return {
            "name": "lampki_balkon",
            "description": "Użytkownik chce włączyć lub wyłączyć lampki na balkonie "
                           "(lampki zewnętrzne świecące na balkonie i w ogródku). "
                           "Używaj tylko, gdy użytkownik wyraźnie wskazał balkon, ogródek lub lampki na zewnątrz.",
            "parameters": {
                "type": "object",
                "properties": {
                    "state": {
                        "type": "string",
                        "enum": ["on", "off"],
                        "description": "on — włącz lampki na balkonie, off — wyłącz lampki na balkonie",
                    }
                },
                "required": ["state"],
            },
        }

    def execute(self, args: dict = {}) -> CommandOutput:
        if args.get("state") == "on":
            set_power([BALKON], True)
            return CommandOutput('Włączam lampki na balkonie', ['Lampki na balkonie włączone', 'Włączam lampki na balkonie'])
        else:
            set_power([BALKON], False)
            return CommandOutput('Wyłączam lampki na balkonie', ['Lampki na balkonie wyłączone', 'Wyłączam lampki na balkonie'])
