"""Base entity for Sharp Air Purifier MQTT."""

from __future__ import annotations

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.entity import DeviceInfo, Entity

from .hub import SharpAirPurifierMqttHub


class SharpAirPurifierMqttEntity(Entity):
    """Base Sharp Air Purifier MQTT entity."""

    _attr_has_entity_name = True

    def __init__(self, hub: SharpAirPurifierMqttHub, key: str) -> None:
        """Initialize the entity."""
        self.hub = hub
        self._attr_unique_id = f"{hub.device_id}_{key}"
        self._attr_device_info = DeviceInfo(**hub.device_info)
        self._remove_listener: CALLBACK_TYPE | None = None

    async def async_added_to_hass(self) -> None:
        """Register for hub updates."""
        self._remove_listener = self.hub.async_add_listener(
            self._handle_hub_update
        )

    async def async_will_remove_from_hass(self) -> None:
        """Unregister from hub updates."""
        if self._remove_listener is not None:
            self._remove_listener()
            self._remove_listener = None

    @callback
    def _handle_hub_update(self) -> None:
        """Handle updated data from the hub."""
        self.async_write_ha_state()
