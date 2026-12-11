<p align="center"><img src="docs/banner.png" alt="ECU Monitor banner" width="100%"></p>

<h1 align="center">Software-Based IoT ECU Monitoring and Fault Alert System</h1>

<p align="center">
  A software-only IoT system in which a simulated vehicle ECU streams telemetry over MQTT, a Python backend detects faults and sends one e-mail alert per fault, and a live Streamlit dashboard shows everything.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-1a1f2b?style=for-the-badge&logo=python&logoColor=4da3ff" alt="Python">
  <img src="https://img.shields.io/badge/MQTT-1a1f2b?style=for-the-badge&logo=mqtt&logoColor=4da3ff" alt="MQTT">
  <img src="https://img.shields.io/badge/Eclipse%20Mosquitto-1a1f2b?style=for-the-badge&logo=eclipsemosquitto&logoColor=4da3ff" alt="Eclipse Mosquitto">
  <img src="https://img.shields.io/badge/SQLite-1a1f2b?style=for-the-badge&logo=sqlite&logoColor=4da3ff" alt="SQLite">
  <img src="https://img.shields.io/badge/Streamlit-1a1f2b?style=for-the-badge&logo=streamlit&logoColor=4da3ff" alt="Streamlit">
  <img src="https://img.shields.io/badge/pandas-1a1f2b?style=for-the-badge&logo=pandas&logoColor=4da3ff" alt="pandas">
  <img src="https://img.shields.io/badge/pytest-1a1f2b?style=for-the-badge&logo=pytest&logoColor=4da3ff" alt="pytest">
</p>

## Features

- **Simulated ECU** publishing realistic, slightly noisy telemetry (RPM, coolant temperature, speed, battery voltage) every second
- **Live control from the dashboard**: switch the simulator between Normal, Engine Overheating and Low Battery Voltage, or send manual values, over MQTT
- **Simulation tab**: an animated 2D side-view car (SVG + CSS, no extra libraries) drawn from the latest database reading: wheels and scenery move with speed, engine vibration and exhaust smoke follow rpm, the engine bay turns green/orange/red with coolant temperature (steam above 110 °C), headlights dim and flicker as battery voltage drops, and a warning bubble appears on faults. A throttle slider and the three scenario buttons drive the simulator over MQTT
- **Monitoring tab**: gauges, 5-minute charts and the fault log
- **Language toggle (EN/TR)** in the dashboard sidebar. English is the default on every page load; Turkish changes the interface only. Database values, e-mails, logs and documentation always stay English
- **MQTT publish/subscribe** through a local Eclipse Mosquitto broker, with automatic reconnect
- **Threshold-based fault detection** for engine overheating and low battery voltage
- **One e-mail per fault event**: no repeats while a fault continues, none after a backend restart
- **SQLite storage** of every reading and every fault (start, end, e-mail status)
- **Live dashboard** refreshing every 2 seconds: vehicle status, MQTT connection and data-age indicators, four animated gauges, active alert cards, 5-minute charts with threshold lines and a fault log

## Screenshots

<p align="center">
  <img src="docs/screenshots/simulation-normal.png" alt="Simulation tab, normal" width="800"><br>
  <em>Simulation tab, normal operation: headlights on, green engine bay, "All systems normal" badge. Sensor labels are tied to their car parts with dashed lines.</em>
</p>

<p align="center">
  <img src="docs/screenshots/simulation-overheat.png" alt="Simulation tab, engine overheating" width="800"><br>
  <em>Engine Overheating: red engine bay and thermometer, steam over the hood, warning bubble (P0217), red edge glow and the red coolant label.</em>
</p>

<p align="center">
  <img src="docs/screenshots/simulation-low-battery.png" alt="Simulation tab, low battery" width="800"><br>
  <em>Low Battery Voltage: the headlights and tail lights go dark and flicker, the battery icon blinks red; the fault has no code.</em>
</p>

<p align="center"><sub>Monitoring tab:</sub></p>

<p align="center">
  <img src="docs/screenshots/normal.png" alt="Dashboard in normal operation" width="800"><br>
  <em>Normal operation: status NORMAL, gauges green, MQTT connected, data age shown.</em>
</p>

<p align="center">
  <img src="docs/screenshots/overheat.png" alt="Engine overheating fault" width="800"><br>
  <em>Engine Overheating (P0217): red status band, pulsing red coolant gauge, active alert card and the coolant line above the 110 °C threshold.</em>
</p>

<p align="center">
  <img src="docs/screenshots/low-battery.png" alt="Low battery voltage fault" width="800"><br>
  <em>Low Battery Voltage: a warning-level fault without a diagnostic code (shown as —); the battery gauge is in the red zone below 11.5 V.</em>
</p>

<p align="center">
  <img src="docs/screenshots/control-panel.png" alt="Simulator Control sidebar" width="800"><br>
  <em>Simulator Control: three scenario buttons and a Manual values panel with sliders and threshold hints.</em>
</p>

<p align="center">
  <img src="docs/screenshots/fault-log.png" alt="Fault log" width="800"><br>
  <em>Fault Log: every fault with severity badge, detection and clear times, and e-mail status.</em>
</p>

<p align="center">
  <img src="docs/screenshots/dashboard-tr.png" alt="Dashboard in Turkish" width="800"><br>
  <em>Language toggle (EN/TR): the same dashboard in Turkish, including translated fault names. The stored fault names and e-mails remain English.</em>
</p>

## How It Works

```mermaid
flowchart LR
    SIM[ECU Simulator<br/>simulator.py] -->|MQTT JSON<br/>vehicle/ecu1/telemetry| MQ[(Mosquitto<br/>localhost:1883)]
    MQ --> BE[Detection Backend<br/>backend.py + rules.py]
    BE --> DB[(SQLite<br/>ecu_data.db)]
    BE --> MAIL[E-mail Alert<br/>alerts.py]
    DB --> DASH[Streamlit Dashboard<br/>dashboard.py]
```

### Fault rules

| Scenario | Fault name | Code | Rule (threshold) | Severity |
|---|---|---|---|---|
| Engine Overheating | Engine Overheating | `P0217` | coolant temperature > 110 °C | critical |
| Low Battery Voltage | Low Battery Voltage | none (shown as —) | battery voltage < 11.5 V | warning |

Thresholds live in `config.py` and can be overridden in `.env`.

### Control flow

The dashboard never writes to the database. Simulator commands travel over MQTT, and the normal pipeline does the rest:

`Dashboard → MQTT vehicle/ecu1/control → Simulator → MQTT vehicle/ecu1/telemetry → Backend → SQLite + e-mail → Dashboard`

Commands are JSON: `{"mode": "scenario", "name": "normal" | "overheat" | "low_battery"}` or `{"mode": "manual", "rpm": …, "coolant_temp_c": …, "speed_kmh": …, "battery_v": …}`. Overheating and low battery ramp over about 10 seconds; returning to normal is smooth. Manual values are published every second with ±0.3 noise, and fields that are not sent keep their last value. Malformed commands are ignored.

### Fault lifecycle and the single e-mail

For every incoming reading the backend validates the JSON (malformed messages are logged and skipped), stores the reading and runs the rules. A small state tracker then decides:

1. **Fault appears** → a new row is opened in the `faults` table and **one** e-mail is sent.
2. **Fault continues** → nothing happens: no new row, no repeated e-mail.
3. **Value returns to normal** → `cleared_at` is filled in.
4. **Same fault appears again** → it counts as a new event (new row, new e-mail).

Active faults are reloaded from the database when the backend starts, so a restart never repeats an e-mail. SMTP errors are logged and never crash the backend.

## Getting Started

Requirements: Python 3.10+ and Eclipse Mosquitto (Streamlit 1.68 or newer is installed from `requirements.txt`).

### Install

```bash
# Mosquitto
brew install mosquitto                    # Windows: winget install EclipseMosquitto.Mosquitto

# Python environment
python3 -m venv .venv
source .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Configuration
cp .env.example .env
```

### Run

Start the pieces in this order. Activate `.venv` in each terminal.

| Step | Command | Purpose |
|---|---|---|
| 1. Broker | `/opt/homebrew/opt/mosquitto/sbin/mosquitto` (macOS/Homebrew; `mosquitto` on Windows) | Local MQTT broker on `localhost:1883` |
| 2. Backend | `python backend.py` | Subscribes, detects faults, stores data, sends alerts |
| 3. Simulator | `python simulator.py` | Publishes telemetry; starts in normal mode and waits for commands from the dashboard |
| 4. Dashboard | `streamlit run dashboard.py` | Opens at http://localhost:8501 |

Simulator arguments:

| Argument | Values | Default |
|---|---|---|
| `--scenario` | `normal`, `overheat`, `low_battery`, `all`: fixed timeline (overheat/low battery after 20 s of normal, `all` runs both in turn) | none: live mode, controlled from the dashboard |
| `--duration` | seconds to run | runs forever |
| `--interval` | seconds between messages | `1` |
| `--loop` | repeat the `all` scenario forever (only with `--scenario all`) | off |

Example: `python simulator.py --scenario all --duration 120`. The Simulator Control sidebar in the dashboard works whenever the simulator is running without `--scenario`, and also overrides a running timeline. Run the tests with `pytest`.

### Real e-mail alerts (Gmail App Password)

1. Turn on 2-Step Verification for the Google account.
2. Create an App Password at <https://myaccount.google.com/apppasswords>.
3. Edit `.env`:

   ```
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your.address@gmail.com
   SMTP_PASSWORD=<16-character app password>
   ALERT_TO=recipient@example.com
   EMAIL_DRY_RUN=false
   ```
   Google shows the App Password in groups of four letters; enter it without spaces.
4. Restart the backend.

With `EMAIL_DRY_RUN=true` (the default) or empty SMTP settings, nothing is sent. The e-mail is printed to the console as `[EMAIL DRY-RUN]` instead. This is meant for development only.

## Scope

Out of scope for this project:

- Real ECU or CAN bus hardware
- Testing on a real vehicle
- Controlling the vehicle (the system only monitors and alerts)

Built for COM469 – Internet of Things (IoT) Principles.

## Contact

<p align="center">
  <a href="https://github.com/emirhanoktay"><img src="https://img.shields.io/badge/GitHub-1a1f2b?style=for-the-badge&logo=github&logoColor=4da3ff" alt="GitHub"></a>
  <a href="https://www.linkedin.com/in/emirhanoktay"><img src="https://img.shields.io/badge/LinkedIn-1a1f2b?style=for-the-badge&logo=linkedin&logoColor=4da3ff" alt="LinkedIn"></a>
  <a href="mailto:emirhanoktayy1@gmail.com"><img src="https://img.shields.io/badge/Email-1a1f2b?style=for-the-badge&logo=gmail&logoColor=4da3ff" alt="Email"></a>
</p>
