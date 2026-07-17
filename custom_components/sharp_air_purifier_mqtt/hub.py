"""MQTT hub for Sharp Air Purifier MQTT."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta
import json
import logging
from typing import Any

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval

from .codec import (
    airflow_to_operation_mode,
    build_humidifier_set_payload,
    build_operation_mode_set_payload,
    parse_humidifier_payload,
    parse_unknown_properties,
    percentage_to_airflow,
)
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
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class SharpState:
    """State exposed by the Sharp air purifier."""

    operation_status: bool = False
    airflow: str = "auto"
    percentage: int = 100
    humidity: float | None = None
    temperature: float | None = None
    operation_mode: str | None = None
    pci_sensor: int | None = None
    filter_usage: int | None = None
    dust: int | None = None
    smell: int | None = None
    pm25: int | None = None
    humidifier_enabled: bool = False
    humidifier_raw: str | None = None
    unknown_raw: dict[str, str | None] = field(
        default_factory=lambda: {
            "unknown_F1": None,
            "unknown_F2": None,
            "unknown_F3": None,
            "unknown_FC": None,
            "unknown_FD": None,
        }
    )


@dataclass
class SharpTopics:
    """MQTT topics used by echonetlite2mqtt."""

    operation_status_state: str
    operation_status_set: str
    airflow_state: str
    airflow_set: str
    all_properties_state: str
    unknown_f1_state: str
    unknown_f2_state: str
    humidifier_state: str
    humidifier_set: str
    unknown_fc_state: str
    unknown_fd_state: str


class SharpAirPurifierMqttHub:
    """Manage MQTT subscriptions and commands."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the hub."""
        self.hass = hass
        self.entry = entry
        self.state = SharpState()
        self._unsubscribers: list[CALLBACK_TYPE] = []
        self._listeners: list[Callable[[], None]] = []

        data = {**entry.data, **entry.options}
        self.device_id = data[CONF_DEVICE_ID]
        self.name = data.get(CONF_ACCESSORY_NAME, DEFAULT_ACCESSORY_NAME)
        self.topic_prefix = data.get(CONF_TOPIC_PREFIX, DEFAULT_TOPIC_PREFIX).rstrip("/")
        self.refresh_interval = data.get(CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL)
        self.enable_humidity_sensor = data.get(
            CONF_ENABLE_HUMIDITY_SENSOR, DEFAULT_ENABLE_HUMIDITY_SENSOR
        )
        self.enable_temperature_sensor = data.get(
            CONF_ENABLE_TEMPERATURE_SENSOR, DEFAULT_ENABLE_TEMPERATURE_SENSOR
        )
        self.enable_air_quality_sensor = data.get(
            CONF_ENABLE_AIR_QUALITY_SENSOR, DEFAULT_ENABLE_AIR_QUALITY_SENSOR
        )
        self.enable_humidifier = data.get(
            CONF_ENABLE_HUMIDIFIER, DEFAULT_ENABLE_HUMIDIFIER
        )

        base = f"{self.topic_prefix}/{self.device_id}"
        self.topics = SharpTopics(
            operation_status_state=f"{base}/properties/operationStatus",
            operation_status_set=f"{base}/properties/operationStatus/set",
            airflow_state=f"{base}/properties/airFlowLevel",
            airflow_set=f"{base}/properties/airFlowLevel/set",
            all_properties_state=f"{base}/properties/+",
            unknown_f1_state=f"{base}/properties/unknown_F1",
            unknown_f2_state=f"{base}/properties/unknown_F2",
            humidifier_state=f"{base}/properties/unknown_F3",
            humidifier_set=f"{base}/properties/unknown_F3/set",
            unknown_fc_state=f"{base}/properties/unknown_FC",
            unknown_fd_state=f"{base}/properties/unknown_FD",
        )

    @property
    def device_info(self) -> dict[str, Any]:
        """Return Home Assistant device info."""
        return {
            "identifiers": {("sharp_air_purifier_mqtt", self.device_id)},
            "manufacturer": "Sharp",
            "name": self.name,
            "model": "Air purifier via echonetlite2mqtt",
        }

    async def async_setup(self) -> None:
        """Set up MQTT subscriptions."""
        await mqtt.async_wait_for_mqtt_client(self.hass)
        topics = [
            self.topics.operation_status_state,
            self.topics.airflow_state,
            self.topics.all_properties_state,
        ]

        for topic in topics:
            unsub = await mqtt.async_subscribe(self.hass, topic, self._message_received)
            self._unsubscribers.append(unsub)

        if self.refresh_interval > 0:
            self._unsubscribers.append(
                async_track_time_interval(
                    self.hass,
                    self._handle_refresh_interval,
                    timedelta(seconds=self.refresh_interval),
                )
            )

        await self.async_request_refresh()

    async def async_unload(self) -> None:
        """Unload MQTT subscriptions and timers."""
        while self._unsubscribers:
            self._unsubscribers.pop()()
        self._listeners.clear()

    def async_add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        """Add a state listener."""
        self._listeners.append(listener)

        def remove_listener() -> None:
            self._listeners.remove(listener)

        return remove_listener

    @callback
    def _notify_listeners(self) -> None:
        """Notify entities about a state update."""
        for listener in self._listeners[:]:
            listener()

    @callback
    def _message_received(self, msg: mqtt.ReceiveMessage) -> None:
        """Handle an MQTT message."""
        payload = (
            msg.payload.decode()
            if isinstance(msg.payload, bytes)
            else str(msg.payload)
        ).strip()
        text = payload.lower()

        if msg.topic == self.topics.operation_status_state:
            self.state.operation_status = text == "true"
        if msg.topic == self.topics.airflow_state:
            self.state.airflow = text

        property_name = self._property_name(msg.topic)
        numeric_value = self._parse_numeric_payload(payload)
        if property_name:
            self._capture_unknown_raw(property_name, payload)
            self._apply_auto_detected_sensor_value(property_name, numeric_value)

        if msg.topic == self.topics.humidifier_state:
            self.state.humidifier_raw = payload
            humidifier_enabled = parse_humidifier_payload(payload)
            if humidifier_enabled is not None:
                self.state.humidifier_enabled = humidifier_enabled

        self._derive_air_state()
        self._notify_listeners()

    def _property_name(self, topic: str) -> str | None:
        marker = "/properties/"
        if marker not in topic:
            return None
        raw_name = topic.split(marker, 1)[1]
        if not raw_name or raw_name.endswith(("/set", "/request")):
            return None
        return raw_name

    def _capture_unknown_raw(self, property_name: str, raw_payload: str) -> None:
        key_map = {
            "unknown_f1": "unknown_F1",
            "unknown_f2": "unknown_F2",
            "unknown_f3": "unknown_F3",
            "unknown_fc": "unknown_FC",
            "unknown_fd": "unknown_FD",
        }
        key = key_map.get(property_name.lower())
        if key is None:
            return

        self.state.unknown_raw[key] = raw_payload
        parsed = parse_unknown_properties(self.state.unknown_raw)

        if self.enable_temperature_sensor and parsed.temperature_c is not None:
            self.state.temperature = self._clamp(parsed.temperature_c, -40, 100)
        if self.enable_humidity_sensor and parsed.humidity_percent is not None:
            self.state.humidity = self._clamp(parsed.humidity_percent, 0, 100)
        if parsed.operation_mode is not None:
            self.state.operation_mode = parsed.operation_mode
        if parsed.pci_sensor is not None:
            self.state.pci_sensor = parsed.pci_sensor
        if parsed.filter_usage is not None:
            self.state.filter_usage = parsed.filter_usage
        if parsed.dust is not None:
            self.state.dust = parsed.dust
        if parsed.pm25 is not None:
            self.state.pm25 = parsed.pm25
        if parsed.smell is not None:
            self.state.smell = parsed.smell
        if parsed.humidifier_enabled is not None:
            self.state.humidifier_enabled = parsed.humidifier_enabled

    def _derive_air_state(self) -> None:
        mode = self.state.operation_mode
        if mode in {"silent", "night"}:
            self.state.percentage = 25
            self.state.airflow = "auto"
        elif mode in {"medium", "pollen"}:
            self.state.percentage = 60
            self.state.airflow = "auto"
        elif mode in {"high", "realize", "auto"}:
            self.state.percentage = 100
            self.state.airflow = "auto"

    def _apply_auto_detected_sensor_value(
        self, property_name: str, numeric_value: float | None
    ) -> None:
        if numeric_value is None or not self.enable_humidity_sensor:
            return

        key = "".join(char for char in property_name.lower() if char.isalnum())
        if key in {
            "relativehumidity",
            "humidity",
            "currenthumidity",
            "measuredrelativehumidity",
        }:
            self.state.humidity = self._clamp(numeric_value, 0, 100)

    def _parse_numeric_payload(self, payload: str) -> float | None:
        try:
            return float(payload)
        except ValueError:
            pass

        try:
            data = json.loads(payload)
        except ValueError:
            return None

        queue = [data]
        while queue:
            value = queue.pop(0)
            if isinstance(value, bool):
                continue
            if isinstance(value, int | float):
                return float(value)
            if isinstance(value, str):
                try:
                    return float(value)
                except ValueError:
                    continue
            if isinstance(value, dict):
                queue.extend(value.values())
            elif isinstance(value, list):
                queue.extend(value)
        return None

    async def async_request_refresh(self) -> None:
        """Request current device values."""
        topics = [
            self.topics.operation_status_state,
            self.topics.airflow_state,
            self.topics.unknown_f1_state,
            self.topics.unknown_f2_state,
            self.topics.humidifier_state,
            self.topics.unknown_fc_state,
            self.topics.unknown_fd_state,
        ]
        for topic in topics:
            await self._publish(f"{topic}/request", "")

    @callback
    def _handle_refresh_interval(self, now: Any) -> None:
        """Schedule a periodic refresh."""
        for topic in (self.topics.unknown_f1_state, self.topics.unknown_f2_state):
            self.hass.async_create_task(self._publish(f"{topic}/request", ""))

    async def async_set_power(self, on: bool) -> None:
        """Turn the air purifier on or off."""
        self.state.operation_status = on
        await self._publish(self.topics.operation_status_set, "true" if on else "false")
        self._notify_listeners()

    async def async_set_percentage(self, percentage: int) -> None:
        """Set manual fan percentage."""
        airflow = percentage_to_airflow(percentage)
        mode = airflow_to_operation_mode(airflow)
        if mode is not None:
            await self.async_set_operation_mode(mode)

    async def async_set_operation_mode(self, mode: str) -> None:
        """Set the operation mode."""
        payload = build_operation_mode_set_payload(mode, self.state.humidifier_enabled)
        if payload is None:
            _LOGGER.warning("Unsupported Sharp operation mode: %s", mode)
            return

        self.state.operation_mode = mode
        await self._publish(self.topics.humidifier_set, payload)
        self._derive_air_state()
        self._notify_listeners()

    async def async_set_humidifier(self, on: bool) -> None:
        """Turn humidifier on or off."""
        self.state.humidifier_enabled = on
        await self._publish(self.topics.humidifier_set, build_humidifier_set_payload(on))
        self._notify_listeners()

    async def _publish(self, topic: str, payload: str) -> None:
        """Publish an MQTT payload."""
        await mqtt.async_publish(self.hass, topic, payload, qos=0, retain=False)

    @staticmethod
    def _clamp(value: float, minimum: float, maximum: float) -> float:
        return max(minimum, min(maximum, value))
