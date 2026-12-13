from dataclasses import dataclass

from helpers.MqttHelper import MqttHelper


@dataclass(frozen=True)
class Lamp:
    device: str     # Tasmota MQTT topic (%topic%)
    name: str       # spoken name, as the subject of a sentence
    plural: bool    # grammatical number of the name ("jest" / "są")

    @property
    def cmnd_topic(self) -> str:
        return f'cmnd/{self.device}/Power'

    @property
    def stat_topic(self) -> str:
        return f'stat/{self.device}/POWER'


GWIAZDKA = Lamp('tasmota_F7C369', 'gwiazdka', False)          # 192.168.1.139, star lamp in the living room window
BALKON = Lamp('tasmota_645FD6', 'lampki na balkonie', True)   # 192.168.1.126, balcony and garden lights

ALL_LAMPS = [GWIAZDKA, BALKON]


def set_power(lamps: list[Lamp], on: bool) -> None:
    mqtt = MqttHelper()
    for lamp in lamps:
        mqtt.publish(lamp.cmnd_topic, 'ON' if on else 'OFF')


def get_power(lamps: list[Lamp], timeout: float = 2.0) -> dict[Lamp, bool | None]:
    """Ask Tasmota for the power state; None when a lamp did not answer in time."""
    replies = MqttHelper().request({lamp.cmnd_topic: lamp.stat_topic for lamp in lamps}, timeout)
    states = {}
    for lamp in lamps:
        reply = replies.get(lamp.stat_topic)
        states[lamp] = None if reply is None else reply.upper() == 'ON'
    return states
