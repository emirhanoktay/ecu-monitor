"""Dashboard translations (UI only). One dictionary, English and Turkish.

Database values, e-mails, logs and docs always stay in English. Fault names are stored in
English; they are translated only for display (see `fault_name`)."""

TEXT = {
    "en": {
        "app.title": "ECU Monitor",
        "app.subtitle": "Software-Based IoT ECU Monitoring and Fault Alert System",
        "lang.label": "Language",
        "wait.data": "Waiting for data... start the simulator",
        # header
        "mqtt.connected": "MQTT: Connected",
        "mqtt.disconnected": "MQTT: Disconnected",
        "data.last": "Last data: {age}",
        "data.stale": "⚠ No data · last reading {age}",
        "age.unknown": "unknown",
        "age.sec": "{n}s ago",
        "age.min": "{m}m {s}s ago",
        "status.normal": "Vehicle status: NORMAL",
        "status.fault": "Vehicle status: FAULT",
        # gauges
        "gauge.rpm": "RPM",
        "gauge.speed": "Vehicle speed",
        "gauge.coolant": "Coolant temperature",
        "gauge.battery": "Battery voltage",
        "gauge.live": "Live telemetry",
        "gauge.fault_above": "Fault above {v} °C",
        "gauge.fault_below": "Fault below {v} V",
        "unit.rpm": "rpm",
        "unit.kmh": "km/h",
        "unit.c": "°C",
        "unit.v": "V",
        # active alert card
        "alert.title": "ACTIVE ALERT",
        "alert.code": "Code",
        "alert.value_at_detection": "Value at detection",
        "alert.limit": "limit",
        "alert.current": "Current",
        "alert.since": "Since",
        # charts and fault log
        "section.last5": "Last 5 minutes",
        "section.faultlog": "Fault Log",
        "chart.rpm": "RPM",
        "chart.speed": "Vehicle speed (km/h)",
        "chart.coolant": "Coolant temperature (°C)",
        "chart.battery": "Battery voltage (V)",
        "chart.threshold": "Threshold",
        "chart.none": "No readings in the last 5 minutes.",
        "log.none": "No faults recorded yet.",
        "col.id": "Fault ID",
        "col.name": "Fault name",
        "col.code": "Code",
        "col.severity": "Severity",
        "col.value": "Value",
        "col.detected": "Detected at",
        "col.cleared": "Cleared at",
        "col.email": "Email sent",
        "severity.critical": "CRITICAL",
        "severity.warning": "WARNING",
        "badge.active": "ACTIVE",
        "badge.yes": "Yes",
        "badge.no": "No",
        "time.utc": "UTC",
        # fault names (display only)
        "fault.Engine Overheating": "Engine Overheating",
        "fault.Low Battery Voltage": "Low Battery Voltage",
        # simulation tab
        "tab.sim": "Simulation",
        "tab.mon": "Monitoring",
        "scene.ok": "All systems normal",
        "scene.rpm": "RPM",
        "scene.speed": "Speed",
        "scene.coolant": "Coolant",
        "scene.battery": "Battery",
        "sim.hint": "Drive the car with the throttle and trigger failures with the buttons. Everything on this screen comes from the latest reading in the database.",
        "sim.controls": "Controls",
        "sim.throttle": "Throttle",
        "sim.throttle_help": "Sets engine speed and vehicle speed; coolant temperature and battery voltage stay as they are.",
        "sim.scenarios": "Failure scenarios",
        "toast.throttle": "throttle {pct}%",
        # sidebar
        "sidebar.title": "Simulator Control",
        "sidebar.caption": "Commands are sent to the ECU simulator over MQTT.",
        "btn.normal": "Normal Operation",
        "btn.overheat": "Engine Overheating",
        "btn.lowbat": "Low Battery Voltage",
        "manual.title": "Manual values",
        "manual.send": "Send to ECU",
        "slider.rpm": "RPM",
        "slider.coolant": "Coolant temperature (°C)",
        "slider.speed": "Vehicle speed (km/h)",
        "slider.battery": "Battery voltage (V)",
        "slider.no_threshold": "No fault threshold",
        "toast.sent": "Sent to ECU: {what}",
        "toast.manual": "manual values",
        "toast.no_mqtt": "MQTT is not connected: command not sent",
    },
    "tr": {
        "app.title": "ECU Monitor",
        "app.subtitle": "Yazılım Tabanlı IoT ECU İzleme ve Arıza Uyarı Sistemi",
        "lang.label": "Dil",
        "wait.data": "Veri bekleniyor... simülatörü başlatın",
        "mqtt.connected": "MQTT: Bağlı",
        "mqtt.disconnected": "MQTT: Bağlantı yok",
        "data.last": "Son veri: {age}",
        "data.stale": "⚠ Veri yok · son okuma {age}",
        "age.unknown": "bilinmiyor",
        "age.sec": "{n} sn önce",
        "age.min": "{m} dk {s} sn önce",
        "status.normal": "Araç durumu: NORMAL",
        "status.fault": "Araç durumu: ARIZA",
        "gauge.rpm": "Devir (RPM)",
        "gauge.speed": "Araç hızı",
        "gauge.coolant": "Soğutma suyu sıcaklığı",
        "gauge.battery": "Akü voltajı",
        "gauge.live": "Canlı telemetri",
        "gauge.fault_above": "{v} °C üzerinde arıza",
        "gauge.fault_below": "{v} V altında arıza",
        "unit.rpm": "dev/dk",
        "unit.kmh": "km/sa",
        "unit.c": "°C",
        "unit.v": "V",
        "alert.title": "AKTİF UYARI",
        "alert.code": "Kod",
        "alert.value_at_detection": "Tespit anındaki değer",
        "alert.limit": "limit",
        "alert.current": "Güncel",
        "alert.since": "Başlangıç",
        "section.last5": "Son 5 dakika",
        "section.faultlog": "Arıza Kaydı",
        "chart.rpm": "Devir (RPM)",
        "chart.speed": "Araç hızı (km/sa)",
        "chart.coolant": "Soğutma suyu sıcaklığı (°C)",
        "chart.battery": "Akü voltajı (V)",
        "chart.threshold": "Eşik",
        "chart.none": "Son 5 dakikada okuma yok.",
        "log.none": "Henüz arıza kaydı yok.",
        "col.id": "Arıza No",
        "col.name": "Arıza adı",
        "col.code": "Kod",
        "col.severity": "Önem",
        "col.value": "Değer",
        "col.detected": "Tespit zamanı",
        "col.cleared": "Giderilme zamanı",
        "col.email": "E-posta gönderildi",
        "severity.critical": "KRİTİK",
        "severity.warning": "UYARI",
        "badge.active": "AKTİF",
        "badge.yes": "Evet",
        "badge.no": "Hayır",
        "time.utc": "UTC",
        "fault.Engine Overheating": "Motor Aşırı Isınması",
        "fault.Low Battery Voltage": "Düşük Akü Voltajı",
        "tab.sim": "Simülasyon",
        "tab.mon": "İzleme",
        "scene.ok": "Tüm sistemler normal",
        "scene.rpm": "Devir",
        "scene.speed": "Hız",
        "scene.coolant": "Soğutma",
        "scene.battery": "Akü",
        "sim.hint": "Arabayı gaz pedalıyla sürün, düğmelerle arıza oluşturun. Bu ekrandaki her şey veritabanındaki son okumadan gelir.",
        "sim.controls": "Kontroller",
        "sim.throttle": "Gaz pedalı",
        "sim.throttle_help": "Motor devrini ve araç hızını ayarlar; soğutma suyu sıcaklığı ve akü voltajı olduğu gibi kalır.",
        "sim.scenarios": "Arıza senaryoları",
        "toast.throttle": "gaz pedalı %{pct}",
        "sidebar.title": "Simülatör Kontrolü",
        "sidebar.caption": "Komutlar MQTT üzerinden ECU simülatörüne gönderilir.",
        "btn.normal": "Normal Çalışma",
        "btn.overheat": "Motor Aşırı Isınması",
        "btn.lowbat": "Düşük Akü Voltajı",
        "manual.title": "Manuel değerler",
        "manual.send": "ECU'ya gönder",
        "slider.rpm": "Devir (RPM)",
        "slider.coolant": "Soğutma suyu sıcaklığı (°C)",
        "slider.speed": "Araç hızı (km/sa)",
        "slider.battery": "Akü voltajı (V)",
        "slider.no_threshold": "Arıza eşiği yok",
        "toast.sent": "ECU'ya gönderildi: {what}",
        "toast.manual": "manuel değerler",
        "toast.no_mqtt": "MQTT bağlı değil: komut gönderilmedi",
    },
}

DEFAULT_LANG = "en"


def current_lang() -> str:
    """Language chosen in the dashboard (session state), English when unknown."""
    try:
        import streamlit as st
        lang = st.session_state.get("lang", DEFAULT_LANG)
    except Exception:  # no Streamlit session (e.g. unit tests)
        return DEFAULT_LANG
    return lang if lang in TEXT else DEFAULT_LANG


def t(key: str, lang: str | None = None, **fmt) -> str:
    """Translate `key`. A missing key returns the key itself (never raises)."""
    lang = lang if lang in TEXT else current_lang()
    text = TEXT[lang].get(key, TEXT[DEFAULT_LANG].get(key, key))
    if fmt:
        try:
            return text.format(**fmt)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def fault_name(name: str, lang: str | None = None) -> str:
    """Display name of a fault. The stored (English) name is never changed."""
    key = f"fault.{name}"
    translated = t(key, lang)
    return name if translated == key else translated
