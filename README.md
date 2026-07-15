# Sharp Air Purifier MQTT

Home Assistant custom integration for Sharp air purifiers exposed by
`echonetlite2mqtt`.

This integration uses Home Assistant's built-in MQTT integration. Configure the
MQTT broker in Home Assistant first, then add this integration with your
`echonetlite2mqtt` device ID.

## Requirements

- Home Assistant with the built-in MQTT integration configured
- A running `echonetlite2mqtt` instance
- MQTT topics shaped like:

```text
echonetlite2mqtt/elapi/v2/devices/<deviceId>/properties/...
```

## HACS Install

Until this is published as a default HACS repository, add it as a custom
repository:

1. Open HACS.
2. Go to `Integrations`.
3. Open the menu and choose `Custom repositories`.
4. Add this repository URL.
5. Select category `Integration`.
6. Install `Sharp Air Purifier MQTT`.
7. Restart Home Assistant.

Then add it from:

```text
Settings -> Devices & services -> Add integration -> Sharp Air Purifier MQTT
```

## Publishing Checklist

Before sharing the repository:

1. Replace `OWNER` in `custom_components/sharp_air_purifier_mqtt/manifest.json`
   with the real GitHub owner or organization.
2. Push this directory as its own GitHub repository.
3. Create a release tag, for example `v0.1.0`.
4. Ask testers to add the repository URL in HACS as category `Integration`.

## Manual Install

Copy:

```text
custom_components/sharp_air_purifier_mqtt
```

to:

```text
config/custom_components/sharp_air_purifier_mqtt
```

Restart Home Assistant, then add the integration from Devices & services.

## Entities

- `fan`: air purifier power, manual speed, and presets
- `humidifier`: humidifier on/off control
- `sensor`: humidity, temperature, PM2.5, dust, smell, PCI sensor, filter usage

## Configuration

| Field | Default | Description |
| --- | --- | --- |
| `device_id` | required | `echonetlite2mqtt` device ID. |
| `topic_prefix` | `echonetlite2mqtt/elapi/v2/devices` | Topic prefix before the device ID. |
| `accessory_name` | `Sharp Air Purifier` | Home Assistant device name. |
| `enable_humidity_sensor` | `true` | Create humidity sensor from `unknown_F1`. |
| `enable_temperature_sensor` | `false` | Create temperature sensor from `unknown_F1`. |
| `enable_air_quality_sensor` | `false` | Create PM2.5 and related air quality sensors from `unknown_F1`. |
| `enable_humidifier` | `true` | Create humidifier on/off control. |
| `refresh_interval_seconds` | `60` | Request `unknown_F1` on this interval. Set `0` to disable polling. |

After setup, change polling and optional entities from:

```text
Settings -> Devices & services -> Sharp Air Purifier MQTT -> Configure
```

## MQTT Mapping

| Action | MQTT topic |
| --- | --- |
| Air purifier power | `<base>/properties/operationStatus/set` |
| Operation mode / fan preset | `<base>/properties/unknown_F3/set` |
| Humidifier on/off | `<base>/properties/unknown_F3/set` |

The MQTT broker itself is not configured here. It is provided by Home
Assistant's built-in MQTT integration.
