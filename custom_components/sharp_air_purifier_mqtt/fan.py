"""Fan platform for Sharp Air Purifier MQTT."""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import PRESET_AUTO, PRESET_MODES
from .entity import SharpAirPurifierMqttEntity
from .hub import SharpAirPurifierMqttHub


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the fan platform."""
    hub: SharpAirPurifierMqttHub = entry.runtime_data
    async_add_entities([SharpAirPurifierFan(hub)])


class SharpAirPurifierFan(SharpAirPurifierMqttEntity, FanEntity):
    """Sharp air purifier fan entity."""

    _attr_name = None
    _attr_supported_features = (
        FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
        | FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
    )

    def __init__(self, hub: SharpAirPurifierMqttHub) -> None:
        """Initialize the fan entity."""
        super().__init__(hub, "fan")

    @property
    def is_on(self) -> bool:
        """Return true if the purifier is on."""
        return self.hub.state.operation_status

    @property
    def percentage(self) -> int:
        """Return current fan percentage."""
        return self.hub.state.percentage

    @property
    def speed_count(self) -> int:
        """Return number of supported manual speeds."""
        return 3

    @property
    def preset_mode(self) -> str | None:
        """Return current preset mode."""
        return self.hub.state.operation_mode or PRESET_AUTO

    @property
    def preset_modes(self) -> list[str]:
        """Return available preset modes."""
        return PRESET_MODES

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn the purifier on."""
        await self.hub.async_set_power(True)
        if preset_mode is not None:
            await self.hub.async_set_operation_mode(preset_mode)
        elif percentage is not None:
            await self.hub.async_set_percentage(percentage)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the purifier off."""
        await self.hub.async_set_power(False)

    async def async_set_percentage(self, percentage: int) -> None:
        """Set fan speed percentage."""
        if percentage <= 0:
            await self.async_turn_off()
            return
        if not self.is_on:
            await self.hub.async_set_power(True)
        await self.hub.async_set_percentage(percentage)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set fan preset mode."""
        if not self.is_on:
            await self.hub.async_set_power(True)
        await self.hub.async_set_operation_mode(preset_mode)
