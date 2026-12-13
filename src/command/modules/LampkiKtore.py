import logging

from command.IntentModule import IntentModule, CommandOutput

logger = logging.getLogger(__name__)


class LampkiKtore(IntentModule):
    """Asks which lamps the user meant when the command does not say."""

    @property
    def tool_name(self) -> str:
        return "lampki_ktore"

    @property
    def tool_schema(self) -> dict:
        return {
            "name": "lampki_ktore",
            "description": "Użytkownik chce włączyć lub wyłączyć lampki, ale nie powiedział których "
                           "(np. 'włącz lampki', 'zgaś światełka'). "
                           "NIE używaj, gdy wskazał gwiazdkę, salon, okno, balkon, ogródek lub wszystkie lampki.",
            "parameters": {
                "type": "object",
                "properties": {
                    "state": {
                        "type": "string",
                        "enum": ["on", "off"],
                        "description": "on — chce włączyć, off — chce wyłączyć",
                    }
                },
                "required": ["state"],
            },
        }

    def execute(self, args: dict = {}) -> CommandOutput:
        verb = 'włączyć' if args.get("state") == "on" else 'wyłączyć'
        question = f'Które lampki {verb}: gwiazdkę w salonie, lampki na balkonie, czy wszystkie?'
        # remember: keep the question in conversation history so the answer is understood in context
        return CommandOutput('Które lampki?', [question], extra={"remember": True})
