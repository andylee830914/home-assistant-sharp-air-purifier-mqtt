"""Constants for Sharp Air Purifier MQTT."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "sharp_air_purifier_mqtt"

PLATFORMS = [Platform.BINARY_SENSOR, Platform.FAN, Platform.HUMIDIFIER, Platform.SENSOR]

CONF_ACCESSORY_NAME = "accessory_name"
CONF_DEVICE_ID = "device_id"
CONF_ENABLE_AIR_QUALITY_SENSOR = "enable_air_quality_sensor"
CONF_ENABLE_HUMIDIFIER = "enable_humidifier"
CONF_ENABLE_HUMIDITY_SENSOR = "enable_humidity_sensor"
CONF_ENABLE_TEMPERATURE_SENSOR = "enable_temperature_sensor"
CONF_REFRESH_INTERVAL = "refresh_interval_seconds"
CONF_TOPIC_PREFIX = "topic_prefix"

DEFAULT_ACCESSORY_NAME = "Sharp Air Purifier"
DEFAULT_ENABLE_AIR_QUALITY_SENSOR = False
DEFAULT_ENABLE_HUMIDIFIER = True
DEFAULT_ENABLE_HUMIDITY_SENSOR = True
DEFAULT_ENABLE_TEMPERATURE_SENSOR = False
DEFAULT_REFRESH_INTERVAL = 60
DEFAULT_TOPIC_PREFIX = "echonetlite2mqtt/elapi/v2/devices"

PRESET_AUTO = "auto"
PRESET_NIGHT = "night"
PRESET_POLLEN = "pollen"
PRESET_REALIZE = "realize"
PRESET_SILENT = "silent"
PRESET_MEDIUM = "medium"
PRESET_HIGH = "high"

PRESET_MODES = [
    PRESET_AUTO,
    PRESET_NIGHT,
    PRESET_POLLEN,
    PRESET_REALIZE,
    PRESET_SILENT,
    PRESET_MEDIUM,
    PRESET_HIGH,
]
