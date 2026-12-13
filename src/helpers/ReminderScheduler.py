import logging
import os
from datetime import datetime
from pathlib import Path

from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from helpers.AudioClient import AudioClient
from helpers.TTSHelper import TTSHelper

log = logging.getLogger(__name__)

_DB_PATH = Path(__file__).parent.parent.parent / "reminders.db"

_scheduler = AsyncIOScheduler(
    jobstores={"default": SQLAlchemyJobStore(url=f"sqlite:///{_DB_PATH}")}
)


_DAY_NAMES = {
    0: "w poniedziałek",
    1: "we wtorek",
    2: "w środę",
    3: "w czwartek",
    4: "w piątek",
    5: "w sobotę",
    6: "w niedzielę",
}


def format_reminder_time(dt: datetime) -> str:
    today = datetime.now().date()
    delta = (dt.date() - today).days
    time_str = dt.strftime("%H:%M")
    if delta == 0:
        return f"o {time_str}"
    if delta == 1:
        return f"jutro o {time_str}"
    if 2 <= delta <= 6:
        return f"{_DAY_NAMES[dt.weekday()]} o {time_str}"
    if delta == 7:
        return f"za tydzień o {time_str}"
    return f"za {delta} dni o {time_str}"


def get_scheduler() -> AsyncIOScheduler:
    return _scheduler


def describe_job(job) -> str:
    """Czytelny opis zadania: jego nazwa, a dla starszych przypomnień (bez nazwy) — ich tekst."""
    if job.name and job.name not in ("fire_reminder", "fire_action"):
        return job.name
    return job.args[0] if job.args else "?"


def _say(text: str) -> None:
    filename = TTSHelper().say(text)
    try:
        AudioClient.send(filename)
    finally:
        os.remove(filename)


def fire_action(tool_name: str, args: dict, command: str) -> None:
    """Ogłasza głosowo i wykonuje zaplanowaną akcję modułu."""
    from command import registry  # import tutaj: helpers nie powinny zależeć od command przy ładowaniu

    log.info(f"[SCHEDULE] firing {tool_name}({args}) — {command!r}")
    try:
        _say(f"Wykonuję zaplanowane zadanie: {command}")
    except Exception as e:
        # Brak komunikatu nie powinien blokować samej akcji.
        log.error(f"[SCHEDULE] announcement error: {e}")
    module = registry.get_module(tool_name)
    if module is None or not module.schedulable:
        log.error(f"[SCHEDULE] module {tool_name!r} not available or not schedulable")
        return
    try:
        output = module.execute(args)
        log.info(f"[SCHEDULE] done: {output.label}")
    except Exception as e:
        log.error(f"[SCHEDULE] error: {e}")


def fire_reminder(text: str) -> None:
    log.info(f"[REMINDER] firing: {text!r}")
    try:
        _say(f"Przypominam zgodnie z życzeniem, że masz {text}")
    except Exception as e:
        log.error(f"[REMINDER] error: {e}")
