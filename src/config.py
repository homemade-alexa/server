"""Wspólny loader config.toml - jedyne miejsce czytające plik konfiguracyjny."""
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

ROOT = Path(__file__).parent.parent
CONFIG_PATH = ROOT / "config.toml"

with open(CONFIG_PATH, "rb") as f:
    _cfg = tomllib.load(f)

# [server]
HOST: str = _cfg["server"]["host"]
PORT: int = _cfg["server"]["port"]
SERVE_URL: str = _cfg["server"].get("serve_url", "").rstrip("/")

# [webapp]
WEBAPP_DIR = ROOT / "web"
WEBAPP_BASE: str = _cfg.get("webapp", {}).get("base", "/alexa")

# [firmware] / [audio] / [sounds]
FIRMWARE_DIR = Path(_cfg["firmware"]["dir"])
AUDIO_LOG_DIR = Path(_cfg["audio"]["log_dir"])
SOUNDS_DIR = Path(_cfg["sounds"]["dir"])

# [audio_server]
AUDIO_SERVER_URL: str = _cfg.get("audio_server", {}).get("url", "").rstrip("/")

# [mqtt]
_mqtt_cfg = _cfg.get("mqtt", {})
MQTT_HOST: str = _mqtt_cfg.get("host", "")
MQTT_PORT: int = int(_mqtt_cfg.get("port", 1883))

# [auth]
_auth_cfg = _cfg.get("auth", {})
AUTH_USERNAME: str = _auth_cfg.get("username", "")
AUTH_PASSWORD_HASH: str = _auth_cfg.get("password_hash", "")
AUTH_JWT_SECRET: str = _auth_cfg.get("jwt_secret", "")
AUTH_JWT_DAYS: int = int(_auth_cfg.get("jwt_expire_days", 30))

# [openai]
_openai_cfg = _cfg.get("openai", {})
OPENAI_API_KEY: str = _openai_cfg["api_key"]
OPENAI_MODEL: str = _openai_cfg.get("model", "gpt-4.1")
OPENAI_SESSION_TIMEOUT: int = int(_openai_cfg.get("session_timeout_seconds", 300))
