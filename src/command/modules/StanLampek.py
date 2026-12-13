import logging

from command.IntentModule import IntentModule, CommandOutput
from helpers.Lamps import ALL_LAMPS, BALKON, GWIAZDKA, Lamp, get_power

logger = logging.getLogger(__name__)

_TARGETS = {
    "gwiazdka": [GWIAZDKA],
    "balkon": [BALKON],
    "wszystkie": ALL_LAMPS,
}


def _describe(lamp: Lamp, on: bool | None) -> str:
    if on is None:
        if lamp.plural:
            return f'nie wiem, czy {lamp.name} są włączone, bo nie odpowiadają'
        return f'nie wiem, czy {lamp.name} jest włączona, bo nie odpowiada'
    verb = 'są' if lamp.plural else 'jest'
    state = ('włączone' if lamp.plural else 'włączona') if on else ('wyłączone' if lamp.plural else 'wyłączona')
    return f'{lamp.name} {verb} {state}'


class StanLampek(IntentModule):
    @property
    def tool_name(self) -> str:
        return "stan_lampek"

    @property
    def tool_schema(self) -> dict:
        return {
            "name": "stan_lampek",
            "description": "Użytkownik pyta, czy lampka lub lampki są włączone albo wyłączone "
                           "(np. 'czy gwiazdka jest włączona?', 'czy lampki na balkonie się świecą?', "
                           "'czy lampki są włączone?'). Nie zmienia stanu lampek.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "enum": list(_TARGETS),
                        "description": "gwiazdka — gwiazdka w salonie/oknie, balkon — lampki na balkonie/w ogródku, "
                                       "wszystkie — wszystkie lampki albo gdy nie wiadomo, o które chodzi",
                    }
                },
                "required": ["target"],
            },
        }

    def execute(self, args: dict = {}) -> CommandOutput:
        lamps = _TARGETS.get(args.get("target"), ALL_LAMPS)
        states = get_power(lamps)
        logger.info(f'[StanLampek] {[(lamp.name, on) for lamp, on in states.items()]}')

        values = set(states.values())
        if len(lamps) > 1 and len(values) == 1 and None not in values:
            phrase = 'Wszystkie lampki są włączone.' if values == {True} else 'Wszystkie lampki są wyłączone.'
        else:
            parts = [_describe(lamp, on) for lamp, on in states.items()]
            phrase = ', a '.join(parts) + '.'
            phrase = phrase[0].upper() + phrase[1:]
        return CommandOutput('Stan lampek', [phrase])
