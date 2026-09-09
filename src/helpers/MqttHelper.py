import random
from paho.mqtt import client as mqtt
import logging

from config import MQTT_HOST, MQTT_PORT

logger = logging.getLogger(__name__)


class MqttHelper:
    mqtt: mqtt.Client

    def __init__(self):
        self.mqtt = mqtt.Client(f'intent-detector-{random.randint(0, 1000)}')

    def publish(self, topic: str, msg: str):
        logger.debug(f'Publishing {msg} on topic {topic}')
        self.mqtt.connect(MQTT_HOST, MQTT_PORT)
        self.mqtt.publish(topic, msg)
