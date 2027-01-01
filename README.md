# Octo4a for Home Assistant

A custom Home Assistant integration for OctoPrint running on
[octo4a](https://github.com/feelfreelinux/octo4a) (Android), talking
straight to OctoPrint's HTTP API.

Home Assistant's built-in OctoPrint integration requires the OctoPrint
Discovery plugin's UPnP UUID to set up, and crashes with
`AttributeError: 'NoneType' object has no attribute 'upnp_uuid'` when
discovery is unavailable — which is the case on octo4a. This integration
skips discovery entirely: host + API key, direct HTTP polling. No MQTT
broker needed either.

## Entities

- **Camera** — snapshot + MJPEG stream from OctoPrint's webcam settings
  (falls back to `/webcam/?action=snapshot|stream`)
- **Sensors** — print status, current file name, print progress %,
  estimated finish time, time remaining, print time, nozzle/bed actual
  and target temperatures
- **Binary sensors** — printing, paused, printer connected, printer error
- **Buttons** — start print (starts the file selected in OctoPrint),
  pause, resume, cancel. Buttons enable/disable based on printer state.

Polls every 10 seconds.

## Install (HA Container / Core)

1. Copy `custom_components/octo4a/` into your HA config directory so you
   have `<config>/custom_components/octo4a/`, or add this repo to HACS
   as a custom repository (category: Integration).
2. Restart Home Assistant.
3. In OctoPrint, create an application key: **Settings → Application
   Keys**, app name e.g. `Home Assistant`, pick your user, generate.
   (The global API key under Settings → API also works.)
4. In HA: **Settings → Devices & services → Add integration → Octo4a**.
   Host = LAN IP of the octo4a device, port `5000`, paste the key.

Tips:

- Give the octo4a device a DHCP reservation / static IP so the host
  doesn't change.
- Disable battery optimization for octo4a on Android, or Android will
  eventually kill OctoPrint in the background.
- Start print starts the currently selected file in OctoPrint — select
  the file there first.
- Estimated finish time is `now + printTimeLeft` while printing; while
  paused it's unknown (pause length is unknowable), so it clears.

## Development

```sh
python -m pytest tests -q
```

CI runs Hassfest, HACS validation, and the unit tests.
