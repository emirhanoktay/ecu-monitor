"""Threshold rules. Pure functions: no MQTT, no database, no I/O."""
from dataclasses import dataclass
from typing import Optional

import config


# Stored fault names (always English, also used in e-mails)
FAULT_OVERHEAT = "Engine Overheating"
FAULT_LOW_BATTERY = "Low Battery Voltage"


@dataclass(frozen=True)
class Fault:
    name: str
    code: Optional[str]  # None = this fault has no diagnostic code
    severity: str
    value: float
    threshold: float


def check_reading(reading: dict) -> list[Fault]:
    """Return the list of faults present in one telemetry reading."""
    faults: list[Fault] = []

    coolant = reading["coolant_temp_c"]
    if coolant > config.COOLANT_MAX_C:
        faults.append(
            Fault(FAULT_OVERHEAT, "P0217", "critical", coolant, config.COOLANT_MAX_C)
        )

    battery = reading["battery_v"]
    if battery < config.BATTERY_MIN_V:
        faults.append(
            Fault(FAULT_LOW_BATTERY, None, "warning", battery, config.BATTERY_MIN_V)
        )

    return faults
