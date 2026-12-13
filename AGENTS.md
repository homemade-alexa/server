# alexa_server

Python FastAPI server for the alexa project — receives audio for STT, manages OTA updates, communicates via WebSocket.

## Technology
FastAPI + uvicorn, Python 3.10+. Configuration via `config.toml`.

## Project Structure
```
src/
├── api/
│   ├── __init__.py      # FastAPI app, CORS, startup/shutdown
│   ├── common.py        # Config, shared state, WS/audio handlers, ingest
│   ├── public.py        # Public endpoints (STT, WebSocket, login)
│   └── internal.py      # Internal endpoints (STT, OTA, display, chat, status)
├── command/
│   ├── Interpreter.py   # Main interpreter — routes to modules, generates TTS
│   ├── LLMRouter.py     # OpenAI function calling — routing to intent modules
│   ├── IntentModule.py  # Base class for all modules
│   └── modules/         # Individual intent modules
├── helpers/             # External utilities
│   ├── AudioClient.py   # Sending audio to the playing server
│   ├── SpeechToText.py  # Azure Cognitive Services STT
│   ├── TTSHelper.py     # Azure Neural TTS (ZofiaNeural)
│   ├── VoiceHelper.py   # TTS via MQTT (hermes/tts/say)
│   ├── MqttHelper.py    # MQTT publish (Tasmota/ESPHome)
│   ├── WeatherHelper.py # OpenWeatherMap API
│   ├── DeviceRegistry.py # Registry of connected WebSocket devices
│   ├── ReminderScheduler.py # APScheduler + SQLAlchemy — reminders
│   ├── Auth.py          # JWT + bcrypt auth
│   ├── WavHelper.py     # WAV metadata (duration)
│   ├── WavSaver.py      # Save PCM to WAV
│   ├── PartialMatcher.py # Fuzzy string matching
│   ├── Translator.py    # Translation
│   ├── NinjaApi.py      # Integration with Ninja API
│   └── config.toml      # Configuration
├── main.py              # CLI interpreter tester
└── server.py            # Uvicorn runner
```

## Endpoints
- `WS /ws/public` — Public WebSocket (requires JWT token)
- `WS /ws/internal` — Internal WebSocket (no auth)
- `POST /api/public/auth/login` — Login, returns JWT token
- `POST /api/public/stt` — Public STT (requires JWT), returns audio base64 synchronously
- `POST /api/internal/stt` — Internal STT (background), returns immediately `{"status":"ok"}`
- `POST /api/internal/abort` — Stops audio playback
- `POST /api/internal/listen` — Sends `{"cmd":"listen"}` to all devices
- `POST /api/internal/display` — Displays text on device
- `POST /api/internal/ota` — Triggers OTA on all devices
- `POST /api/internal/chat` — Text chat without audio
- `GET /api/internal/status` — List of devices and firmware files
- `GET /firmware/{filename}` — Serves .bin files (path traversal protection)

## Configuration (config.toml)
```toml
[server]
host = "0.0.0.0"
port = 8080
serve_url = "http://192.168.1.144:8080"  # URL accessible by ESP32 devices

[webapp]
base = "/alexa"

[firmware]
dir = "./firmware"

[audio]
log_dir = "./audio_log"
save_audio = false

[audio_server]
url = "http://YOUR_AUDIO_SERVER_IP:1234"

[mqtt]
host = "YOUR_MQTT_BROKER_IP"
port = 1883

[auth]
username = "alexa"
password_hash = ""
jwt_secret = ""
jwt_expire_days = 30

[openai]
api_key = ""
model = "gpt-4.1"
session_timeout_seconds = 300
```

## WebSocket Commands (server → device)
- `{"cmd":"listen"}` — triggers LISTEN MODE (server waits for more audio)
- `{"cmd":"idle"}` — device returns to idle state (waiting for wakeword)
- `{"cmd":"display","data":{"title":"...","text":"..."}}` — sends text to display
- `{"cmd":"ota_start","ota_url":"..."}` — triggers OTA update
- `{"cmd":"restart"}` — restarts the device

## Flow: /api/stt (internal device, asynchronous)
1. Server receives chunked PCM audio with headers (`x-audio-sample-rate`, `x-audio-bits`, `x-audio-channel`)
2. Audio is saved as WAV to `audio_log/`
3. Azure STT recognizes speech and returns text
4. Background: Interpreter → LLMRouter → IntentModule → TTS → playback via AudioClient
5. After completion: sends `{"cmd":"idle"}` or `{"cmd":"listen"}` via WebSocket to device by IP
6. Playback can be interrupted by wakeword (via WebSocket or `/api/internal/abort`)

## Flow: /api/public/stt (synchronous)
1. Receive audio, WAV, STT
2. Interpretation → TTS
3. Returns JSON with `command`, `next` (listen/idle), `audio_b64` (encoded response audio)

## Interpretation Architecture
```
User utterance → Interpreter.interpret()
  └─→ LLMRouter.route()
       └─→ OpenAI Chat Completions API (function calling)
            └─→ IntentModule.execute()
                 └─→ CommandOutput(label, response_phrase, filename?, extra?)
```

- `LLMRouter` sends system prompt (with current date/time) + conversation history + module schema to OpenAI
- OpenAI returns `tool_calls` → router selects the appropriate module and calls `execute()`
- If no `tool_calls` → chat fallback (LLM responds with text)
- `Interpreter` generates TTS from response (Azure Neural TTS, ZofiaNeural)
- Sessions have a timeout (default 300s) — history is cleared after inactivity

## Available Intent Modules
| Module | Description | MQTT |
|--------|-------------|------|
| `alexa` | Greeting/assistant responds "Tak?" | - |
| `stop` | End conversation (ok, thank you, stop) | - |
| `nowy_temat` | Reset conversation context | - |
| `godzina` | Current time | - |
| `dzien` | Current date | - |
| `pogoda` | Weather in Poznan (OpenWeatherMap) | - |
| `lampka_gwiazdka` | star lamp in the living room window on/off (Tasmota, 192.168.1.139) | `cmnd/tasmota_F7C369/Power` |
| `lampki_balkon` | balcony/garden lights on/off (Tasmota, 192.168.1.126) | `cmnd/tasmota_645FD6/Power` |
| `wszystkie_lampki` | all lamps on/off at once | both lamps (`helpers/Lamps.py`) |
| `lampki_ktore` | "włącz lampki" without a target: asks which ones, question kept in history | - |
| `stan_lampek` | is a lamp / are the lamps on? (asks Tasmota, reply on `stat/<topic>/POWER`) | `cmnd/<topic>/Power` (empty) |
| `tv` | turn TV on/off | `xis/command` |
| `simple_dialog` | Love, goodnight, greeting | - |
| `powiedz` | Repeat a specific phrase | - |
| `przypomnienie` | Set reminder (APScheduler) | - |
| `lista_przypomnien` | List scheduled reminders and actions | - |
| `usun_przypomnienie` | Remove a scheduled reminder or action | - |
| `zaplanuj` | Schedule a one-off action ("wyłącz lampki na balkonie o 22:00") | - |

## Dependencies (requirements.txt)
- `fastapi`, `uvicorn` — framework and server
- `tomli` — config.toml parsing
- `azure-cognitiveservices-speech` — STT (Azure)
- `pycsspeechtts` — TTS (Azure Neural)
- `paho-mqtt` — MQTT client
- `apscheduler` + `sqlalchemy` — reminder scheduling
- `pyjwt`, `bcrypt` — authentication

## Running
```bash
# Install dependencies
pip install -r requirements.txt

# Start the server
python src/server.py

# Alternatively via run.sh
./run.sh
```

## Testing Interpreter (CLI)
```bash
python src/main.py
```

## Security
- Public endpoints require JWT token (Bearer auth)
- Internal endpoints are unauthenticated (for trusted network)
- `/firmware/` protected against path traversal (checks if path is inside firmware directory)
- Passwords are hashed via bcrypt
- JWT secret configurable in config.toml

## Important Notes
- STT: Azure Cognitive Services, Polish language (`pl-PL`)
- TTS: Azure Neural TTS, female voice `ZofiaNeural`, region `westeurope`
- MQTT: host `192.168.1.11:1883` (`[mqtt]` w config.toml), Tasmota/ESPHome
- Audio server: `192.168.1.44:1234` (`[audio_server].url` w config.toml)
- Weather: OpenWeatherMap, location `Poznan, PL`
- Reminders: saved in `reminders.db` (SQLite)
- Wakeword: device sends `{"event":"wakeword"}` via WebSocket — stops playback
- `abort_audio()` sends request to external audio server (`/api/abort`)
- Webapp: mounted from `web/` under basePath from config.toml (default `/alexa`)

## Key Implementation Details
- **Audio ingestion**: Raw PCM bytes received via POST, saved as WAV with metadata headers
- **STT**: Azure Speech Recognition with `pl-PL` language model
- **TTS**: Azure Neural TTS using `pycsspeechtts` wrapper, outputs `/tmp/file.wav`
- **Conversation history**: Maintained in LLMRouter, capped at 10 exchanges, cleared on timeout or explicit reset
- **Device registry**: In-memory WebSocket connection tracking by IP, supports broadcast and targeted send
- **Wakeword handling**: `asyncio.Event` per device IP for non-blocking playback interruption
- **Session management**: Monotonic timer with configurable timeout, history cleared on inactivity
- **OTA**: Serves `.bin` files from `firmware/` directory, constructs URL from `serve_url` config
- **Reminders**: APScheduler with SQLAlchemy job store (SQLite), fires TTS + audio playback
- **Scheduled actions** (`zaplanuj`): the command is resolved right away by `LLMRouter.resolve()` (no history, only modules with `schedulable = True`), and the job stores `(tool_name, args, command)`. At run time `fire_action` looks the module up in `command/registry.py` and calls `execute(args)` silently, with no LLM call. To make a module schedulable, set `schedulable = True` (its `execute` must not depend on conversation context). The job's `name` is its human-readable description, shown by `lista_przypomnien` / `usun_przypomnienie`
- **Auth**: bcrypt password hashing, JWT with HS256, configurable expiration
