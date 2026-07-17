"""Sensor platform for Sharp Air Purifier MQTT."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
    PERCENTAGE,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .codec import normalize_hex_payload, payload_to_bytes
from .entity import SharpAirPurifierMqttEntity
from .hub import SharpAirPurifierMqttHub


@dataclass(frozen=True, kw_only=True)
class SharpSensorEntityDescription(SensorEntityDescription):
    """Describe a Sharp sensor."""

    value_fn: Callable[[SharpAirPurifierMqttHub], int | float | str | None]
    enabled_fn: Callable[[SharpAirPurifierMqttHub], bool] = lambda hub: True
    attrs_fn: Callable[[SharpAirPurifierMqttHub], dict[str, Any]] | None = None


def _unknown_f2_raw(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return the latest unknown_F2 raw payload."""
    return hub.state.unknown_raw.get("unknown_F2")


def _unknown_f2_bytes(hub: SharpAirPurifierMqttHub) -> bytes | None:
    """Return the latest unknown_F2 payload as bytes."""
    return payload_to_bytes(_unknown_f2_raw(hub))


def _unknown_f2_byte_19_hex(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return unknown_F2 byte 19 as hex."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 19:
        return None
    return f"0x{data[19]:02x}"


def _unknown_f2_byte_20_hex(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return unknown_F2 byte 20 as hex."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 20:
        return None
    return f"0x{data[20]:02x}"


def _unknown_f2_light_state(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return the observed light state from unknown_F2 byte 20."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 20:
        return None

    value = data[20]
    if value == 0x00:
        return "off"
    if value == 0xFF:
        return "on"
    return f"unknown_0x{value:02x}"


def _unknown_f2_humidifier_state(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return the humidifier state from unknown_F2 byte 24."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 24:
        return None

    value = data[24]
    if value == 0x00:
        return "off"
    if value == 0x80:
        return "idle"
    if value == 0x81:
        return "humidifying"
    if value == 0x82:
        return "no_water"
    return f"unknown_0x{value:02x}"


def _unknown_f2_water_tank_signal(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return the water tank signal from unknown_F2 byte 19."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 19:
        return None

    value = data[19]
    if value == 0x00:
        return "low"
    if value == 0xFF:
        return "ok"
    return f"unknown_0x{value:02x}"


def _unknown_f2_filter_bit(hub: SharpAirPurifierMqttHub) -> int | None:
    """Return the observed filter flag from unknown_F2 byte 23."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 23:
        return None
    return data[23]


def _unknown_f2_filter_state(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return the filter state from unknown_F2 byte 23."""
    value = _unknown_f2_filter_bit(hub)
    if value is None:
        return None
    if value == 0x00:
        return "ok"
    if value == 0x01:
        return "needs_cleaning"
    return f"unknown_0x{value:02x}"


def _unknown_f2_attrs(hub: SharpAirPurifierMqttHub) -> dict[str, Any]:
    """Return detailed unknown_F2 breakdown for analysis."""
    raw = _unknown_f2_raw(hub)
    normalized = normalize_hex_payload(raw)
    data = _unknown_f2_bytes(hub)
    attrs: dict[str, Any] = {
        "raw_payload": raw,
        "normalized_hex": normalized,
    }
    if data is None:
        attrs["parse_error"] = raw is not None
        return attrs

    byte_hex = [f"{byte:02x}" for byte in data]
    attrs.update(
        {
            "byte_count": len(data),
            "bytes_hex": byte_hex,
            "bytes_decimal": list(data),
            "nonzero_bytes": {
                f"byte_{index:02d}": byte
                for index, byte in enumerate(data)
                if byte != 0
            },
        }
    )

    if len(data) > 19:
        attrs["byte_19_hex"] = _unknown_f2_byte_19_hex(hub)
        attrs["water_tank_signal"] = _unknown_f2_water_tank_signal(hub)
    if len(data) > 18:
        attrs["byte_18_hex"] = f"0x{data[18]:02x}"
    if len(data) > 20:
        attrs["byte_20_hex"] = _unknown_f2_byte_20_hex(hub)
        attrs["observed_light_state"] = _unknown_f2_light_state(hub)
    if len(data) > 21:
        attrs["byte_21_hex"] = f"0x{data[21]:02x}"
    if len(data) > 23:
        attrs["byte_23_hex"] = f"0x{data[23]:02x}"
        attrs["observed_filter_bit"] = _unknown_f2_filter_bit(hub)
        attrs["filter_state"] = _unknown_f2_filter_state(hub)
    if len(data) > 24:
        attrs["byte_24_hex"] = f"0x{data[24]:02x}"
        attrs["humidifier_state"] = _unknown_f2_humidifier_state(hub)
        attrs["humidifier_enabled"] = bool(data[24] & 0x80)
        attrs["humidifying"] = bool(data[24] & 0x01)
        attrs["no_water"] = bool(data[24] & 0x02)
    if len(data) > 0:
        attrs["byte_00_hex"] = f"0x{data[0]:02x}"
    if len(data) > 1:
        attrs["byte_01_hex"] = f"0x{data[1]:02x}"

    return attrs


SENSORS: tuple[SharpSensorEntityDescription, ...] = (
    SharpSensorEntityDescription(
        key="humidity",
        name="Humidity",
        translation_key="humidity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda hub: hub.state.humidity,
        enabled_fn=lambda hub: hub.enable_humidity_sensor,
    ),
    SharpSensorEntityDescription(
        key="temperature",
        name="Temperature",
        translation_key="temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda hub: hub.state.temperature,
        enabled_fn=lambda hub: hub.enable_temperature_sensor,
    ),
    SharpSensorEntityDescription(
        key="pm25",
        name="PM2.5",
        translation_key="pm25",
        native_unit_of_measurement=CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda hub: hub.state.pm25,
        enabled_fn=lambda hub: hub.enable_air_quality_sensor,
    ),
    SharpSensorEntityDescription(
        key="dust",
        name="Dust",
        translation_key="dust",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda hub: hub.state.dust,
        enabled_fn=lambda hub: hub.enable_air_quality_sensor,
    ),
    SharpSensorEntityDescription(
        key="smell",
        name="Smell",
        translation_key="smell",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda hub: hub.state.smell,
        enabled_fn=lambda hub: hub.enable_air_quality_sensor,
    ),
    SharpSensorEntityDescription(
        key="pci_sensor",
        name="PCI Sensor",
        translation_key="pci_sensor",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda hub: hub.state.pci_sensor,
        enabled_fn=lambda hub: hub.enable_air_quality_sensor,
    ),
    SharpSensorEntityDescription(
        key="filter_usage",
        name="Filter Usage",
        translation_key="filter_usage",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda hub: hub.state.filter_usage,
        enabled_fn=lambda hub: hub.enable_air_quality_sensor,
    ),
    SharpSensorEntityDescription(
        key="unknown_f2_raw",
        name="Unknown F2 Raw",
        translation_key="unknown_f2_raw",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_unknown_f2_raw,
        attrs_fn=_unknown_f2_attrs,
    ),
    SharpSensorEntityDescription(
        key="unknown_f2_water_tank_signal",
        name="Water Tank Signal",
        translation_key="unknown_f2_water_tank_signal",
        value_fn=_unknown_f2_water_tank_signal,
    ),
    SharpSensorEntityDescription(
        key="unknown_f2_humidifier_state",
        name="Humidifier State",
        translation_key="unknown_f2_humidifier_state",
        value_fn=_unknown_f2_humidifier_state,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    hub: SharpAirPurifierMqttHub = entry.runtime_data
    async_add_entities(
        [
            SharpAirPurifierSensor(hub, description)
            for description in SENSORS
            if description.enabled_fn(hub)
        ]
    )


class SharpAirPurifierSensor(SharpAirPurifierMqttEntity, SensorEntity):
    """Sharp air purifier sensor."""

    entity_description: SharpSensorEntityDescription

    def __init__(
        self,
        hub: SharpAirPurifierMqttHub,
        description: SharpSensorEntityDescription,
    ) -> None:
        """Initialize a sensor."""
        super().__init__(hub, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | float | str | None:
        """Return sensor value."""
        return self.entity_description.value_fn(self.hub)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra sensor attributes."""
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.hub)
