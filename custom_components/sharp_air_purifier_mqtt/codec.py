"""Payload parsing and generation for Sharp air purifiers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .const import (
    PRESET_AUTO,
    PRESET_HIGH,
    PRESET_MEDIUM,
    PRESET_NIGHT,
    PRESET_POLLEN,
    PRESET_REALIZE,
    PRESET_SILENT,
)

AIRFLOW_TO_OPERATION_MODE = {
    "auto": PRESET_AUTO,
    "1": PRESET_SILENT,
    "4": PRESET_MEDIUM,
    "8": PRESET_HIGH,
}

OPERATION_MODE_TO_BYTE = {
    PRESET_AUTO: 0x10,
    PRESET_NIGHT: 0x11,
    PRESET_POLLEN: 0x13,
    PRESET_SILENT: 0x14,
    PRESET_MEDIUM: 0x15,
    PRESET_HIGH: 0x16,
    "ai_auto": 0x20,
    PRESET_REALIZE: 0x40,
}

OPERATION_MODES = {value: key for key, value in OPERATION_MODE_TO_BYTE.items()}


@dataclass
class ParsedUnknownProperties:
    """Derived values from Sharp unknown MQTT properties."""

    temperature_c: float | None = None
    humidity_percent: float | None = None
    dust: int | None = None
    pm25: int | None = None
    smell: int | None = None
    pci_sensor: int | None = None
    filter_usage: int | None = None
    operation_mode: str | None = None
    humidifier_enabled: bool | None = None
    raw: dict[str, Any] = field(default_factory=dict)


def normalize_hex_payload(raw_payload: str | bytes | None) -> str | None:
    """Normalize a hex payload."""
    if raw_payload is None:
        return None

    text = (
        raw_payload.decode() if isinstance(raw_payload, bytes) else str(raw_payload)
    ).strip().lower()
    if text.startswith("0x"):
        text = text[2:]
    text = "".join(text.split())

    if len(text) % 2 != 0:
        return None
    if not text or any(char not in "0123456789abcdef" for char in text):
        return None
    return text


def payload_to_bytes(raw_payload: str | bytes | None) -> bytes | None:
    """Convert a hex payload to bytes."""
    hex_payload = normalize_hex_payload(raw_payload)
    if hex_payload is None:
        return None
    return bytes.fromhex(hex_payload)


def u16be(data: bytes, index: int) -> int | None:
    """Read an unsigned 16-bit big-endian value."""
    if index + 1 >= len(data):
        return None
    return (data[index] << 8) | data[index + 1]


def get_byte(data: bytes, index: int) -> int | None:
    """Read a byte."""
    if index < 0 or index >= len(data):
        return None
    return data[index]


def parse_humidifier_payload(raw_payload: str | bytes | None) -> bool | None:
    """Parse the humidifier enabled state."""
    if raw_payload is None:
        return None

    text = (
        raw_payload.decode() if isinstance(raw_payload, bytes) else str(raw_payload)
    ).strip().lower()
    if text in {"true", "on", "1"}:
        return True
    if text in {"false", "off", "0"}:
        return False

    data = payload_to_bytes(raw_payload)
    if data and len(data) >= 16:
        return data[15] == 0xFF
    return None


def parse_unknown_properties(raw_map: dict[str, str | None]) -> ParsedUnknownProperties:
    """Parse known values from Sharp unknown properties."""
    result = ParsedUnknownProperties(raw={key: value for key, value in raw_map.items()})

    f1 = payload_to_bytes(raw_map.get("unknown_F1"))
    if f1:
        if len(f1) >= 5:
            result.temperature_c = int.from_bytes(f1[3:4], "big", signed=True)
            result.humidity_percent = f1[4]
        if len(f1) >= 17:
            result.pci_sensor = u16be(f1, 15)
        if len(f1) >= 25:
            result.filter_usage = int.from_bytes(f1[21:25], "big", signed=False)
        if len(f1) >= 29:
            result.pm25 = f1[28]
        if len(f1) >= 31:
            result.dust = u16be(f1, 29)
        if len(f1) >= 33:
            result.smell = u16be(f1, 31)

    f2 = payload_to_bytes(raw_map.get("unknown_F2"))
    humidifier_from_f2 = None
    if f2:
        humidifier_mode = get_byte(f2, 24)
        if humidifier_mode is not None:
            humidifier_from_f2 = (humidifier_mode & 0x80) == 0x80

    f3 = payload_to_bytes(raw_map.get("unknown_F3"))
    if f3:
        humidifier_byte = get_byte(f3, 15)
        if humidifier_byte is not None:
            result.humidifier_enabled = humidifier_byte == 0xFF
        mode_byte = get_byte(f3, 4)
        if mode_byte is not None:
            result.operation_mode = OPERATION_MODES.get(mode_byte, f"0x{mode_byte:02x}")

    if result.humidifier_enabled is None:
        result.humidifier_enabled = humidifier_from_f2

    return result


def build_humidifier_set_payload(on: bool) -> str:
    """Build a Sharp humidifier set payload."""
    data = bytearray.fromhex("000900000000000000000000000000000000000000000000000000")
    data[15] = 0xFF if on else 0x00
    return data.hex()


def build_operation_mode_set_payload(
    mode: str, humidifier_enabled: bool | None
) -> str | None:
    """Build a Sharp operation mode set payload."""
    mode_byte = OPERATION_MODE_TO_BYTE.get(mode)
    if mode_byte is None:
        return None

    data = bytearray.fromhex("010100000000000000000000000000000000000000000000000000")
    data[4] = mode_byte
    data[15] = 0xFF if humidifier_enabled else 0x00
    data[26] = 0xF0
    return data.hex()


def airflow_to_operation_mode(airflow: str | None) -> str | None:
    """Map echonetlite2mqtt airflow payload to an operation mode."""
    if airflow is None:
        return None
    return AIRFLOW_TO_OPERATION_MODE.get(str(airflow).strip().lower())


def mode_to_percentage(mode: str | None) -> int:
    """Map operation mode to a fan percentage."""
    if mode in {PRESET_SILENT, PRESET_NIGHT}:
        return 25
    if mode in {PRESET_MEDIUM, PRESET_POLLEN}:
        return 60
    return 100


def percentage_to_airflow(percentage: int) -> str:
    """Map fan percentage to Sharp airflow level."""
    if percentage <= 33:
        return "1"
    if percentage <= 75:
        return "4"
    return "8"
