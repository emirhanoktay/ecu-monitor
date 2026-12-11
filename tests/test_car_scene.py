import car_scene as cs


def reading(rpm=2000, speed=60, temp=90, batt=14.0):
    return {"rpm": rpm, "speed_kmh": speed, "coolant_temp_c": temp, "battery_v": batt}


def test_engine_state_thresholds():
    assert cs.engine_state(99.9) == "ok"
    assert cs.engine_state(100.0) == "warn"
    assert cs.engine_state(110.0) == "warn"          # 110 is not a fault
    assert cs.engine_state(110.1) == "bad"


def test_battery_state_and_headlights():
    assert cs.battery_state(12.1) == "ok" and cs.headlight_level(12.1) == 1.0
    assert cs.battery_state(12.0) == "warn" and cs.headlight_level(12.0) == 1.0
    assert cs.battery_state(11.75) == "warn" and 0.6 < cs.headlight_level(11.75) < 1.0
    assert cs.battery_state(11.5) == "warn" and cs.headlight_level(11.5) == 0.6   # dimmed, not a fault
    assert cs.battery_state(11.4) == "bad" and cs.headlight_level(11.4) < 0.3     # clearly dark
    assert cs.headlight_level(11.0) < cs.headlight_level(11.6) < cs.headlight_level(12.5)


def test_steam_only_above_threshold():
    assert cs.steam_level(90) == 0 and cs.steam_level(110.0) == 0
    assert 0 < cs.steam_level(110.1) < cs.steam_level(118) <= 1.0


def test_shake_and_smoke_grow_with_rpm_and_stop_when_engine_off():
    assert cs.shake_px(0) == 0 and cs.smoke_level(0) == 0
    assert cs.shake_px(800) < cs.shake_px(2000) < cs.shake_px(3000)
    assert cs.smoke_level(800) < cs.smoke_level(2000) < cs.smoke_level(3000)
    assert cs.shake_px(99999) == cs.shake_px(3000)   # clamped


def test_compute_state_and_css_vars():
    s = cs.compute_state(reading(rpm=2800, speed=96, temp=118, batt=11.0), active_faults=[{"name": "x"}])
    assert s["coolant_bad"] and s["battery_bad"] and s["fault"]
    assert s["temp_state"] == "bad" and s["batt_state"] == "bad"
    assert s["temp_pct"] == round((118 - 60) / 70, 3)
    v = cs.css_vars(s)
    for name in ("--speed:96.0", "--rpm:2800", "--temp:118.0", "--battery:11.00", "--steam:", "--head:0.2", "--temp-pct:"):
        assert name in v, name
    assert "fault" in cs.scene_classes(s) and "flicker" in cs.scene_classes(s) and "t-bad" in cs.scene_classes(s)


def test_normal_state_is_calm():
    s = cs.compute_state(reading(), [])
    assert not s["fault"] and s["steam"] == 0 and s["head"] == 1.0
    assert "calm" in cs.scene_classes(s) and "flicker" not in cs.scene_classes(s)


def test_temp_pct_is_clamped():
    assert cs.compute_state(reading(temp=20), [])["temp_pct"] == 0
    assert cs.compute_state(reading(temp=200), [])["temp_pct"] == 1


def test_render_scene_escapes_text_and_keeps_structure():
    s = cs.compute_state(reading(), [{"n": 1}])
    labels = dict(rpm="RPM", speed="Speed", coolant="Coolant", battery="Battery", rpm_u="rpm", kmh="km/h", c="°C", v="V")
    out = cs.render_scene(s, labels, ["<b>x</b> · P0217"], "OK")
    assert "&lt;b&gt;x&lt;/b&gt;" in out and "<b>x</b>" not in out
    for part in ("car-shake", "wheel", "headlamp", "taillamp", "battery-icon", "eng-icon", "thermo-fill", "smoke", "steam", "l-dash"):
        assert part in out
    assert "\n\n" not in out          # no blank lines: would end the markdown HTML block
    assert out.count('class="wheel"') == 2
