import json
import logging
import time
from datetime import datetime

import requests

from command.IntentModule import IntentModule

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Jesteś asystentką głosową o imieniu Aleksa rozmawiającą z użytkownikiem za pomocą mowy. "
    "Masz do dyspozycji zestaw narzędzi. "
    "Jeśli wypowiedź użytkownika pasuje do jednego z nich — wywołaj odpowiednie narzędzie. "
    "Jeśli żadne narzędzie nie pasuje — odpowiedz krótko i uprzejmie jako asystentka. "
    "Jeśli użytkownik chce, żeby akcja została wykonana w przyszłości (podaje godzinę lub za ile), "
    "użyj narzędzia zaplanuj zamiast wykonywać akcję od razu. "
    "Nie stosuj emotikon. Odpowiadaj zwięźle."
)

RESOLVE_PROMPT = (
    "Zamień polecenie użytkownika na wywołanie jednego z narzędzi. "
    "Polecenie zostanie wykonane później, więc pomiń wszelkie wskazania czasu. "
    "Jeśli żadne narzędzie nie pasuje, odpowiedz jednym słowem: brak."
)

_MAX_HISTORY_EXCHANGES = 10


class LLMRouter:
    def __init__(self, modules: list[IntentModule], api_key: str, model: str = "gpt-4.1",
                 session_timeout: int = 300):
        self._modules: dict[str, IntentModule] = {
            m.tool_name: m for m in modules if m.tool_schema is not None
        }
        self._tools = [
            {"type": "function", "function": m.tool_schema}
            for m in modules if m.tool_schema is not None
        ]
        self._schedulable_tools = [
            t for t in self._tools if self._modules[t["function"]["name"]].schedulable
        ]
        self._api_key = api_key
        self._model = model
        self._history: list[dict] = []
        self._last_activity: float = 0.0
        self._session_timeout = session_timeout
        log.info(f"[LLMRouter] loaded tools: {list(self._modules.keys())}")

    def reset_history(self) -> None:
        self._history.clear()
        log.info("[LLMRouter] conversation history cleared")

    def route(self, phrase: str) -> tuple[IntentModule | None, dict]:
        now = time.monotonic()
        if self._history and self._session_timeout > 0:
            elapsed = now - self._last_activity
            if elapsed > self._session_timeout:
                log.info(f"[LLMRouter] session timeout after {elapsed:.0f}s — history cleared")
                self._history.clear()
        self._last_activity = now

        user_msg = {"role": "user", "content": phrase}
        messages = [{"role": "system", "content": self._system(SYSTEM_PROMPT)}] + self._history + [user_msg]
        choice = self._complete(messages, self._tools)

        module, args = self._tool_call(choice)
        if module:
            return module, args

        content = choice.get("content", "")
        log.info(f"[LLMRouter] chat response: {content!r}")

        self.remember(phrase, content)
        return None, {"text": content}

    def resolve(self, phrase: str) -> tuple[IntentModule | None, dict]:
        """Map a command to a schedulable tool call, without history and without remembering it."""
        if not self._schedulable_tools:
            return None, {}
        messages = [
            {"role": "system", "content": self._system(RESOLVE_PROMPT)},
            {"role": "user", "content": phrase},
        ]
        module, args = self._tool_call(self._complete(messages, self._schedulable_tools))
        if module and not module.schedulable:
            log.warning(f"[LLMRouter] resolve returned non-schedulable tool: {module.tool_name}")
            return None, {}
        return module, args

    @staticmethod
    def _system(prompt: str) -> str:
        return f"Aktualna data i godzina: {datetime.now().strftime('%Y-%m-%d %H:%M')}.\n{prompt}"

    def _complete(self, messages: list[dict], tools: list[dict]) -> dict:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self._model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
        }
        res = requests.post(
            "https://api.openai.com/v1/chat/completions",
            json=body,
            headers=headers,
        ).json()

        if 'error' in res:
            log.error(res)

        return res["choices"][0]["message"]

    def _tool_call(self, choice: dict) -> tuple[IntentModule | None, dict]:
        if not choice.get("tool_calls"):
            return None, {}
        tool_call = choice["tool_calls"][0]
        name = tool_call["function"]["name"]
        args = json.loads(tool_call["function"]["arguments"])
        log.info(f"[LLMRouter] tool call → {name}({args})")
        module = self._modules.get(name)
        if not module:
            log.warning(f"[LLMRouter] unknown tool: {name}")
            return None, {}
        return module, args

    def remember(self, phrase: str, response: str) -> None:
        """Add one exchange to the conversation history, e.g. a module's question to the user."""
        self._history.append({"role": "user", "content": phrase})
        self._history.append({"role": "assistant", "content": response})
        if len(self._history) > _MAX_HISTORY_EXCHANGES * 2:
            self._history = self._history[-_MAX_HISTORY_EXCHANGES * 2:]
