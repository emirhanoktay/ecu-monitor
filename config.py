"""Central configuration. Values come from environment variables / a .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


# --- MQTT ---
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = _int("MQTT_PORT", 1883)
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "vehicle/ecu1/telemetry")
MQTT_CONTROL_TOPIC = os.getenv("MQTT_CONTROL_TOPIC", "vehicle/ecu1/control")  # dashboard -> simulator commands

# --- Database (relative paths are resolved against the project folder) ---
_db = Path(os.getenv("DB_PATH", "ecu_data.db"))
DB_PATH = str(_db if _db.is_absolute() else BASE_DIR / _db)

# --- Fault thresholds ---
COOLANT_MAX_C = _float("COOLANT_MAX_C", 110.0)
BATTERY_MIN_V = _float("BATTERY_MIN_V", 11.5)

# --- E-mail ---
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = _int("SMTP_PORT", 587)
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
ALERT_TO = os.getenv("ALERT_TO", "").strip()
EMAIL_DRY_RUN = _bool("EMAIL_DRY_RUN", True)
