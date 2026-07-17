# Sharp Air Purifier MQTT

Home Assistant integration for Sharp air purifiers that directly controls the
device using the local ECHONET Lite protocol through
[`echonetlite2mqtt`](https://github.com/banban525/echonetlite2mqtt).

It does not use or require the Sharp COCORO Air API, cloud credentials, or
cloud polling. The integration uses Home Assistant's built-in MQTT
integration, so configure the MQTT broker in Home Assistant first, then add
this integration with your `echonetlite2mqtt` device ID.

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
- `humidifier`: humidifier on/off control, with action derived from `unknown_F2`
- `binary_sensor`: room light state and filter cleaning warning from `unknown_F2`
- `sensor`: humidity, temperature, PM2.5, dust, smell, PCI sensor, filter usage,
  water tank signal, humidifier state, and diagnostic `unknown_F2` raw payload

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
| `refresh_interval_seconds` | `60` | Request `unknown_F1` and `unknown_F2` on this interval. Set `0` to disable polling. |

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

## F2 sensors

The integration creates formal sensors from `unknown_F2` for testing. The raw
payload remains a diagnostic entity for troubleshooting:

| Sensor | Description |
| --- | --- |
| Unknown F2 Raw | Latest raw `unknown_F2` payload. Attributes include normalized hex, byte list, non-zero bytes, selected byte hex values, water tank signal, light state, filter bit, and humidifier state. |
| Water Tank Signal | Water tank signal from byte 19: `ok` for `0xff`, `low` for `0x00`, otherwise `unknown_0x..`. |
| Light State | Binary sensor from byte 20, useful for detecting whether the room light is on: `off` for `0x00`, `on` for `0xff`. |
| Filter State | Binary problem sensor from byte 23: `off` for `0x00`, `on` for `0x01` / needs cleaning. |
| Humidifier State | Humidifier state from byte 24: `off` for `0x00`, `idle` for `0x80`, `humidifying` for `0x81`, `no_water` for `0x82`, otherwise `unknown_0x..`. |

The humidifier entity uses the same byte 24 state for its action:
`humidifying` maps to Home Assistant's humidifying action, while `idle` and
`no_water` map to idle. The raw F2 humidifier state is also exposed as the
humidifier attribute `f2_humidifier_state`.
