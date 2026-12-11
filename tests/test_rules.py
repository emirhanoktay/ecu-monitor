import pytest

import rules


def reading(coolant=90.0, battery=14.0):
    return {"vehicle_id": "ecu1", "ts": "2026-01-01T00:00:00+00:00",
            "rpm": 2000, "coolant_temp_c": coolant, "speed_kmh": 60.0, "battery_v": battery}


def test_normal_reading_has_no_faults():
    assert rules.check_reading(reading()) == []


@pytest.mark.parametrize("coolant,expected", [(110.0, False), (110.1, True), (118.0, True)])
def test_coolant_boundary(coolant, expected):
    names = [f.name for f in rules.check_reading(reading(coolant=coolant))]
    assert ("Engine Overheating" in names) is expected


@pytest.mark.parametrize("battery,expected", [(11.5, False), (11.4, True), (11.0, True)])
def test_battery_boundary(battery, expected):
    names = [f.name for f in rules.check_reading(reading(battery=battery))]
    assert ("Low Battery Voltage" in names) is expected


def test_fault_fields():
    (f,) = rules.check_reading(reading(coolant=115.0))
    assert (f.name, f.code, f.severity) == ("Engine Overheating", "P0217", "critical")
    assert (f.value, f.threshold) == (115.0, 110.0)
    (f,) = rules.check_reading(reading(battery=11.0))
    assert (f.name, f.code, f.severity) == ("Low Battery Voltage", None, "warning")
    assert (f.value, f.threshold) == (11.0, 11.5)


def test_both_faults_together():
    names = {f.name for f in rules.check_reading(reading(coolant=115, battery=11.0))}
    assert names == {"Engine Overheating", "Low Battery Voltage"}
