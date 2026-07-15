"""Config flow for Sharp Air Purifier MQTT."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_ACCESSORY_NAME,
    CONF_DEVICE_ID,
    CONF_ENABLE_AIR_QUALITY_SENSOR,
    CONF_ENABLE_HUMIDIFIER,
    CONF_ENABLE_HUMIDITY_SENSOR,
    CONF_ENABLE_TEMPERATURE_SENSOR,
    CONF_REFRESH_INTERVAL,
    CONF_TOPIC_PREFIX,
    DEFAULT_ACCESSORY_NAME,
    DEFAULT_ENABLE_AIR_QUALITY_SENSOR,
    DEFAULT_ENABLE_HUMIDIFIER,
    DEFAULT_ENABLE_HUMIDITY_SENSOR,
    DEFAULT_ENABLE_TEMPERATURE_SENSOR,
    DEFAULT_REFRESH_INTERVAL,
    DEFAULT_TOPIC_PREFIX,
    DOMAIN,
)


class SharpAirPurifierMqttConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a Sharp Air Purifier MQTT config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID].strip()
            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()

            data = {**user_input, CONF_DEVICE_ID: device_id}
            return self.async_create_entry(
                title=user_input.get(CONF_ACCESSORY_NAME) or DEFAULT_ACCESSORY_NAME,
                data=data,
            )

        schema = vol.Schema(
            {
                vol.Optional(CONF_NAME, default="Sharp Air Purifier MQTT"): str,
                vol.Required(CONF_DEVICE_ID): str,
                vol.Optional(CONF_TOPIC_PREFIX, default=DEFAULT_TOPIC_PREFIX): str,
                vol.Optional(CONF_ACCESSORY_NAME, default=DEFAULT_ACCESSORY_NAME): str,
                vol.Optional(
                    CONF_ENABLE_HUMIDITY_SENSOR,
                    default=DEFAULT_ENABLE_HUMIDITY_SENSOR,
                ): bool,
                vol.Optional(
                    CONF_ENABLE_TEMPERATURE_SENSOR,
                    default=DEFAULT_ENABLE_TEMPERATURE_SENSOR,
                ): bool,
                vol.Optional(
                    CONF_ENABLE_AIR_QUALITY_SENSOR,
                    default=DEFAULT_ENABLE_AIR_QUALITY_SENSOR,
                ): bool,
                vol.Optional(
                    CONF_ENABLE_HUMIDIFIER,
                    default=DEFAULT_ENABLE_HUMIDIFIER,
                ): bool,
                vol.Optional(
                    CONF_REFRESH_INTERVAL,
                    default=DEFAULT_REFRESH_INTERVAL,
                ): vol.All(vol.Coerce(int), vol.Range(min=0)),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Create the options flow."""
        return SharpAirPurifierMqttOptionsFlow(config_entry)


class SharpAirPurifierMqttOptionsFlow(config_entries.OptionsFlow):
    """Handle options for Sharp Air Purifier MQTT."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize the options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage integration options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data = {**self._config_entry.data, **self._config_entry.options}
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_REFRESH_INTERVAL,
                    default=data.get(CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=0)),
                vol.Optional(
                    CONF_ENABLE_HUMIDITY_SENSOR,
                    default=data.get(
                        CONF_ENABLE_HUMIDITY_SENSOR,
                        DEFAULT_ENABLE_HUMIDITY_SENSOR,
                    ),
                ): bool,
                vol.Optional(
                    CONF_ENABLE_TEMPERATURE_SENSOR,
                    default=data.get(
                        CONF_ENABLE_TEMPERATURE_SENSOR,
                        DEFAULT_ENABLE_TEMPERATURE_SENSOR,
                    ),
                ): bool,
                vol.Optional(
                    CONF_ENABLE_AIR_QUALITY_SENSOR,
                    default=data.get(
                        CONF_ENABLE_AIR_QUALITY_SENSOR,
                        DEFAULT_ENABLE_AIR_QUALITY_SENSOR,
                    ),
                ): bool,
                vol.Optional(
                    CONF_ENABLE_HUMIDIFIER,
                    default=data.get(CONF_ENABLE_HUMIDIFIER, DEFAULT_ENABLE_HUMIDIFIER),
                ): bool,
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
