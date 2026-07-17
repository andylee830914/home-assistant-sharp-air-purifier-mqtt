"""Humidifier platform for Sharp Air Purifier MQTT."""

from __future__ import annotations

from typing import Any

from homeassistant.components.humidifier import (
    HumidifierAction,
    HumidifierDeviceClass,
    HumidifierEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .codec import payload_to_bytes
from .entity import SharpAirPurifierMqttEntity
from .hub import SharpAirPurifierMqttHub


def _unknown_f2_humidifier_state(hub: SharpAirPurifierMqttHub) -> str | None:
    """Return the humidifier state from unknown_F2 byte 24."""
    data = payload_to_bytes(hub.state.unknown_raw.get("unknown_F2"))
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


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the humidifier platform."""
    hub: SharpAirPurifierMqttHub = entry.runtime_data
    if hub.enable_humidifier:
        async_add_entities([SharpAirPurifierHumidifier(hub)])


class SharpAirPurifierHumidifier(SharpAirPurifierMqttEntity, HumidifierEntity):
    """Sharp humidifier entity."""

    _attr_name = "Humidifier"
    _attr_device_class = HumidifierDeviceClass.HUMIDIFIER

    def __init__(self, hub: SharpAirPurifierMqttHub) -> None:
        """Initialize the humidifier entity."""
        super().__init__(hub, "humidifier")

    @property
    def is_on(self) -> bool:
        """Return true if humidifier is on."""
        return self.hub.state.humidifier_enabled

    @property
    def current_humidity(self) -> float | None:
        """Return current humidity."""
        return self.hub.state.humidity

    @property
    def action(self) -> HumidifierAction | None:
        """Return current humidifier action."""
        if not self.is_on:
            return HumidifierAction.OFF
        humidifier_state = _unknown_f2_humidifier_state(self.hub)
        if humidifier_state == "humidifying":
            return HumidifierAction.HUMIDIFYING
        if humidifier_state in {"idle", "no_water"}:
            return HumidifierAction.IDLE
        return HumidifierAction.HUMIDIFYING

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra humidifier attributes."""
        humidifier_state = _unknown_f2_humidifier_state(self.hub)
        if humidifier_state is None:
            return None
        return {"f2_humidifier_state": humidifier_state}

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn humidifier on."""
        await self.hub.async_set_humidifier(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn humidifier off."""
        await self.hub.async_set_humidifier(False)
