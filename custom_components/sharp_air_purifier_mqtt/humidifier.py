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

from .entity import SharpAirPurifierMqttEntity
from .hub import SharpAirPurifierMqttHub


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
        return HumidifierAction.HUMIDIFYING

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn humidifier on."""
        await self.hub.async_set_humidifier(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn humidifier off."""
        await self.hub.async_set_humidifier(False)
