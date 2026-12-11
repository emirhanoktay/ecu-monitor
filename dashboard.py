"""Streamlit dashboard. Reads everything from SQLite (read-only) and sends simulator
commands over MQTT. It never writes readings or faults to the database."""
import html
import json
import os
from datetime import datetime, timezone

import altair as alt
import paho.mqtt.client as mqtt
import pandas as pd
import streamlit as st
from paho.mqtt.enums import CallbackAPIVersion

import car_scene
import config
import db
import rules
from i18n import TEXT, fault_name, t
from simulator import throttle_to_values

st.set_page_config(page_title=t("app.title", lang="en"), page_icon="🚗", layout="wide")

GREEN, ORANGE, RED, BLUE = "#22c55e", "#f59e0b", "#ef4444", "#4da3ff"
CARD_BG, BORDER = "#1a1f2b", "#2b3345"
STALE_AFTER_S = 5
COOLANT_WARN_C = 100.0   # gauge turns orange from here up to the fault threshold
BATTERY_WARN_V = 12.0    # gauge is orange between the fault threshold and this value

# unit and live telemetry field per fault name (for display only)
FAULT_META = {
    rules.FAULT_OVERHEAT: ("coolant_temp_c", "unit.c"),
    rules.FAULT_LOW_BATTERY: ("battery_v", "unit.v"),
}

CSS = f"""
<style>
.block-container {{ padding-top: 2.2rem; max-width: 1400px; }}
[data-stale="true"] {{ opacity: 1 !important; transition: none !important; }}
[data-testid="stStatusWidget"] {{ visibility: hidden; }}
.hdr {{ display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; margin-bottom:14px; }}
.hdr .title {{ font-size:2.1rem; font-weight:700; line-height:1.1; }}
.hdr .sub {{ opacity:.65; font-size:.9rem; margin-top:4px; }}
.pills {{ display:flex; gap:10px; flex-wrap:wrap; }}
.pill {{ display:inline-flex; align-items:center; gap:8px; background:{CARD_BG}; border:1px solid {BORDER};
        border-radius:999px; padding:6px 14px; font-size:.85rem; }}
.pill.warn {{ border-color:{ORANGE}; color:{ORANGE}; }}
.dot {{ width:10px; height:10px; border-radius:50%; display:inline-block; }}
.dot.ok {{ background:{GREEN}; box-shadow:0 0 8px {GREEN}; }}
.dot.bad {{ background:{RED}; box-shadow:0 0 8px {RED}; }}
.band {{ border-radius:10px; padding:14px 20px; font-size:1.15rem; font-weight:700; margin-bottom:18px; border:1px solid; }}
.band.ok {{ background:rgba(34,197,94,.12); border-color:{GREEN}; color:{GREEN}; }}
.band.bad {{ background:rgba(239,68,68,.15); border-color:{RED}; color:#fca5a5; }}
.gauges {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:16px; margin-bottom:22px; }}
.g-card {{ --card:{CARD_BG}; background:var(--card); border:1px solid {BORDER}; border-radius:14px; padding:14px 16px 12px; text-align:center;
          transition: border-color .6s ease, box-shadow .6s ease; }}
.g-card.warn {{ border-color:{ORANGE}; }}
.g-card.bad {{ border-color:{RED}; animation:pulse 1.4s ease-in-out infinite; }}
@keyframes pulse {{ 0%,100% {{ box-shadow:0 0 0 rgba(239,68,68,0); }} 50% {{ box-shadow:0 0 22px rgba(239,68,68,.65); }} }}
.g-label {{ font-size:.9rem; opacity:.8; margin-bottom:8px; }}
.g-dial {{ position:relative; width:100%; max-width:250px; aspect-ratio:2/1; margin:0 auto; overflow:hidden; border-radius:999px 999px 0 0; }}
.g-hole {{ position:absolute; left:18%; bottom:-64%; width:64%; height:128%; border-radius:50%; background:var(--card); }}
.g-needle {{ position:absolute; left:50%; bottom:0; width:4px; height:84%; margin-left:-2px; border-radius:2px; background:#f8fafc;
            transform-origin:50% 100%; transition:transform 1.4s cubic-bezier(.3,.7,.3,1); }}
.g-tick {{ position:absolute; left:50%; bottom:0; width:3px; height:100%; margin-left:-1.5px; transform-origin:50% 100%;
          background:linear-gradient(to bottom,#fff 0,#fff 36%,transparent 36%); }}
.g-hub {{ position:absolute; left:50%; bottom:-7px; width:16px; height:16px; margin-left:-8px; border-radius:50%; background:#f8fafc; }}
.g-value {{ font-size:2rem; font-weight:700; margin-top:10px; transition:color .6s ease; }}
.g-value small {{ font-size:1.05rem; font-weight:500; opacity:.75; margin-left:4px; }}
.g-card.ok .g-value {{ color:{GREEN}; }}
.g-card.warn .g-value {{ color:{ORANGE}; }}
.g-card.bad .g-value {{ color:{RED}; }}
.g-note {{ font-size:.75rem; opacity:.6; min-height:1.1em; }}
.alert {{ background:rgba(239,68,68,.14); border:1px solid {RED}; border-left:6px solid {RED}; border-radius:10px; padding:14px 18px; margin-bottom:12px; }}
.alert .a-title {{ font-size:1.1rem; font-weight:700; color:#fca5a5; display:flex; gap:10px; align-items:center; flex-wrap:wrap; }}
.alert .a-meta {{ display:flex; gap:24px; flex-wrap:wrap; margin-top:6px; font-size:.9rem; opacity:.9; }}
.badge {{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:.75rem; font-weight:700; letter-spacing:.03em; }}
.badge.critical {{ background:rgba(239,68,68,.2); color:#fca5a5; border:1px solid {RED}; }}
.badge.warning {{ background:rgba(245,158,11,.18); color:#fcd34d; border:1px solid {ORANGE}; }}
.badge.yes {{ background:rgba(34,197,94,.15); color:#86efac; border:1px solid {GREEN}; }}
.badge.no {{ background:rgba(148,163,184,.15); color:#cbd5e1; border:1px solid #64748b; }}
.badge.active {{ background:rgba(77,163,255,.15); color:#93c5fd; border:1px solid {BLUE}; }}
h4.sec {{ margin:26px 0 10px; font-size:1.25rem; }}
table.flog {{ width:100%; border-collapse:collapse; background:{CARD_BG}; border:1px solid {BORDER}; border-radius:10px; overflow:hidden; font-size:.9rem; }}
table.flog th {{ text-align:left; padding:10px 12px; background:#141925; font-weight:600; opacity:.85; }}
table.flog td {{ padding:9px 12px; border-top:1px solid {BORDER}; }}
[data-testid="stSidebar"] .stButton button {{ height:3.3rem; font-size:1rem; font-weight:600; border-width:2px; }}
.st-key-btn_normal button, .st-key-sim_btn_normal button {{ border-color:{GREEN} !important; }}
.st-key-btn_overheat button, .st-key-sim_btn_overheat button {{ border-color:{RED} !important; }}
.st-key-btn_lowbat button, .st-key-sim_btn_lowbat button {{ border-color:{ORANGE} !important; }}
.st-key-sim_btn_normal button, .st-key-sim_btn_overheat button, .st-key-sim_btn_lowbat button {{ height:3.3rem; font-size:1rem; font-weight:600; border-width:2px; }}
.st-key-throttle {{ background:{CARD_BG}; border:1px solid {BORDER}; border-radius:12px; padding:14px 22px 6px; }}
.sim-hint {{ opacity:.7; font-size:.9rem; margin:4px 0 12px; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(car_scene.SCENE_CSS, unsafe_allow_html=True)
st.html(car_scene.SCENE_JS, unsafe_allow_javascript=True)  # one small animation loop (wheels, parallax)


# ---------- MQTT (one shared client; used for commands and the connection indicator) ----------

@st.cache_resource
def get_mqtt() -> mqtt.Client:
    client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="ecu-dashboard")
    client.reconnect_delay_set(min_delay=1, max_delay=5)
    client.connect_async(config.MQTT_HOST, config.MQTT_PORT)
    client.loop_start()  # reconnects automatically
    return client


def send_control(payload: dict) -> bool:
    client = get_mqtt()
    if not client.is_connected():
        return False
    info = client.publish(config.MQTT_CONTROL_TOPIC, json.dumps(payload), qos=1)
    return info.rc == mqtt.MQTT_ERR_SUCCESS


# ---------- helpers ----------

def esc(v) -> str:
    return html.escape(str(v))


def fmt_ts(v) -> str:
    return f"{v[:19].replace('T', ' ')} {t('time.utc')}" if isinstance(v, str) else "—"


def fmt_age(seconds: float) -> str:
    s = int(max(0, seconds))
    return t("age.sec", n=s) if s < 60 else t("age.min", m=s // 60, s=s % 60)


def unit_of(name: str) -> str:
    key = FAULT_META.get(name, (None, None))[1]
    return t(key) if key else ""


def fmt_value(name: str, value: float) -> str:
    return f"{value:.1f} {unit_of(name)}".strip()


def cleared_cell(f: dict) -> str:
    return esc(fmt_ts(f["cleared_at"])) if f["cleared_at"] else f'<span class="badge active">{esc(t("badge.active"))}</span>'


def email_badge(sent) -> str:
    return f'<span class="badge {"yes" if sent else "no"}">{esc(t("badge.yes") if sent else t("badge.no"))}</span>'


def severity_badge(sev: str) -> str:
    return f'<span class="badge {esc(sev)}">{esc(t(f"severity.{sev}"))}</span>'


def gauge(label, text, unit, value, vmin, vmax, zones, state, note="", marker=None) -> str:
    """Half-circle gauge in plain HTML/CSS. `zones` = [(upper_bound, color), ...]."""
    span = vmax - vmin
    stops, prev = [], vmin
    for upper, color in zones:
        stops.append(f"{color} {180 * (prev - vmin) / span:.1f}deg {180 * (upper - vmin) / span:.1f}deg")
        prev = upper
    angle = lambda v: -90 + 180 * min(1.0, max(0.0, (v - vmin) / span))
    tick = f'<div class="g-tick" style="transform:rotate({angle(marker):.1f}deg)"></div>' if marker is not None else ""
    return (
        f'<div class="g-card {state}"><div class="g-label">{esc(label)}</div>'
        f'<div class="g-dial" style="background:conic-gradient(from -90deg at 50% 100%,{",".join(stops)})">'
        f'<div class="g-hole"></div>{tick}'
        f'<div class="g-needle" style="transform:rotate({angle(value):.1f}deg)"></div><div class="g-hub"></div></div>'
        f'<div class="g-value">{esc(text)}<small>{esc(unit)}</small></div>'
        f'<div class="g-note">{esc(note) or "&nbsp;"}</div></div>'
    )


def line_chart(df: pd.DataFrame, column: str, label: str, threshold: float | None = None) -> None:
    st.markdown(f"**{label}**")
    data = df[[column]].rename(columns={column: label})
    colors, domain = [BLUE], [label]  # explicit domain: colour must not depend on alphabetical order
    if threshold is not None:
        data[t("chart.threshold")] = threshold
        colors.append(RED)
        domain.append(t("chart.threshold"))
    long = data.reset_index().melt("ts", var_name="series", value_name="value")
    chart = (
        alt.Chart(long)
        .mark_line()
        .encode(
            x=alt.X("ts:T", title=None),
            # zero=False so a threshold crossing is visible instead of a flat line near the top
            y=alt.Y("value:Q", title=None, scale=alt.Scale(zero=False)),
            color=alt.Color("series:N", title=None, scale=alt.Scale(domain=domain, range=colors),
                            legend=alt.Legend(orient="bottom")),
        )
        .properties(height=210)
    )
    st.altair_chart(chart, width="stretch")


def load():
    """Return a dict with latest reading, last-5-minutes DataFrame and faults, or None if no data yet."""
    if not os.path.exists(config.DB_PATH):
        return None
    try:
        conn = db.connect(init=False)
        try:
            latest = db.get_latest_reading(conn)
            if latest is None:
                return None
            recent = pd.DataFrame([dict(r) for r in db.get_recent_readings(conn, 5)])
            faults = [dict(r) for r in db.get_faults(conn)]
            active = [dict(r) for r in db.get_active_faults(conn)]
        finally:
            conn.close()
    except Exception:  # missing tables, locked file, ... -> treat as "no data yet"
        return None
    return {"latest": dict(latest), "recent": recent, "faults": faults, "active": active}


# ---------- commands (one implementation, used by the sidebar and the Simulation tab) ----------

def notify(sent: bool, what: str) -> None:
    if sent:
        st.toast(t("toast.sent", what=what), icon="✅")
    else:
        st.toast(t("toast.no_mqtt"), icon="❌")


def cmd_scenario(name: str, label_key: str) -> None:
    sent = send_control({"mode": "scenario", "name": name})
    if sent:
        st.session_state["throttle"] = 0  # a scenario takes over from manual throttle
    notify(sent, t(label_key))


def cmd_manual(values: dict, what: str) -> None:
    notify(send_control({"mode": "manual", **values}), what)


def cmd_throttle() -> None:
    pct = st.session_state.get("throttle", 0)
    rpm, speed = throttle_to_values(pct)
    cmd_manual({"rpm": rpm, "speed_kmh": speed}, t("toast.throttle", pct=pct))  # coolant/battery are not sent


def scenario_buttons(prefix: str, horizontal: bool = False) -> None:
    """The three scenario buttons. `prefix` keeps widget keys unique per place."""
    items = [("normal", "btn.normal", "normal"), ("overheat", "btn.overheat", "overheat"), ("lowbat", "btn.lowbat", "low_battery")]
    cols = st.columns(3) if horizontal else [st.container() for _ in items]
    for col, (key, label_key, scenario) in zip(cols, items):
        with col:
            st.button(t(label_key), key=f"{prefix}btn_{key}", width="stretch",
                      on_click=cmd_scenario, args=(scenario, label_key))


with st.sidebar:
    # language selector: kept in session state, English on every new session
    choice = st.segmented_control(t("lang.label"), ["EN", "TR"], default="EN", key="lang_choice",
                                  label_visibility="collapsed")
    st.session_state["lang"] = (choice or st.session_state.get("lang", "en")).lower()

    st.header(t("sidebar.title"))
    st.caption(t("sidebar.caption"))
    scenario_buttons("")

    # the expander is recreated when its label (language) changes, so restore its open state explicitly
    _state = st.session_state.get("manual_exp")
    with st.expander(t("manual.title"), expanded=bool(getattr(_state, "open", _state)),
                     key="manual_exp", on_change="rerun"):
        rpm = st.slider(t("slider.rpm"), 0, 8000, 2000, step=50, key="sl_rpm")
        st.caption(t("slider.no_threshold"))
        coolant = st.slider(t("slider.coolant"), 60, 130, 90, step=1, key="sl_coolant")
        st.caption(t("gauge.fault_above", v=f"{config.COOLANT_MAX_C:g}"))
        speed = st.slider(t("slider.speed"), 0, 200, 60, step=1, key="sl_speed")
        st.caption(t("slider.no_threshold"))
        battery = st.slider(t("slider.battery"), 9.0, 15.0, 14.0, step=0.1, key="sl_battery")
        st.caption(t("gauge.fault_below", v=f"{config.BATTERY_MIN_V:g}"))
        st.button(t("manual.send"), key="btn_manual", type="primary", width="stretch",
                  on_click=lambda: cmd_manual({"rpm": rpm, "coolant_temp_c": coolant, "speed_kmh": speed,
                                               "battery_v": battery}, t("toast.manual")))


# ---------- shared pieces ----------

def band_html(active: list) -> str:
    if active:
        names = " · ".join(esc(fault_name(a["name"])) for a in active)
        return f'<div class="band bad">{esc(t("status.fault"))} — {names}</div>'
    return f'<div class="band ok">{esc(t("status.normal"))}</div>'


def age_pill_html(latest: dict) -> str:
    try:
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(latest["ts"])).total_seconds()
    except ValueError:
        age = float("inf")
    if age > STALE_AFTER_S:
        age_text = fmt_age(age) if age != float("inf") else t("age.unknown")
        return f'<span class="pill warn">{esc(t("data.stale", age=age_text))}</span>'
    return f'<span class="pill">{esc(t("data.last", age=fmt_age(age)))}</span>'


def alerts_html(active: list, latest: dict) -> str:
    cards = []
    for a in active:
        field = FAULT_META.get(a["name"], (None, None))[0]
        unit = unit_of(a["name"])
        current = f'<span>{esc(t("alert.current"))}: {latest[field]:.1f} {esc(unit)}</span>' if field else ""
        value = esc(fmt_value(a["name"], a["value"]))
        cards.append(
            f'<div class="alert"><div class="a-title">⚠ {esc(t("alert.title"))} · '
            f'{esc(fault_name(a["name"]))} {severity_badge(a["severity"])}</div>'
            f'<div class="a-meta"><span>{esc(t("alert.code"))}: {esc(a["code"] or "—")}</span>'
            f'<span>{esc(t("alert.value_at_detection"))}: {value} ({esc(t("alert.limit"))} {a["threshold"]:g} {esc(unit)})</span>'
            f'{current}<span>{esc(t("alert.since"))}: {esc(fmt_ts(a["started_at"]))}</span></div></div>'
        )
    return "".join(cards)


# ---------- header (refreshes every 2 s): title, MQTT, data age, vehicle status ----------

@st.fragment(run_every=2)
def header_view() -> None:
    connected = get_mqtt().is_connected()
    mqtt_text = t("mqtt.connected") if connected else t("mqtt.disconnected")
    mqtt_pill = f'<span class="pill"><i class="dot {"ok" if connected else "bad"}"></i>{esc(mqtt_text)}</span>'
    data = load()
    age_pill = age_pill_html(data["latest"]) if data else ""
    st.markdown(
        f'<div class="hdr"><div><div class="title">{esc(t("app.title"))}</div>'
        f'<div class="sub">{esc(t("app.subtitle"))}</div></div>'
        f'<div class="pills">{mqtt_pill}{age_pill}</div></div>' + (band_html(data["active"]) if data else ""),
        unsafe_allow_html=True,
    )
    if data is None:
        st.info(t("wait.data"))


# ---------- Simulation tab ----------

@st.fragment(run_every=2)
def simulation_view() -> None:
    data = load()
    if data is None:
        return
    latest, active = data["latest"], data["active"]
    if active:
        st.markdown(alerts_html(active, latest), unsafe_allow_html=True)
    state = car_scene.compute_state(latest, active, config.COOLANT_MAX_C, config.BATTERY_MIN_V)
    labels = {"rpm": t("scene.rpm"), "speed": t("scene.speed"), "coolant": t("scene.coolant"),
              "battery": t("scene.battery"), "rpm_u": t("unit.rpm"), "kmh": t("unit.kmh"),
              "c": t("unit.c"), "v": t("unit.v")}
    bubble = [f'{fault_name(a["name"])}' + (f' · {a["code"]}' if a["code"] else "") for a in active]
    st.markdown(car_scene.render_scene(state, labels, bubble, t("scene.ok")), unsafe_allow_html=True)


# ---------- Monitoring tab (gauges, charts, fault log) ----------

@st.fragment(run_every=2)
def monitoring_view() -> None:
    data = load()
    if data is None:
        return
    latest, recent, faults, active = data["latest"], data["recent"], data["faults"], data["active"]

    # --- gauges ---
    c, b = latest["coolant_temp_c"], latest["battery_v"]
    c_state = "bad" if c > config.COOLANT_MAX_C else "warn" if c >= COOLANT_WARN_C else "ok"
    b_state = "bad" if b < config.BATTERY_MIN_V else "warn" if b <= BATTERY_WARN_V else "ok"
    live_note = t("gauge.live")
    gauges = "".join([
        gauge(t("gauge.rpm"), f"{latest['rpm']}", t("unit.rpm"), latest["rpm"], 0, 8000,
              [(8000, GREEN)], "ok", live_note),
        gauge(t("gauge.speed"), f"{latest['speed_kmh']:.0f}", t("unit.kmh"), latest["speed_kmh"], 0, 200,
              [(200, GREEN)], "ok", live_note),
        gauge(t("gauge.coolant"), f"{c:.1f}", t("unit.c"), c, 60, 130,
              [(COOLANT_WARN_C, GREEN), (config.COOLANT_MAX_C, ORANGE), (130, RED)], c_state,
              t("gauge.fault_above", v=f"{config.COOLANT_MAX_C:g}"), marker=config.COOLANT_MAX_C),
        gauge(t("gauge.battery"), f"{b:.2f}", t("unit.v"), b, 9, 15,
              [(config.BATTERY_MIN_V, RED), (BATTERY_WARN_V, ORANGE), (15, GREEN)], b_state,
              t("gauge.fault_below", v=f"{config.BATTERY_MIN_V:g}"), marker=config.BATTERY_MIN_V),
    ])
    st.markdown(f'<div class="gauges">{gauges}</div>', unsafe_allow_html=True)

    # --- active alerts ---
    if active:
        st.markdown(alerts_html(active, latest), unsafe_allow_html=True)

    # --- charts (last 5 minutes) ---
    st.markdown(f'<h4 class="sec">{esc(t("section.last5"))}</h4>', unsafe_allow_html=True)
    if not recent.empty:
        recent["ts"] = pd.to_datetime(recent["ts"], utc=True, format="ISO8601")
        recent = recent.set_index("ts")
        left, right = st.columns(2)
        with left:
            line_chart(recent, "rpm", t("chart.rpm"))
            line_chart(recent, "coolant_temp_c", t("chart.coolant"), config.COOLANT_MAX_C)
        with right:
            line_chart(recent, "speed_kmh", t("chart.speed"))
            line_chart(recent, "battery_v", t("chart.battery"), config.BATTERY_MIN_V)
    else:
        st.caption(t("chart.none"))

    # --- fault log ---
    st.markdown(f'<h4 class="sec">{esc(t("section.faultlog"))}</h4>', unsafe_allow_html=True)
    if not faults:
        st.caption(t("log.none"))
    else:
        rows = "".join(
            f'<tr><td>{f["id"]}</td><td>{esc(fault_name(f["name"]))}</td><td>{esc(f["code"] or "—")}</td>'
            f'<td>{severity_badge(f["severity"])}</td><td>{esc(fmt_value(f["name"], f["value"]))}</td>'
            f'<td>{esc(fmt_ts(f["started_at"]))}</td><td>{cleared_cell(f)}</td>'
            f'<td>{email_badge(f["email_sent"])}</td></tr>'
            for f in faults
        )
        heads = "".join(f"<th>{esc(t(k))}</th>" for k in
                        ("col.id", "col.name", "col.code", "col.severity", "col.value",
                         "col.detected", "col.cleared", "col.email"))
        st.markdown(f'<table class="flog"><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table>',
                    unsafe_allow_html=True)


# ---------- page ----------

header_view()

# tab labels change with the language: map the previously active tab to the new label so it stays selected
_labels = [t("tab.sim"), t("tab.mon")]
_prev = st.session_state.get("main_tabs")
_default = _labels[1] if _prev in {TEXT[lang]["tab.mon"] for lang in TEXT} else _labels[0]
tab_sim, tab_mon = st.tabs(_labels, key="main_tabs", on_change="rerun", default=_default)

with tab_sim:
    st.markdown(f'<div class="sim-hint">{esc(t("sim.hint"))}</div>', unsafe_allow_html=True)
    simulation_view()
    st.markdown(f'<h4 class="sec">{esc(t("sim.controls"))}</h4>', unsafe_allow_html=True)
    st.slider(t("sim.throttle"), 0, 100, 0, step=5, format="%d%%", key="throttle", on_change=cmd_throttle,
              help=t("sim.throttle_help"))
    st.markdown(f'<h4 class="sec">{esc(t("sim.scenarios"))}</h4>', unsafe_allow_html=True)
    scenario_buttons("sim_", horizontal=True)

with tab_mon:
    monitoring_view()
