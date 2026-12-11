"""Detection backend: MQTT -> validate -> SQLite -> rules -> e-mail alert."""
import json
import logging
import math
import sys
from datetime import datetime

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

import alerts
import config
import db
import rules

log = logging.getLogger("backend")

REQUIRED_NUMERIC = ("rpm", "coolant_temp_c", "speed_kmh", "battery_v")


class InvalidReading(ValueError):
    pass


def parse_reading(payload: bytes | str) -> dict:
    """Validate one MQTT payload and return a clean reading dict, or raise InvalidReading."""
    try:
        data = json.loads(payload)
    except (ValueError, UnicodeDecodeError) as exc:
        raise InvalidReading(f"not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InvalidReading("JSON root is not an object")

    vehicle_id, ts = data.get("vehicle_id"), data.get("ts")
    if not isinstance(vehicle_id, str) or not vehicle_id:
        raise InvalidReading("missing or invalid 'vehicle_id'")
    if not isinstance(ts, str):
        raise InvalidReading("missing or invalid 'ts'")
    try:
        datetime.fromisoformat(ts)
    except ValueError as exc:
        raise InvalidReading(f"'ts' is not ISO 8601: {ts!r}") from exc

    clean = {"vehicle_id": vehicle_id, "ts": ts}
    for key in REQUIRED_NUMERIC:
        v = data.get(key)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise InvalidReading(f"missing or invalid '{key}': {v!r}")
        clean[key] = v
    clean["rpm"] = int(clean["rpm"])
    return clean


class FaultTracker:
    """Tracks which faults are active so each fault event is stored and e-mailed exactly once.

    - a fault seen for the first time   -> new row in `faults` + one e-mail
    - a fault that is still present     -> nothing (no new row, no e-mail)
    - a fault that is no longer present -> cleared_at is filled in
    - the same fault appearing again    -> counts as a new event
    Active faults are loaded from the database on start-up, so a backend restart
    does not repeat e-mails.
    """

    def __init__(self, conn, send_alert):
        self.conn = conn
        self.send_alert = send_alert  # callable(fault, vehicle_id, ts) -> bool
        self.active: dict[tuple[str, str], int] = {
            (row["vehicle_id"], row["name"]): row["id"] for row in db.get_active_faults(conn)
        }

    def update(self, reading: dict, faults: list) -> list[tuple[str, object]]:
        """Apply one reading's faults. Returns events: ("opened"|"active"|"cleared", fault_or_code)."""
        vid, ts = reading["vehicle_id"], reading["ts"]
        events: list[tuple[str, object]] = []
        present = {f.name: f for f in faults}

        for code, fault in present.items():
            key = (vid, code)
            if key in self.active:
                events.append(("active", fault))
                continue
            fault_id = db.open_fault(self.conn, vid, fault, ts)
            self.active[key] = fault_id
            if self.send_alert(fault, vid, ts):
                db.mark_email_sent(self.conn, fault_id)
            events.append(("opened", fault))

        for key in [k for k in self.active if k[0] == vid and k[1] not in present]:
            db.clear_fault(self.conn, self.active.pop(key), ts)
            events.append(("cleared", key[1]))  # key[1] is the fault name

        return events


def handle_payload(payload: bytes | str, conn, tracker: FaultTracker) -> None:
    """Process one MQTT message. Never raises for bad input."""
    try:
        reading = parse_reading(payload)
    except InvalidReading as exc:
        log.warning("Skipping malformed message: %s", exc)
        return

    db.insert_reading(conn, reading)
    faults = rules.check_reading(reading)
    events = tracker.update(reading, faults)

    if not faults and not events:
        log.info(
            "[OK] %s rpm=%d coolant=%.1fC speed=%.1fkm/h battery=%.2fV",
            reading["vehicle_id"], reading["rpm"], reading["coolant_temp_c"],
            reading["speed_kmh"], reading["battery_v"],
        )
    for kind, item in events:
        if kind == "cleared":
            log.info("[CLEARED] %s back to normal (%s)", item, reading["vehicle_id"])
        else:
            tag = "NEW, alert sent" if kind == "opened" else "still active"
            log.warning(
                "[FAULT] %s %s | value=%s threshold=%s severity=%s (%s)",
                item.code or "—", item.name, item.value, item.threshold, item.severity, tag,
            )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    conn = db.connect()
    tracker = FaultTracker(conn, alerts.send_fault_email)
    if tracker.active:
        log.info("Loaded %d active fault(s) from the database", len(tracker.active))

    client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="ecu-backend")

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT connection refused: %s", reason_code)
            return
        log.info("Connected to MQTT %s:%s, subscribing to %s", config.MQTT_HOST, config.MQTT_PORT, config.MQTT_TOPIC)
        client.subscribe(config.MQTT_TOPIC)  # re-subscribes after every reconnect

    def on_disconnect(client, userdata, flags, reason_code, properties):
        log.warning("Disconnected from MQTT (%s). Reconnecting automatically...", reason_code)

    def on_message(client, userdata, msg):
        try:
            handle_payload(msg.payload, conn, tracker)
        except Exception:  # noqa: BLE001 - one bad message must never kill the backend
            log.exception("Unexpected error while processing a message")

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=15)

    try:
        client.connect_async(config.MQTT_HOST, config.MQTT_PORT)
        client.loop_forever(retry_first_connection=True)
    except KeyboardInterrupt:
        log.info("Stopping backend")
    finally:
        client.disconnect()
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
