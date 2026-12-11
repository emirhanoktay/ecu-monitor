import json

import pytest

import config
from simulator import FIELDS, Simulator


def cmd(**kw):
    return json.dumps(kw)


def run(sim, seconds):
    r = None
    for _ in range(seconds):
        r = sim.step()
    return r


def test_default_is_normal_and_waits_for_commands():
    r = run(Simulator(), 30)
    assert 85 <= r["coolant_temp_c"] <= 95 and 13.5 <= r["battery_v"] <= 14.4


def test_overheat_command_reaches_118_in_about_10_seconds():
    sim = Simulator()
    run(sim, 5)
    assert sim.handle_command(cmd(mode="scenario", name="overheat"))
    assert run(sim, 3)["coolant_temp_c"] < 118      # still climbing
    r = run(sim, 8)                                  # 11 s after the command
    assert r["coolant_temp_c"] > config.COOLANT_MAX_C
    assert 117 <= r["coolant_temp_c"] <= 118


def test_low_battery_command_drops_to_11v_in_about_10_seconds():
    sim = Simulator()
    run(sim, 5)
    assert sim.handle_command(cmd(mode="scenario", name="low_battery"))
    r = run(sim, 11)
    assert 11.0 <= r["battery_v"] < config.BATTERY_MIN_V


def test_normal_command_returns_smoothly():
    sim = Simulator()
    sim.handle_command(cmd(mode="scenario", name="overheat"))
    run(sim, 12)
    sim.handle_command(cmd(mode="scenario", name="normal"))
    first = sim.step()["coolant_temp_c"]
    assert first > 110                           # not an instant jump back to ~90
    assert run(sim, 12)["coolant_temp_c"] < 96


def test_manual_values_have_small_noise_and_missing_fields_keep_last_value():
    sim = Simulator()
    run(sim, 3)
    assert sim.handle_command(cmd(mode="manual", rpm=5000, coolant_temp_c=115, speed_kmh=80, battery_v=13.0))
    for _ in range(20):
        r = sim.step()
        assert abs(r["coolant_temp_c"] - 115) <= 0.3 + 0.05
        assert abs(r["battery_v"] - 13.0) <= 0.3 + 0.01
        assert abs(r["rpm"] - 5000) <= 1
    assert sim.handle_command(cmd(mode="manual", coolant_temp_c=100))   # only one field
    r = sim.step()
    assert abs(r["coolant_temp_c"] - 100) <= 0.35
    assert abs(r["battery_v"] - 13.0) <= 0.35 and abs(r["speed_kmh"] - 80) <= 0.35


@pytest.mark.parametrize("bad", [
    b"not json", b"[1, 2]", b"null", b"{}", b'{"mode": "fly"}',
    b'{"mode": "scenario"}', b'{"mode": "scenario", "name": "explode"}',
    b'{"mode": "manual"}', b'{"mode": "manual", "rpm": "fast"}',
    b'{"mode": "manual", "rpm": true}', b'{"mode": "manual", "rpm": NaN}',
    b"\xff\xfe",
])
def test_bad_commands_are_ignored_and_do_not_crash(bad):
    sim = Simulator()
    run(sim, 2)
    before = (sim.mode, sim.name, dict(sim.manual))
    assert sim.handle_command(bad) is False
    assert (sim.mode, sim.name, dict(sim.manual)) == before
    assert set(sim.step()) == set(FIELDS)


def test_command_overrides_command_line_timeline():
    sim = Simulator(timeline="all", loop=True)
    sim.step()
    assert sim.timeline == "all"
    sim.handle_command(cmd(mode="scenario", name="normal"))
    assert sim.timeline is None


def test_throttle_to_values():
    from simulator import throttle_to_values
    assert throttle_to_values(0) == (800, 0.0)            # idle, standing still
    assert throttle_to_values(100) == (3000, 120.0)
    assert throttle_to_values(80) == (2560, 96.0)
    assert throttle_to_values(-20) == (800, 0.0)          # clamped
    assert throttle_to_values(250) == (3000, 120.0)
    rpms = [throttle_to_values(p)[0] for p in range(0, 101, 10)]
    assert rpms == sorted(rpms)


def test_throttle_command_keeps_coolant_and_battery():
    from simulator import throttle_to_values
    sim = Simulator()
    sim.handle_command(cmd(mode="scenario", name="overheat"))
    run(sim, 12)                                          # coolant ~118
    rpm, speed = throttle_to_values(80)
    assert sim.handle_command(cmd(mode="manual", rpm=rpm, speed_kmh=speed))
    r = run(sim, 3)
    assert abs(r["speed_kmh"] - 96) <= 0.35 and abs(r["rpm"] - 2560) <= 1
    assert r["coolant_temp_c"] > 117                       # unchanged by the throttle
