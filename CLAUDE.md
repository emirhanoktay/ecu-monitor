# CLAUDE.md

## Purpose
COM469 (IoT) school project: **Software-Based IoT ECU Monitoring and Fault Alert System**.
There is no real hardware: the ECU is a Python simulator. Everything runs on one laptop.

## Architecture (do not deviate)
ECU Simulator -> MQTT Broker (Mosquitto, localhost:1883) -> Python Detection Backend -> SQLite -> Streamlit Dashboard
The backend also sends the e-mail alert. The dashboard only reads from SQLite.

## Files
- `simulator.py` - publishes telemetry JSON every 1 s to `vehicle/ecu1/telemetry`; subscribes to `vehicle/ecu1/control` (scenario / manual commands); default is live mode (normal); `--scenario normal|overheat|low_battery|all`, `--loop`, `--duration`, `--interval` still work
- `rules.py` - pure `check_reading(reading) -> list[Fault]` (Engine Overheating, code P0217, coolant > 110, critical; Low Battery Voltage, no code, battery < 11.5, warning)
- `db.py` - SQLite schema (`readings`, `faults`) and queries
- `backend.py` - MQTT subscriber, message validation, `FaultTracker` (fault state / one-email logic), auto-reconnect
- `alerts.py` - SMTP (STARTTLS) e-mail; `EMAIL_DRY_RUN` prints `[EMAIL DRY-RUN]` instead
- `dashboard.py` - Streamlit UI with two tabs: Simulation (car scene, throttle, scenario buttons) and Monitoring (CSS gauges, Altair charts, fault log), plus the Simulator Control sidebar, refreshes every 2 s; read-only on SQLite, sends commands over MQTT
- `car_scene.py` - animated side-view car for the Simulation tab: pure state functions (`compute_state`, `css_vars`) + SVG/CSS/JS markup; structure never changes between refreshes so DOM nodes and animations persist
- `i18n.py` - EN/TR dictionary and `t(key)` for the dashboard UI only (`fault_name()` translates fault names for display; stored names stay English)
- `config.py` - all settings from `.env` / environment
- `tests/` - pytest: threshold boundaries, e-mail-once behaviour

## Commands
```
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
/opt/homebrew/opt/mosquitto/sbin/mosquitto      # broker (macOS/Homebrew)
python backend.py
python simulator.py                      # live mode, controlled from the dashboard
python simulator.py --scenario all --duration 120
streamlit run dashboard.py
pytest
```

## Rules
- Scope is limited to the project proposal. No extra features, no other broker/database/framework.
- An e-mail is sent exactly once per fault event (not per message, not after a backend restart). A fault that clears and returns is a new event.
- Sidebar and Simulation-tab controls share the same command functions (`cmd_scenario`, `cmd_manual`, `cmd_throttle`).
- The dashboard never writes readings or faults to SQLite; control goes Dashboard -> MQTT control topic -> simulator -> backend.
- Dashboard texts come only from `i18n.py` (default EN). E-mails, logs, DB values and docs stay English.
- `rules.py` stays pure: no MQTT, database or other I/O.
- Backend must never crash on malformed messages or SMTP errors.
- `EMAIL_DRY_RUN=true` is for development only; the final demo sends real e-mail.
- Code, comments and docs are in English. Do not run `git init` / push unless asked.
