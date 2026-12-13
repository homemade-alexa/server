import logging
from datetime import datetime

from command import registry
from command.IntentModule import CommandOutput, IntentModule
from helpers.ReminderScheduler import fire_action, format_reminder_time, get_scheduler

log = logging.getLogger(__name__)


class Zaplanuj(IntentModule):
    @property
    def tool_name(self) -> str:
        return "zaplanuj"

    @property
    def tool_schema(self) -> dict:
        return {
            "name": "zaplanuj",
            "description": (
                "Użytkownik chce, żeby akcja (np. włączenie lub wyłączenie lampek, telewizora) "
                "została wykonana automatycznie o określonym czasie w przyszłości, "
                "np. 'wyłącz lampki na balkonie o 22:00', 'za godzinę wyłącz telewizor'. "
                "Nie używaj, gdy użytkownik chce tylko, żeby mu przypomnieć — wtedy użyj przypomnienie."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "scheduled_at": {
                        "type": "string",
                        "description": (
                            "Dokładny czas wykonania jako ISO 8601, np. '2025-01-15T22:00:00'. "
                            "Oblicz go na podstawie aktualnej daty i godziny podanej w prompcie systemowym."
                        ),
                    },
                    "command": {
                        "type": "string",
                        "description": (
                            "Polecenie do wykonania w trybie rozkazującym, bez wskazania czasu, "
                            "np. 'wyłącz lampki na balkonie'."
                        ),
                    },
                },
                "required": ["scheduled_at", "command"],
            },
        }

    def execute(self, args: dict = {}) -> CommandOutput:
        try:
            dt = datetime.fromisoformat(args["scheduled_at"])
        except (ValueError, KeyError) as e:
            log.warning(f"[SCHEDULE] could not parse scheduled_at: {args.get('scheduled_at')!r} — {e}")
            return CommandOutput("Zaplanuj", ["Przepraszam, nie rozumiem kiedy mam to zrobić."])

        if dt <= datetime.now():
            log.warning(f"[SCHEDULE] scheduled time is in the past: {dt.isoformat()}")
            return CommandOutput("Zaplanuj", ["Ten czas już minął. Podaj czas w przyszłości."])

        command = (args.get("command") or "").strip()
        if not command:
            return CommandOutput("Zaplanuj", ["Przepraszam, nie wiem co mam zaplanować."])

        # Rozwiązujemy komendę teraz, żeby błąd wyszedł od razu, a o czasie wykonania
        # nie było już potrzeby pytać LLM-a.
        module, tool_args = registry.get_router().resolve(command)
        if module is None:
            log.warning(f"[SCHEDULE] could not resolve command: {command!r}")
            return CommandOutput("Zaplanuj", [f"Przepraszam, nie potrafię zaplanować polecenia: {command}."])

        get_scheduler().add_job(
            fire_action,
            "date",
            run_date=dt,
            args=[module.tool_name, tool_args, command],
            name=command,
            misfire_grace_time=60,
        )
        log.info(f"[SCHEDULE] {module.tool_name}({tool_args}) at {dt.isoformat()}: {command!r}")
        phrase = f"Dobrze, {format_reminder_time(dt)} wykonam polecenie: {command}."
        return CommandOutput("Zaplanuj", [phrase], extra={"end": True})
