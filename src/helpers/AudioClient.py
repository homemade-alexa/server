import logging

import requests

from config import AUDIO_SERVER_URL

logger = logging.getLogger(__name__)


class AudioClient:
    @staticmethod
    def send(filename: str) -> None:
        if not AUDIO_SERVER_URL:
            logger.warning("[AudioClient] audio_server.url not configured, skipping")
            return
        url = f"{AUDIO_SERVER_URL}/api/play"
        try:
            logger.info(f"[AudioClient] sending {filename} to {url}")
            with open(filename, "rb") as f:
                requests.post(url, data=f, timeout=10)
        except Exception as e:
            logger.exception(f"[AudioClient] error: {e}")
