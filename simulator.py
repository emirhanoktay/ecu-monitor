"""ECU simulator: publishes one JSON telemetry message per interval over MQTT.

It also listens on the control topic, so the dashboard can switch it between
scenarios (normal / overheat / low_battery) or manual values."""
import argparse
import json
import math
import queue
import random
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

import config

VEHICLE_ID = "ecu1"
COOLANT_PEAK_C = 118.0
BATTERY_FLOOR_V = 11.0


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def normal_reading(t: float) -> dict:
    """Healthy engine: slightly noisy values, speed follows rpm."""
    rpm = clamp(1900 + 1000 * math.sin(2 * math.pi * t / 40) + random.gauss(0, 40), 800, 3000)
    speed = clamp((rpm - 800) / 2200 * 120 + random.gauss(0, 2), 0, 120)
    coolant = clamp(90 + 2 * math.sin(t / 15) + random.gauss(0, 0.3), 85, 95)
    battery = clamp(13.95 + 0.25 * math.sin(t / 10) + random.gauss(0, 0.03), 13.5, 14.4)
    return {
        "rpm": int(round(rpm)),
        "coolant_temp_c": round(coolant, 1),
        "speed_kmh": round(speed, 1),
        "battery_v": round(battery, 2),
    }


def fault_progress(t: float, start: float, lead: float, up: float, hold: float, down: float | None) -> float:
    """0..1 fault intensity. `lead` s normal, `up` s ramp, `hold` s at peak, `down` s recovery
    (None = stay at peak forever). `start` is when the scenario begins."""
    e = t - start - lead
    if e <= 0:
        return 0.0
    if e < up:
        return e / up
    if down is None or e < up + hold:
        return 1.0
    r = e - up - hold
    return max(0.0, 1.0 - r / down)


def overheat_progress(t, start=0.0, lead=20.0, recover=None):
    # coolant climbs ~1 C per second: ~28 s from 90 C to 118 C
    return fault_progress(t, start, lead, COOLANT_PEAK_C - 90.0, 5.0, recover)


def low_battery_progress(t, start=0.0, lead=20.0, drop=30.0, recover=None):
    return fault_progress(t, start, lead, drop, 5.0, recover)


# Timeline of the "all" scenario (seconds): overheat 0-61, low_battery 61-91, then normal.
ALL_LOW_BATTERY_START = 61.0
ALL_CYCLE_S = 100.0  # with --loop the "all" timeline restarts every 100 s (91 s of faults + normal tail)


def build_reading(scenario: str, t: float) -> dict:
    r = normal_reading(t)
    heat = batt = 0.0
    if scenario == "overheat":
        heat = overheat_progress(t)
    elif scenario == "low_battery":
        batt = low_battery_progress(t)
    elif scenario == "all":
        heat = overheat_progress(t, 0.0, 20.0, recover=8.0)
        batt = low_battery_progress(t, ALL_LOW_BATTERY_START, 5.0, drop=15.0, recover=5.0)
    if heat > 0:
        r["coolant_temp_c"] = round(min(r["coolant_temp_c"] + heat * (COOLANT_PEAK_C - 90.0), COOLANT_PEAK_C), 1)
    if batt > 0:
        r["battery_v"] = round(max(r["battery_v"] - batt * (r["battery_v"] - BATTERY_FLOOR_V), BATTERY_FLOOR_V), 2)
    return r


# ---------- live control (commands arrive on the control topic) ----------
FIELDS = ("rpm", "coolant_temp_c", "speed_kmh", "battery_v")
SCENARIOS = ("normal", "overheat", "low_battery")
# Maximum change per second when moving towards a target: overheat/low_battery take ~10 s.
SLEW_PER_S = {"rpm": 1500.0, "coolant_temp_c": 3.0, "speed_kmh": 60.0, "battery_v": 0.3}
MANUAL_NOISE = 0.3


def _slew(cur: float, target: float, max_step: float) -> float:
    return cur + clamp(target - cur, -max_step, max_step)


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


IDLE_RPM, MAX_RPM, MAX_SPEED_KMH = 800.0, 3000.0, 120.0


def throttle_to_values(pct: float) -> tuple[int, float]:
    """Throttle position 0-100 % -> (rpm, speed_kmh). 0 % is idle at standstill, 100 % is the
    top of the normal range (3000 rpm, 120 km/h); speed follows rpm like in normal_reading()."""
    p = clamp(float(pct), 0.0, 100.0) / 100.0
    return int(round(IDLE_RPM + (MAX_RPM - IDLE_RPM) * p)), round(MAX_SPEED_KMH * p, 1)


def _format(r: dict) -> dict:
    return {
        "rpm": max(0, int(round(r["rpm"]))),
        "coolant_temp_c": round(r["coolant_temp_c"], 1),
        "speed_kmh": round(max(0.0, r["speed_kmh"]), 1),
        "battery_v": round(r["battery_v"], 2),
    }


class Simulator:
    """Generates readings. No MQTT inside, so it can be unit-tested.

    Modes: "timeline" (--scenario on the command line), then, after the first valid control
    command, "scenario" (smooth live scenario) or "manual" (fixed values + noise).
    Default: live scenario "normal", waiting for commands."""

    def __init__(self, timeline: str | None = None, loop: bool = False, interval: float = 1.0):
        self.timeline = timeline
        self.loop = loop
        self.interval = interval
        self.mode = "scenario"
        self.name = "normal"
        self.manual: dict[str, float] = {}
        self.t = 0.0
        self.cur: dict[str, float] = dict(normal_reading(0.0))

    def handle_command(self, payload: bytes | str) -> bool:
        """Apply one control command. Returns False (and changes nothing) if it is invalid."""
        try:
            cmd = json.loads(payload)
        except (ValueError, UnicodeDecodeError):
            return False
        if not isinstance(cmd, dict):
            return False

        mode = cmd.get("mode")
        if mode == "scenario":
            if cmd.get("name") not in SCENARIOS:
                return False
            new_mode, new_name, new_manual = "scenario", cmd["name"], self.manual
        elif mode == "manual":
            given = {f: cmd[f] for f in FIELDS if f in cmd}
            if not given or not all(_is_number(v) for v in given.values()):
                return False
            # fields that were not sent keep their last value
            base = self.manual if self.mode == "manual" else self.cur
            new_mode, new_name = "manual", self.name
            new_manual = {**{f: float(base[f]) for f in FIELDS}, **{f: float(v) for f, v in given.items()}}
        else:
            return False

        self.timeline = None  # a control command overrides --scenario
        self.mode, self.name, self.manual = new_mode, new_name, new_manual
        return True

    def step(self) -> dict:
        """Advance one interval and return the next reading (without vehicle_id / ts)."""
        t = self.t
        self.t += self.interval

        if self.timeline:
            r = build_reading(self.timeline, t % ALL_CYCLE_S if self.loop else t)
            self.cur = {f: float(r[f]) for f in FIELDS}
            return r

        if self.mode == "manual":
            self.cur = dict(self.manual)
            return _format({f: v + random.uniform(-MANUAL_NOISE, MANUAL_NOISE) for f, v in self.manual.items()})

        target = dict(normal_reading(t))
        if self.name == "overheat":
            target["coolant_temp_c"] = COOLANT_PEAK_C - abs(random.gauss(0, 0.3))
        elif self.name == "low_battery":
            target["battery_v"] = BATTERY_FLOOR_V + abs(random.gauss(0, 0.03))
        for f in FIELDS:
            self.cur[f] = _slew(self.cur[f], target[f], SLEW_PER_S[f] * self.interval)
        return _format(self.cur)


def main() -> int:
    p = argparse.ArgumentParser(description="ECU telemetry simulator")
    p.add_argument("--scenario", choices=["normal", "overheat", "low_battery", "all"], default=None,
                   help="run a fixed timeline (default: stay normal and wait for control commands)")
    p.add_argument("--duration", type=float, default=None, help="seconds to run (default: forever)")
    p.add_argument("--interval", type=float, default=1.0, help="seconds between messages (default 1)")
    p.add_argument("--loop", action="store_true", help="repeat the 'all' scenario forever (only with --scenario all)")
    args = p.parse_args()
    if args.loop and args.scenario != "all":
        p.error("--loop only applies to --scenario all")

    commands: queue.Queue = queue.Queue()
    client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="ecu-simulator")

    def on_connect(client, userdata, flags, reason_code, properties):
        if not reason_code.is_failure:
            client.subscribe(config.MQTT_CONTROL_TOPIC, qos=1)  # also after every reconnect

    client.on_connect = on_connect
    client.on_message = lambda c, u, msg: commands.put(msg.payload)
    client.reconnect_delay_set(min_delay=1, max_delay=15)
    try:
        client.connect(config.MQTT_HOST, config.MQTT_PORT)
    except OSError as exc:
        print(f"Cannot connect to MQTT broker at {config.MQTT_HOST}:{config.MQTT_PORT}: {exc}", file=sys.stderr)
        return 1
    client.loop_start()

    sim = Simulator(args.scenario, args.loop, args.interval)
    print(f"Simulator started: {'timeline=' + args.scenario if args.scenario else 'live mode (normal)'} "
          f"telemetry={config.MQTT_TOPIC} control={config.MQTT_CONTROL_TOPIC}")
    tick, info = 0, None
    try:
        while args.duration is None or tick * args.interval < args.duration:
            while not commands.empty():
                payload = commands.get_nowait()
                if sim.handle_command(payload):
                    print(f"[CONTROL] applied: {payload.decode(errors='replace')}", flush=True)
                else:
                    print(f"[CONTROL] ignored invalid command: {payload[:80]!r}", flush=True)
            msg = {"vehicle_id": VEHICLE_ID,
                   "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                   **sim.step()}
            info = client.publish(config.MQTT_TOPIC, json.dumps(msg), qos=1)
            print(f"[{tick:4d}] {json.dumps(msg)}", flush=True)
            tick += 1
            time.sleep(args.interval)
        if info is not None:
            info.wait_for_publish(timeout=5)
    except KeyboardInterrupt:
        print("\nSimulator stopped")
    finally:
        client.loop_stop()
        client.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
