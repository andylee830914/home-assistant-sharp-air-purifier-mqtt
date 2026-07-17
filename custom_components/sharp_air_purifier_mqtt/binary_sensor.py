"""Binary sensor platform for Sharp Air Purifier MQTT."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .codec import payload_to_bytes
from .entity import SharpAirPurifierMqttEntity
from .hub import SharpAirPurifierMqttHub


@dataclass(frozen=True, kw_only=True)
class SharpBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describe a Sharp binary sensor."""

    value_fn: Callable[[SharpAirPurifierMqttHub], bool | None]
    attrs_fn: Callable[[SharpAirPurifierMqttHub], dict[str, Any]] | None = None


def _unknown_f2_bytes(hub: SharpAirPurifierMqttHub) -> bytes | None:
    """Return the latest unknown_F2 payload as bytes."""
    return payload_to_bytes(hub.state.unknown_raw.get("unknown_F2"))


def _unknown_f2_light_is_on(hub: SharpAirPurifierMqttHub) -> bool | None:
    """Return room light state from unknown_F2 byte 20."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 20:
        return None

    value = data[20]
    if value == 0x00:
        return False
    if value == 0xFF:
        return True
    return None


def _unknown_f2_filter_needs_cleaning(hub: SharpAirPurifierMqttHub) -> bool | None:
    """Return filter warning state from unknown_F2 byte 23."""
    data = _unknown_f2_bytes(hub)
    if data is None or len(data) <= 23:
        return None

    value = data[23]
    if value == 0x00:
        return False
    if value == 0x01:
        return True
    return None


def _unknown_f2_byte_attrs(index: int) -> Callable[[SharpAirPurifierMqttHub], dict[str, Any]]:
    """Return attributes for an unknown_F2 byte."""

    def attrs(hub: SharpAirPurifierMqttHub) -> dict[str, Any]:
        data = _unknown_f2_bytes(hub)
        if data is None or index >= len(data):
            return {}
        return {"byte_index": index, "byte_hex": f"0x{data[index]:02x}"}

    return attrs


BINARY_SENSORS: tuple[SharpBinarySensorEntityDescription, ...] = (
    SharpBinarySensorEntityDescription(
        key="unknown_f2_light_state",
        name="Light State",
        translation_key="unknown_f2_light_state",
        device_class=BinarySensorDeviceClass.LIGHT,
        value_fn=_unknown_f2_light_is_on,
        attrs_fn=_unknown_f2_byte_attrs(20),
    ),
    SharpBinarySensorEntityDescription(
        key="unknown_f2_filter_state",
        name="Filter State",
        translation_key="unknown_f2_filter_state",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=_unknown_f2_filter_needs_cleaning,
        attrs_fn=_unknown_f2_byte_attrs(23),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensor platform."""
    hub: SharpAirPurifierMqttHub = entry.runtime_data
    async_add_entities(
        [SharpAirPurifierBinarySensor(hub, description) for description in BINARY_SENSORS]
    )


class SharpAirPurifierBinarySensor(SharpAirPurifierMqttEntity, BinarySensorEntity):
    """Sharp air purifier binary sensor."""

    entity_description: SharpBinarySensorEntityDescription

    def __init__(
        self,
        hub: SharpAirPurifierMqttHub,
        description: SharpBinarySensorEntityDescription,
    ) -> None:
        """Initialize a binary sensor."""
        super().__init__(hub, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return binary sensor value."""
        return self.entity_description.value_fn(self.hub)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra binary sensor attributes."""
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.hub)
