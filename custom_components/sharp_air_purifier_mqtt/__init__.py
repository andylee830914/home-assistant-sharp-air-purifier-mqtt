"""Sharp Air Purifier MQTT integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PLATFORMS
from .hub import SharpAirPurifierMqttHub

SharpConfigEntry = ConfigEntry[SharpAirPurifierMqttHub]


async def async_setup_entry(hass: HomeAssistant, entry: SharpConfigEntry) -> bool:
    """Set up Sharp Air Purifier MQTT from a config entry."""
    hub = SharpAirPurifierMqttHub(hass, entry)
    await hub.async_setup()

    entry.runtime_data = hub
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = hub
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SharpConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hub = entry.runtime_data
        await hub.async_unload()
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


async def _async_update_listener(
    hass: HomeAssistant, entry: SharpConfigEntry
) -> None:
    """Reload the config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)
