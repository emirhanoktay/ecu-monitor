"""E-mail alerts over SMTP (STARTTLS)."""
import logging
import smtplib
from email.message import EmailMessage

import config

log = logging.getLogger("alerts")


def build_message(fault, vehicle_id: str, ts: str) -> EmailMessage:
    msg = EmailMessage()
    tag = f"[ECU ALERT][{fault.severity.upper()}]"
    if fault.code:
        msg["Subject"] = f"{tag} {fault.code} - {fault.name} ({vehicle_id})"
    else:
        msg["Subject"] = f"{tag} {fault.name} ({vehicle_id})"
    msg["From"] = config.SMTP_USER or "ecu-monitor@localhost"
    msg["To"] = config.ALERT_TO or "unconfigured@localhost"
    msg.set_content(
        f"ECU fault detected\n"
        f"-----------------\n"
        f"Vehicle    : {vehicle_id}\n"
        f"Fault name : {fault.name}\n"
        f"Fault code : {fault.code or '—'}\n"
        f"Severity   : {fault.severity}\n"
        f"Value      : {fault.value}\n"
        f"Threshold  : {fault.threshold}\n"
        f"Time (UTC) : {ts}\n\n"
        f"{fault.name} detected. This alert is sent once per fault event.\n"
    )
    return msg


def _smtp_configured() -> bool:
    return all([config.SMTP_HOST, config.SMTP_USER, config.SMTP_PASSWORD, config.ALERT_TO])


def send_fault_email(fault, vehicle_id: str, ts: str) -> bool:
    """Send (or dry-run print) one alert. Returns True if handled, False on SMTP failure.
    Never raises: an SMTP problem must not crash the backend."""
    msg = build_message(fault, vehicle_id, ts)

    if config.EMAIL_DRY_RUN or not _smtp_configured():
        print(
            "[EMAIL DRY-RUN]\n"
            f"  Subject: {msg['Subject']}\n"
            + "".join(f"  {line}\n" for line in msg.get_content().splitlines()),
            flush=True,
        )
        return True

    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(msg)
        log.info("E-mail sent: %s", msg["Subject"])
        return True
    except Exception as exc:  # noqa: BLE001 - deliberately broad, see docstring
        log.error("Failed to send e-mail (%s): %s", msg["Subject"], exc)
        return False
