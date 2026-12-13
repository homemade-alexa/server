import random
import threading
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

    def request(self, requests: dict[str, str], timeout: float = 2.0, payload: str = '') -> dict[str, str]:
        """Publish `payload` on each key topic and wait for the first message on its value topic.

        Returns {response_topic: payload} for the responses that arrived within `timeout`.
        """
        responses: dict[str, str] = {}
        expected = set(requests.values())
        done = threading.Event()

        def on_message(client, userdata, msg):
            if msg.topic in expected and msg.topic not in responses:
                responses[msg.topic] = msg.payload.decode(errors='replace')
                if expected <= responses.keys():
                    done.set()

        self.mqtt.on_message = on_message
        self.mqtt.connect(MQTT_HOST, MQTT_PORT)
        self.mqtt.loop_start()
        try:
            # the broker handles one client's packets in order, so subscriptions are active before the queries
            for response_topic in expected:
                self.mqtt.subscribe(response_topic)
            for request_topic in requests:
                self.mqtt.publish(request_topic, payload, qos=1).wait_for_publish(timeout)
            if not done.wait(timeout):
                logger.warning(f'MQTT request: no response on {expected - responses.keys()}')
        finally:
            self.mqtt.loop_stop()
            self.mqtt.disconnect()
        return responses
