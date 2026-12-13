import importlib
import logging
import random
from enum import Enum

from command.IntentModule import CommandOutput
from command import registry
from command.LLMRouter import LLMRouter
from config import OPENAI_API_KEY, OPENAI_MODEL, OPENAI_SESSION_TIMEOUT
from helpers.TTSHelper import TTSHelper
from helpers.VoiceHelper import VoiceHelper

logger = logging.getLogger(__name__)

_MODULES = [
    'Alexa', 'Stop', 'NowyTemat', 'Godzina', 'Dzien',
    'Pogoda', 'LampkaGwiazdka', 'LampkiBalkon', 'WszystkieLampki', 'LampkiKtore', 'StanLampek', 'Tv',
    'SimpleDialog', 'Powiedz',
    'Przypomnienie', 'ListaPrzypomnien', 'UsunPrzypomnienie', 'Zaplanuj',
]


def _load(name: str):
    mod = importlib.import_module(f'command.modules.{name}')
    return getattr(mod, name)()

class TTS_Type(Enum):
    FILE = 1
    LOCAL = 2
    NONE = 3

class Interpreter:
    def __init__(self):
        instances = [_load(name) for name in _MODULES]
        self.router = LLMRouter(instances, OPENAI_API_KEY, OPENAI_MODEL,
                                session_timeout=OPENAI_SESSION_TIMEOUT)
        registry.register(instances, self.router)

    def interpret(self, command: str, tts_type: TTS_Type = TTS_Type.NONE) -> CommandOutput:
        command = command.rstrip('.,? ').replace(', ', ' ').lower()
        module, args = self.router.route(command)

        if module:
            logger.info(f'[Interpreter] → {module.tool_name}({args})')
            output = module.execute(args)
        else:
            logger.info('[Interpreter] → chat fallback')
            output = CommandOutput("ChatGPT", [args["text"]])

        if output.extra.get("end") or output.extra.get("reset"):
            self.router.reset_history()

        if output.response_phrase:
            phrase = random.choice(output.response_phrase)
            if tts_type == TTS_Type.LOCAL:
                VoiceHelper().say(phrase)
            elif tts_type == TTS_Type.FILE:
                output.filename = TTSHelper().say(phrase)
                logger.info(f"[TTS] got response filename {output.filename}")
            if output.extra.get("remember"):
                self.router.remember(command, phrase)

        return output
