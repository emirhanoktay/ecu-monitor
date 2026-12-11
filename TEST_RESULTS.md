# Test Results

Run on 2026-12-11 20:55:37 +03 against the live system on one laptop: Mosquitto 2.1.4, `backend.py`, `simulator.py` (live control mode), `dashboard.py` on port 8501, driven by headless Chromium (Playwright). E-mail is in dry-run mode.

**Summary: 38 PASS, 0 FAIL, 1 NOT RUN**

| ID | Test | Result |
|---|---|---|
| T1 | Normal Operation | PASS |
| T2 | Auto-refresh without flicker | PASS |
| T3 | Simulator ignores malformed control commands | PASS |
| T4 | Engine Overheating button | PASS |
| T5 | Normal Operation closes the overheating fault | PASS |
| T6 | Low Battery Voltage button | PASS |
| T7 | Manual values: coolant 115 °C | PASS |
| T8 | No repeated e-mail while the same fault persists (30 s) | PASS |
| T9 | MQTT connection indicator and recovery | PASS |
| T10 | SQLite contents | PASS |
| T11 | Fault Log table in the UI | PASS |
| T12 | Dashboard never writes to SQLite | PASS |
| T13 | LOW_VOLTAGE removed everywhere | PASS |
| T14 | Unit tests (pytest) | PASS |
| T15 | Real SMTP sending | PASS |
| T16 | Language: page opens in English by default | PASS |
| T17 | Language: TR button translates the whole UI | PASS |
| T18 | Language choice survives the 2-second auto-refresh | PASS |
| T19 | Manual slider values and expander survive a language switch | PASS |
| T20 | Engine Overheating button works in TR mode; DB keeps English names | PASS |
| T21 | E-mail and logs stay English | PASS |
| T22 | Language switching does not disturb MQTT or the simulator | PASS |
| T23 | Fault Log shows translated names for history | PASS |
| T24 | A new browser session opens in English again | PASS |
| T25 | No hard-coded UI text in dashboard.py | PASS |
| T26 | i18n unit tests (pytest) | PASS |
| T27 | Full unit test suite after the i18n change | PASS |
| T28 | Simulation tab: default tab and normal scene | PASS |
| T29 | Engine Overheating from the Simulation tab | PASS |
| T30 | Normal Operation from the Simulation tab clears the scene | PASS |
| T31 | Low Battery Voltage from the Simulation tab | PASS |
| T32 | Headlights dim slightly between 11.5 V and 12.0 V (no fault) | PASS |
| T33 | Throttle 0 → 80 % changes wheel rotation and road scroll (computed values) | PASS |
| T34 | Scene DOM and animations survive the 2-second refresh | PASS |
| T35 | Simulation tab in Turkish | PASS |
| T36 | Simulation commands go through MQTT only (no DB writes from the dashboard) | PASS |
| T37 | Unit tests for the new logic (throttle conversion, car state, i18n) | PASS |
| T38 | Full unit test suite | PASS |
| T39 | Animation smoothness as seen by a person | NOT RUN |

## T1 – Normal Operation

- **Date:** 2026-12-11 20:53:37 +03
- **Steps:** Click [Normal Operation]; wait 5 s; read status band, gauges, fault table and DB.
- **Expected:** Toast confirms the command; band shows 'Vehicle status: NORMAL'; no fault rows in SQLite; no e-mail.
- **Actual:** toast=True; band NORMAL=True; gauges=4; red gauges=0; fault rows=0; e-mails=0
- **Result:** PASS

## T2 – Auto-refresh without flicker

- **Date:** 2026-12-11 20:53:42 +03
- **Steps:** Mark the RPM needle DOM node, wait 6 s (3 fragment refreshes), compare node identity, gauge text, needle transform.
- **Expected:** Gauge value changes (data refreshed) while the same DOM node is kept (so CSS transitions animate, no re-create flicker).
- **Actual:** same DOM node kept=True; RPM text '2896rpm' -> '2180rpm'; needle rotate(-24.8deg) -> rotate(-40.9deg); transition-duration=1.4s
- **Result:** PASS

## T3 – Simulator ignores malformed control commands

- **Date:** 2026-12-11 20:53:49 +03
- **Steps:** Publish invalid payloads to vehicle/ecu1/control (garbage, unknown scenario, wrong types) with a separate MQTT client.
- **Expected:** Simulator logs 'ignored invalid command' for each, keeps running and keeps publishing telemetry.
- **Actual:** ignored lines=4/4; simulator alive=True; new readings during test=5
- **Result:** PASS

## T4 – Engine Overheating button

- **Date:** 2026-12-11 20:53:54 +03
- **Steps:** Click [Engine Overheating]; wait for the fault; observe UI; wait 12 more s.
- **Expected:** Band 'Vehicle status: FAULT', P0217 row (critical, code P0217) in SQLite, red coolant gauge, active-alert card, exactly one [EMAIL DRY-RUN] with the right subject.
- **Actual:** toast=True; row={'id': 1, 'name': 'Engine Overheating', 'code': 'P0217', 'severity': 'critical', 'value': 113.0, 'threshold': 110.0, 'email_sent': 1}; band FAULT=True; red gauges=1; alert cards=1; e-mails=['[ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)']
- **Result:** PASS

## T5 – Normal Operation closes the overheating fault

- **Date:** 2026-12-11 20:54:14 +03
- **Steps:** Click [Normal Operation]; wait for cleared_at; read the band.
- **Expected:** P0217 row gets cleared_at; band returns to NORMAL; no additional e-mail (still 1).
- **Actual:** cleared_at=2026-12-11T17:54:17.833+00:00; band NORMAL=True; e-mails total=1
- **Result:** PASS

## T6 – Low Battery Voltage button

- **Date:** 2026-12-11 20:54:22 +03
- **Steps:** Click [Low Battery Voltage]; wait for the fault; observe UI.
- **Expected:** Row 'Low Battery Voltage' (warning) with code NULL in SQLite; '—' shown as code in the UI and e-mail; exactly one more e-mail with subject '[ECU ALERT][WARNING] Low Battery Voltage (ecu1)'.
- **Actual:** toast=True; row={'id': 2, 'name': 'Low Battery Voltage', 'code': None, 'severity': 'warning', 'value': 11.35, 'threshold': 11.5, 'email_sent': 1}; UI shows 'Code: —'=True; e-mails=['[ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)', '[ECU ALERT][WARNING] Low Battery Voltage (ecu1)']
- **Result:** PASS

## T7 – Manual values: coolant 115 °C

- **Date:** 2026-12-11 20:54:41 +03
- **Steps:** Click [Normal Operation] and wait for the battery fault to clear; open 'Manual values'; set Coolant slider to 115 (keyboard); click [Send to ECU].
- **Expected:** Slider reads 115; a second P0217 event is opened (new row); published coolant stays within 115 ± 0.3; third e-mail sent.
- **Actual:** slider=115; toast=True; P0217 rows=2 (2nd active=True); last 5 coolant=[115.1, 114.9, 115.1, 115.1, 115.0]; e-mails total=3
- **Result:** PASS

## T8 – No repeated e-mail while the same fault persists (30 s)

- **Date:** 2026-12-11 20:54:52 +03
- **Steps:** With the manual P0217 active, wait 30 s; count e-mails, fault rows and new readings.
- **Expected:** E-mail count unchanged (3), still 2 P0217 rows, readings keep arriving.
- **Actual:** e-mails 3 -> 3; fault rows 3 -> 3; new readings in 30 s = 29
- **Result:** PASS

## T9 – MQTT connection indicator and recovery

- **Date:** 2026-12-11 20:55:22 +03
- **Steps:** Stop Mosquitto; wait for the dashboard to react; start Mosquitto; wait for reconnect; click [Normal Operation] to prove the control topic is subscribed again.
- **Expected:** 'MQTT: Disconnected' (red dot) and an orange 'No data' warning appear; after restart 'MQTT: Connected' returns and 'Last data: Ns ago' resumes; the control command works and closes the fault.
- **Actual:** Disconnected shown=True; red dot=1; orange No-data pill=1; Connected again=True; data resumed=True; control works after reconnect (fault cleared)=True
- **Result:** PASS

## T10 – SQLite contents

- **Date:** 2026-12-11 20:55:37 +03
- **Steps:** Query readings and faults; inspect schema.
- **Expected:** readings has all 4 telemetry fields with sane types; faults has name/code(NULL allowed)/severity/value/threshold/started_at/cleared_at/email_sent; correct values per fault; no 'description' column.
- **Actual:** readings rows=120; latest={'id': 120, 'vehicle_id': 'ecu1', 'ts': '2026-12-11T17:55:37.405+00:00', 'rpm': 2769, 'coolant_temp_c': 91.6, 'speed_kmh': 107.8, 'battery_v': 13.94}; faults columns=['id', 'vehicle_id', 'name', 'code', 'severity', 'value', 'threshold', 'started_at', 'cleared_at', 'email_sent']; faults: #1 Engine Overheating code=P0217 sev=critical value=113.0 cleared=yes email_sent=1; #2 Low Battery Voltage code=None sev=warning value=11.35 cleared=yes email_sent=1; #3 Engine Overheating code=P0217 sev=critical value=115.3 cleared=yes email_sent=1
- **Result:** PASS

## T11 – Fault Log table in the UI

- **Date:** 2026-12-11 20:55:37 +03
- **Steps:** Read the rendered Fault Log after all scenarios.
- **Expected:** Header has Fault ID, Fault name, Code, Severity, Value, Detected at, Cleared at, Email sent; code '—' for the no-code fault; severity badges present.
- **Actual:** header ok=True; CRITICAL badge=True; WARNING badge=True; dash for no code=True
- **Result:** PASS

## T12 – Dashboard never writes to SQLite

- **Date:** 2026-12-11 20:55:37 +03
- **Steps:** Static scan of dashboard.py for any write call/SQL.
- **Expected:** No INSERT/UPDATE/DELETE, no db write helpers (insert_reading, open_fault, clear_fault, mark_email_sent).
- **Actual:** write-related matches in dashboard.py: none
- **Result:** PASS

## T13 – LOW_VOLTAGE removed everywhere

- **Date:** 2026-12-11 20:55:37 +03
- **Steps:** grep the project (excluding .venv and this report) and the database.
- **Expected:** No occurrence of LOW_VOLTAGE.
- **Actual:** files containing it: none; DB rows: 0
- **Result:** PASS

## T14 – Unit tests (pytest)

- **Date:** 2026-12-11 20:55:37 +03
- **Steps:** Run pytest in the project folder.
- **Expected:** All tests pass.
- **Actual:** 55 passed in 0.12s
- **Result:** PASS

## T15 – Real SMTP sending

- **Date:** 2026-12-11 21:06–21:08 +03
- **Steps:** With `EMAIL_DRY_RUN=false` and Gmail SMTP settings (smtp.gmail.com:587, STARTTLS, App Password) the live system was started on a clean database. `overheat` was sent over the MQTT control topic; the fault was left active for 30 s; then `normal` and `low_battery` were sent.
- **Expected:** One real e-mail per fault event: 1 for Engine Overheating, none while it persists, 1 more for Low Battery Voltage (2 in total). No SMTP error.
- **Actual:** Backend logged `E-mail sent: [ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)` for the first fault. 30 s later (fault still active) the count was still 1 and the faults table still had 1 row. After `normal` (fault cleared) and `low_battery`, it logged `E-mail sent: [ECU ALERT][WARNING] Low Battery Voltage (ecu1)`. Total: **2 e-mails sent**, no SMTP errors, both faults stored with `email_sent = 1`. The SMTP server accepted both messages; arrival in the inbox was not checked by this test.
- **Result:** PASS

## T16 – Language: page opens in English by default

- **Date:** 2026-12-11 20:55:38 +03
- **Steps:** Open http://localhost:8501 in a fresh browser session; read the page.
- **Expected:** English texts everywhere (Vehicle status, Simulator Control, Fault Log / Last 5 minutes); no Turkish texts.
- **Actual:** English texts present=True; Turkish texts present=False
- **Result:** PASS

## T17 – Language: TR button translates the whole UI

- **Date:** 2026-12-11 20:55:38 +03
- **Steps:** Click TR in the sidebar selector; read header, gauges, sidebar, charts.
- **Expected:** Header, status band, MQTT pill, gauge names and units (dev/dk, km/sa), sidebar, buttons, chart titles and legend are Turkish; English UI texts are gone.
- **Actual:** missing Turkish texts=none; leftover English texts=none; Monitoring tab stayed selected=True
- **Result:** PASS

## T18 – Language choice survives the 2-second auto-refresh

- **Date:** 2026-12-11 20:55:41 +03
- **Steps:** Stay in TR for 7 s (3+ fragment refreshes); check the texts, the needle DOM node and the data age.
- **Expected:** Still Turkish after refreshes; same gauge DOM node (no re-creation, so no flicker); data keeps updating.
- **Actual:** still Turkish=True; same DOM node=True; RPM '2993dev/dk' -> '2432dev/dk'
- **Result:** PASS

## T19 – Manual slider values and expander survive a language switch

- **Date:** 2026-12-11 20:55:48 +03
- **Steps:** In TR open 'Manuel değerler', move the coolant slider +5 (to 95), switch to EN, read it, switch back to TR.
- **Expected:** Slider stays at 95 and the expander stays open in both languages (labels change).
- **Actual:** slider TR=95, EN=95, TR again=95; expander open EN=True, TR=True; EN label shown=True
- **Result:** PASS

## T20 – Engine Overheating button works in TR mode; DB keeps English names

- **Date:** 2026-12-11 20:55:55 +03
- **Steps:** In TR click [Motor Aşırı Isınması]; wait for the fault; read status band, alert card, fault log; query SQLite.
- **Expected:** Toast in Turkish; band 'Araç durumu: ARIZA — Motor Aşırı Isınması'; alert card and Fault Log show the Turkish name and KRİTİK badge; the faults table stores name 'Engine Overheating', code P0217.
- **Actual:** toast TR=True; DB names=['Engine Overheating', 'Low Battery Voltage', 'Engine Overheating', 'Engine Overheating']; DB row code=P0217; UI checks={'band': True, 'alert': True, 'badge KRİTİK': True, 'log header': True, 'AKTİF badge': True, 'alert labels': True}
- **Result:** PASS

## T21 – E-mail and logs stay English

- **Date:** 2026-12-11 20:56:07 +03
- **Steps:** Read backend.log (dry-run e-mail, fault log line) and sim.log after the TR-mode fault; scan for Turkish characters.
- **Expected:** Dry-run subject '[ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)', body with 'Fault name : Engine Overheating'; no Turkish characters in backend.log, sim.log or the faults table.
- **Actual:** subjects=['[ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)', '[ECU ALERT][WARNING] Low Battery Voltage (ecu1)', '[ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)', '[ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)']; log line ok=True; body ok=True; Turkish chars in logs=0; in DB=0
- **Result:** PASS

## T22 – Language switching does not disturb MQTT or the simulator

- **Date:** 2026-12-11 20:56:07 +03
- **Steps:** Toggle EN/TR/EN/TR quickly while data streams; compare readings; check the MQTT pill in both languages; then click [Normal Çalışma] in TR.
- **Expected:** Readings keep arriving, MQTT stays connected ('MQTT: Connected' / 'MQTT: Bağlı'), the control command still works (fault cleared, '[CONTROL] applied' in the simulator log).
- **Actual:** MQTT pill ok in every switch=[True, True, True, True]; new readings during toggling=10; fault cleared=True; new [CONTROL] lines=1; band NORMAL (TR)=True
- **Result:** PASS

## T23 – Fault Log shows translated names for history

- **Date:** 2026-12-11 20:56:22 +03
- **Steps:** In TR read the Fault Log row of the (now cleared) fault.
- **Expected:** Row shows 'Motor Aşırı Isınması', 'KRİTİK', 'Evet' and a cleared time; stored name is still English.
- **Actual:** Turkish row texts present=True; DB names=['Engine Overheating', 'Low Battery Voltage', 'Engine Overheating', 'Engine Overheating']
- **Result:** PASS

## T24 – A new browser session opens in English again

- **Date:** 2026-12-11 20:56:23 +03
- **Steps:** After using TR, open the dashboard in a brand-new browser context.
- **Expected:** English UI (default language).
- **Actual:** English shown=True; Turkish shown=False
- **Result:** PASS

## T25 – No hard-coded UI text in dashboard.py

- **Date:** 2026-12-11 20:56:23 +03
- **Steps:** Scan dashboard.py for every English i18n value (length >= 4) appearing as a quoted literal.
- **Expected:** None: all UI text comes from i18n.py.
- **Actual:** hard-coded literals found: none
- **Result:** PASS

## T26 – i18n unit tests (pytest)

- **Date:** 2026-12-11 20:56:23 +03
- **Steps:** Run pytest tests/test_i18n.py.
- **Expected:** All pass (same keys in en/tr, missing key returns the key, fault-name translation).
- **Actual:** 9 passed in 0.09s
- **Result:** PASS

## T27 – Full unit test suite after the i18n change

- **Date:** 2026-12-11 20:56:23 +03
- **Steps:** Run pytest.
- **Expected:** All pass.
- **Actual:** 55 passed in 0.12s
- **Result:** PASS

## T28 – Simulation tab: default tab and normal scene

- **Date:** 2026-12-11 20:56:30 +03
- **Steps:** Open the dashboard; read the active tab and the car scene while the vehicle is normal.
- **Expected:** Simulation tab is selected by default; scene classes calm/t-ok/b-ok; 'All systems normal' badge visible, no warning bubble; headlights at full output; engine bay green; no steam; 2 wheels, car parts present.
- **Actual:** Simulation selected=True; classes='sim-scene t-ok b-ok calm'; headlamp opacity=1; engine bay fill=rgb(34, 197, 94); steam opacity=0; badge opacity=1; bubble opacity=0; parts={'.wheel': 2, '.headlamp': 1, '.taillamp': 1, '.battery-icon': 1, '.eng-icon': 1, '.smoke': 1, '.steam': 1, '.windows': 1, '.body': 1, '.thermo': 1}
- **Result:** PASS

## T29 – Engine Overheating from the Simulation tab

- **Date:** 2026-12-11 20:56:30 +03
- **Steps:** Click [Engine Overheating] under the car; wait for the fault and for 118 °C; read computed styles of the scene.
- **Expected:** Engine bay turns red, thermometer fills (~83 %), steam opacity > 0.4, hood shake animation runs, red edge glow, warning bubble with 'Engine Overheating · P0217', green badge hidden, coolant label red, active alert card; DB row P0217.
- **Actual:** row code=P0217; classes='sim-scene t-bad b-ok fault'; bay=rgb(239, 68, 68); steam=0.937; hood animation=sim-hood; glow=1; bubble='⚠ Engine Overheating · P0217'; badge opacity=0; red chip=Coolant; thermometer scaleY=0.826; alert cards visible=1
- **Result:** PASS

## T30 – Normal Operation from the Simulation tab clears the scene

- **Date:** 2026-12-11 20:56:43 +03
- **Steps:** Click [Normal Operation] under the car; wait for the fault to clear.
- **Expected:** cleared_at filled; engine bay back to green, steam 0, bubble hidden, 'All systems normal' badge visible again.
- **Actual:** fault cleared=True; bay=rgb(34, 197, 94); steam=0; bubble=0; badge=1
- **Result:** PASS

## T31 – Low Battery Voltage from the Simulation tab

- **Date:** 2026-12-11 20:56:52 +03
- **Steps:** Click [Low Battery Voltage]; wait for the fault and ≤ 11.2 V; sample the headlight opacity 6 times.
- **Expected:** Fault without code (bubble shows only the name); scene b-bad + flicker; headlights/taillights dark in every sample (< 0.4); battery icon blinks (animation sim-blink); battery label red; DB code NULL.
- **Actual:** DB code=None; classes='sim-scene t-ok b-bad fault flicker'; --head=0.2; headlamp samples=[0.02, 0.28, 0.22, 0.3, 0.05, 0.02]; taillamp=0.08; battery icon animation=sim-blink; bubble='⚠ Low Battery Voltage'; red chip=Battery
- **Result:** PASS

## T32 – Headlights dim slightly between 11.5 V and 12.0 V (no fault)

- **Date:** 2026-12-11 20:57:08 +03
- **Steps:** Send a manual command with 11.8 V over MQTT; read the scene.
- **Expected:** b-warn, no flicker, no fault; --head between 0.6 and 1.0 (dimmed, not dark); battery icon orange.
- **Actual:** classes='sim-scene t-ok b-warn calm'; --head=0.904; headlamp opacity=0.932777; battery stroke=rgb(245, 158, 11); active faults=0
- **Result:** PASS

## T33 – Throttle 0 → 80 % changes wheel rotation and road scroll (computed values)

- **Date:** 2026-12-11 20:57:25 +03
- **Steps:** Throttle at 0 %: measure wheel angle and road/city/mountain background offsets over 1 s. Move the slider to 80 % (keyboard), wait 4 s, measure again. Read the DB and the simulator log.
- **Expected:** 0 %: wheels and scenery stand still (<5 deg/s, <5 px/s). 80 %: speed ≈ 96 km/h, wheel ≈ 6 deg/s per km/h (≈ 576 deg/s), road px/s = wheel deg/s × scene width/900, city ≈ 0.35× and mountains ≈ 0.12× of the road; computed wheel transform matches; DB speed ≈ 96, rpm 2560; coolant/battery unchanged; only rpm and speed_kmh were sent.
- **Actual:** slider 0% -> 80%. At 0 %: {'wheel_dps': 0, 'road_pps': 0, 'city_pps': 0, 'mount_pps': 0, 'speed': 0, 'k': 1.2, 'css_deg': 16.0, 'state_deg': 16.0, 'speed_var': '0.0'}. At 80 %: {'wheel_dps': 576.4, 'road_pps': -664.8, 'city_pps': -232.7, 'mount_pps': -79.8, 'speed': 96.2, 'k': 1.2, 'css_deg': 66.5, 'state_deg': 66.5, 'speed_var': '96.3'}; expected wheel ≈ 577 deg/s, road ≈ 666 px/s; computed-vs-state angle diff=0.00 deg; latest DB rows=[{'rpm': 2560, 'speed_kmh': 96.3, 'coolant_temp_c': 90.6, 'battery_v': 13.9}, {'rpm': 2560, 'speed_kmh': 96.0, 'coolant_temp_c': 90.3, 'battery_v': 13.43}, {'rpm': 2560, 'speed_kmh': 96.2, 'coolant_temp_c': 90.3, 'battery_v': 13.59}]; last control line: [CONTROL] applied: {"mode": "manual", "rpm": 2560, "speed_kmh": 96.0}
- **Result:** PASS

## T34 – Scene DOM and animations survive the 2-second refresh

- **Date:** 2026-12-11 20:57:41 +03
- **Steps:** With the car driving at 80 %: mark scene/svg/wheel/smoke nodes and a running CSS animation; sample for 7 s (3+ refreshes).
- **Expected:** Same DOM nodes, same CSS Animation object with unchanged startTime and growing currentTime (not restarted), wheel angle never decreases (no reset), loop frame counter grows.
- **Actual:** nodes kept={'sc': True, 'svg': True, 'wheel': True, 'puff': True}; same Animation object=True; startTime unchanged=True; animation advanced 7083 ms; wheel total angle 25636 -> 29410 (monotonic=True); loop frames=5051
- **Result:** PASS

## T35 – Simulation tab in Turkish

- **Date:** 2026-12-11 20:57:48 +03
- **Steps:** Switch to TR with the car scene on screen; read tab labels, hint, controls, SVG labels and the bubble during an overheating fault started with the Turkish button.
- **Expected:** Simulation tab stays selected and is labelled 'Simülasyon'; all new texts are Turkish (hint, Kontroller, Gaz pedalı, Arıza senaryoları, Devir/Hız/Soğutma/Akü, dev/dk, km/sa, 'Tüm sistemler normal'); bubble 'Motor Aşırı Isınması · P0217'; DB name stays English.
- **Actual:** Simülasyon tab selected=True; missing Turkish texts=none; SVG texts=['Soğutma', '°C', 'Devir', 'dev/dk', 'Hız', 'km/sa', 'Akü', 'V']; badge='✓ Tüm sistemler normal'; bubble='⚠ Motor Aşırı Isınması · P0217'; DB names=['Engine Overheating', 'Low Battery Voltage']; leftover English=none
- **Result:** PASS

## T36 – Simulation commands go through MQTT only (no DB writes from the dashboard)

- **Date:** 2026-12-11 20:58:14 +03
- **Steps:** Static scan of dashboard.py and car_scene.py for DB write calls; check that throttle/scenario commands appear in the simulator's control log.
- **Expected:** No INSERT/UPDATE/DELETE or write helpers; control lines present in the simulator log.
- **Actual:** write-related matches: none; '[CONTROL] applied' lines in simulator log: 37
- **Result:** PASS

## T37 – Unit tests for the new logic (throttle conversion, car state, i18n)

- **Date:** 2026-12-11 20:58:14 +03
- **Steps:** Run pytest on test_simulator.py, test_car_scene.py, test_i18n.py.
- **Expected:** All pass.
- **Actual:** 37 passed in 0.15s
- **Result:** PASS

## T38 – Full unit test suite

- **Date:** 2026-12-11 20:58:14 +03
- **Steps:** Run pytest.
- **Expected:** All pass.
- **Actual:** 55 passed in 0.12s
- **Result:** PASS

## T39 – Animation smoothness as seen by a person

- **Date:** 2026-12-11 20:58:14 +03
- **Steps:** Watch the wheels, parallax, smoke and steam move on screen.
- **Expected:** Fluid, non-jerky motion.
- **Actual:** NOT RUN – not visually verified. Only computed values, DOM identity and animation timing were measured (T33, T34); screenshots are single frames.
- **Result:** NOT RUN
