import logging

from command.IntentModule import IntentModule, CommandOutput
from helpers.Lamps import ALL_LAMPS, set_power

logger = logging.getLogger(__name__)


class WszystkieLampki(IntentModule):
    schedulable = True

    @property
    def tool_name(self) -> str:
        return "wszystkie_lampki"

    @property
    def tool_schema(self) -> dict:
        return {
            "name": "wszystkie_lampki",
            "description": "Użytkownik chce włączyć lub wyłączyć wszystkie lampki naraz "
                           "(np. 'włącz wszystkie lampki', 'zgaś wszystkie światełka'). "
                           "Używaj tylko, gdy wyraźnie mówi o wszystkich lampkach.",
            "parameters": {
                "type": "object",
                "properties": {
                    "state": {
                        "type": "string",
                        "enum": ["on", "off"],
                        "description": "on — włącz wszystkie lampki, off — wyłącz wszystkie lampki",
                    }
                },
                "required": ["state"],
            },
        }

    def execute(self, args: dict = {}) -> CommandOutput:
        on = args.get("state") == "on"
        set_power(ALL_LAMPS, on)
        if on:
            return CommandOutput('Włączam wszystkie lampki', ['Wszystkie lampki włączone', 'Włączam wszystkie lampki'])
        return CommandOutput('Wyłączam wszystkie lampki', ['Wszystkie lampki wyłączone', 'Wyłączam wszystkie lampki'])
