# Demo Script

Software-Based IoT ECU Monitoring and Fault Alert System (COM469). Total time: about 6 minutes.

## Before the demo

- Start the services in this order: Mosquitto, `python backend.py`, `streamlit run dashboard.py`, `python simulator.py`.
- Open `http://localhost:8501`. The page opens in English on the **Simulation** tab.
- For **real e-mail**: `.env` must have `EMAIL_DRY_RUN=false` and valid SMTP settings, and the recipient mailbox must be open in another window so the audience can see the messages arrive. With `EMAIL_DRY_RUN=true` the backend only prints `[EMAIL DRY-RUN]` in its console.
- Delete `ecu_data.db*` first so the Fault Log starts empty.

## Steps

### 1. Architecture (30 s)
Say: "There is no real hardware. A Python simulator plays the ECU. It publishes telemetry over MQTT every second. The backend checks the rules, stores data in SQLite and sends the e-mail. The dashboard only reads the database."

### 2. Normal operation (Simulation tab)
Press **Normal Operation**.
See: green "All systems normal" badge, headlights on, green engine bay, wheels and scenery moving.
Say: "Everything on this screen is drawn from the latest database reading."

### 3. Engine Overheating
Press **Engine Overheating**. Wait about 10 s.
See: coolant rises, engine bay turns red, steam over the hood, red warning bubble "Engine Overheating · P0217", status band shows FAULT.
Say: "Coolant passed 110 °C. The backend raised a critical fault with code P0217 and sent one e-mail."
Show the e-mail in the mailbox (real mode).

### 4. Monitoring tab
Click **Monitoring**.
See: coolant gauge in the red zone, active alert card, Fault Log row "Engine Overheating / P0217 / CRITICAL / ACTIVE".
Say: "The same data as gauges and charts. The fault log is stored in SQLite."
Stay on the fault for 30 s. Say: "No second e-mail. One e-mail per fault event, not per message."

### 5. Clear the fault
Press **Normal Operation** in the sidebar.
See: fault gets a "Cleared at" time, status returns to NORMAL.

### 6. Low Battery Voltage
Go back to **Simulation** and press **Low Battery Voltage**.
See: headlights and tail lights darken and flicker, battery icon blinks red, bubble "Low Battery Voltage" (no code).
Open **Monitoring**: second row, code "—", severity WARNING.
Say: "This is a warning without a standard fault code. It sends its own e-mail."

### 7. Manual values and a repeated fault
Press **Normal Operation**. Open **Manual values** in the sidebar, set Coolant to 115, press **Send to ECU**.
See: P0217 appears again as a new row.
Say: "A fault that clears and comes back is a new event, so it gets a new e-mail." Press **Normal Operation** again.

### 8. Throttle
On the Simulation tab, drag **Throttle** from 0 to 80%.
See: wheels spin faster, road and city scroll faster, rpm about 2560, speed about 96 km/h.
Say: "The slider sends a manual command over MQTT. Speed is zero, the scene stops."

### 9. Language
Click **TR**. Show both tabs, then click **EN**.
Say: "Only the interface changes. Database values, e-mails and logs stay in English."

## Closing line
"The whole chain is software: simulator, MQTT, rule engine, SQLite, e-mail and a live dashboard, with real e-mail alerts sent once per fault."

## If something goes wrong
- No data / "No data" pill: check that the simulator is running.
- No e-mail: look at the backend console for `E-mail sent` or an SMTP error line.
- Wrong state: press **Normal Operation** and wait 10 s.
