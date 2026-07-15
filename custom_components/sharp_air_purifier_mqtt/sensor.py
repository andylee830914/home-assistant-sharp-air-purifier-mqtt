"""Sensor platform for Sharp Air Purifier MQTT."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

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
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import SharpAirPurifierMqttEntity
from .hub import SharpAirPurifierMqttHub


@dataclass(frozen=True, kw_only=True)
class SharpSensorEntityDescription(SensorEntityDescription):
    """Describe a Sharp sensor."""

    value_fn: Callable[[SharpAirPurifierMqttHub], int | float | None]
    enabled_fn: Callable[[SharpAirPurifierMqttHub], bool] = lambda hub: True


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
    def native_value(self) -> int | float | None:
        """Return sensor value."""
        return self.entity_description.value_fn(self.hub)
