import smtplib

import alerts
import config
import db
import rules
from backend import FaultTracker, handle_payload
import json


class FakeSender:
    def __init__(self, ok=True):
        self.calls = []
        self.ok = ok

    def __call__(self, fault, vehicle_id, ts):
        self.calls.append((fault.name, vehicle_id, ts))
        return self.ok


def make(path=":memory:", sender=None):
    conn = db.connect(path)
    sender = sender or FakeSender()
    return conn, sender, FaultTracker(conn, sender)


def feed(tracker, i, coolant, battery=14.0):
    r = {"vehicle_id": "ecu1", "ts": f"2026-01-01T00:00:{i:02d}+00:00", "rpm": 2000,
         "coolant_temp_c": coolant, "speed_kmh": 60.0, "battery_v": battery}
    return tracker.update(r, rules.check_reading(r))


def test_one_email_for_ten_consecutive_fault_messages():
    conn, sender, tracker = make()
    for i in range(10):
        feed(tracker, i, 115.0)
    assert len(sender.calls) == 1
    rows = conn.execute("SELECT * FROM faults").fetchall()
    assert len(rows) == 1 and rows[0]["cleared_at"] is None and rows[0]["email_sent"] == 1


def test_second_email_when_fault_clears_and_returns():
    conn, sender, tracker = make()
    for i in range(10):
        feed(tracker, i, 115.0)
    feed(tracker, 10, 90.0)  # back to normal
    for i in range(11, 21):
        feed(tracker, i, 116.0)  # fault again
    assert len(sender.calls) == 2
    rows = conn.execute("SELECT * FROM faults ORDER BY id").fetchall()
    assert len(rows) == 2
    assert rows[0]["cleared_at"] is not None and rows[1]["cleared_at"] is None


def test_restart_does_not_repeat_email(tmp_path):
    path = str(tmp_path / "t.db")
    conn, sender, tracker = make(path)
    feed(tracker, 0, 115.0)
    assert len(sender.calls) == 1
    conn.close()

    conn2, sender2, tracker2 = make(path)  # simulated backend restart
    feed(tracker2, 1, 116.0)
    assert sender2.calls == []
    assert conn2.execute("SELECT COUNT(*) FROM faults").fetchone()[0] == 1


def test_failed_email_is_not_retried_and_not_marked_sent():
    conn, sender, tracker = make(sender=FakeSender(ok=False))
    for i in range(5):
        feed(tracker, i, 115.0)
    assert len(sender.calls) == 1
    assert conn.execute("SELECT email_sent FROM faults").fetchone()[0] == 0


def test_malformed_messages_are_skipped():
    conn, sender, tracker = make()
    for bad in (b"not json", b"[1,2]", b'{"vehicle_id":"ecu1"}', b'{"vehicle_id":"ecu1","ts":"x","rpm":1,'
                b'"coolant_temp_c":1,"speed_kmh":1,"battery_v":1}'):
        handle_payload(bad, conn, tracker)
    assert conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 0
    good = {"vehicle_id": "ecu1", "ts": "2026-01-01T00:00:00+00:00", "rpm": 2000,
            "coolant_temp_c": 90.0, "speed_kmh": 50.0, "battery_v": 14.0}
    handle_payload(json.dumps(good), conn, tracker)
    assert conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 1


def test_no_code_fault_is_stored_with_null_code_and_tracked_by_name():
    conn, sender, tracker = make()
    for i in range(5):
        feed(tracker, i, 90.0, battery=11.0)
    assert len(sender.calls) == 1
    row = conn.execute("SELECT name, code, severity FROM faults").fetchone()
    assert (row["name"], row["code"], row["severity"]) == ("Low Battery Voltage", None, "warning")
    feed(tracker, 5, 90.0, battery=14.0)
    assert conn.execute("SELECT cleared_at FROM faults").fetchone()[0] is not None


def test_dry_run_prints_instead_of_sending(monkeypatch, capsys):
    monkeypatch.setattr(config, "EMAIL_DRY_RUN", True)
    f = rules.check_reading({"coolant_temp_c": 115.0, "battery_v": 14.0})[0]
    assert alerts.send_fault_email(f, "ecu1", "2026-01-01T00:00:00+00:00") is True
    out = capsys.readouterr().out
    assert "[EMAIL DRY-RUN]" in out
    assert "[ECU ALERT][CRITICAL] P0217 - Engine Overheating (ecu1)" in out


def test_subject_without_code():
    f = rules.check_reading({"coolant_temp_c": 90.0, "battery_v": 11.0})[0]
    msg = alerts.build_message(f, "ecu1", "2026-01-01T00:00:00+00:00")
    assert msg["Subject"] == "[ECU ALERT][WARNING] Low Battery Voltage (ecu1)"
    assert "Fault code : —" in msg.get_content()


def test_smtp_failure_does_not_raise(monkeypatch):
    for name, val in [("EMAIL_DRY_RUN", False), ("SMTP_HOST", "h"), ("SMTP_USER", "u"),
                      ("SMTP_PASSWORD", "p"), ("ALERT_TO", "a@b.c")]:
        monkeypatch.setattr(config, name, val)

    def boom(*a, **k):
        raise smtplib.SMTPException("down")

    monkeypatch.setattr(smtplib, "SMTP", boom)
    f = rules.check_reading({"coolant_temp_c": 115.0, "battery_v": 14.0})[0]
    assert alerts.send_fault_email(f, "ecu1", "2026-01-01T00:00:00+00:00") is False
