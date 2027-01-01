---
weight: -50
---

# Quick Start

The easiest way to get started is with the Home Assistant Add-On.

## Prerequisite: MQTT

!!! tip "Amniotic Requires MQTT"

    Amniotic communicates via MQTT, so you need an MQTT broker set up first. If you don't already have one,
    see [MQTT](install/mqtt.md).

## Install the Add-On

Already using the add-on? [Check whether you need to switch repositories](switch.md).

Use this button to add the Amniotic repository to Home Assistant:

--8<-- "docs/addon-links.hidden.md"

Then, to get running:

1. [Open Amniotic][addon-stable], install it and start it.
2. If you're using a non-default address for Home Assistant on your network (i.e. not
   `homeassistant.local`), set that in the Add-On configuration.
3. Add some audio files to the Home Assistant `/media/Amniotic` directory.
4. Add the [Lovelace Dashboard](install/dashboard.md).

## Usage

With the Add-On and Dashboard installed:

- Keep the Default Theme selected while you're getting started.
- Select a Recording from the dropdown.
- Toggle to Enable the Recording.
- Select a Media Player to stream the Theme to.
- Click Stream to Media Player.
- Your Theme should start playing on your Media Player.
- You can now Enable additional Recordings in the Theme, modify their volume, etc., to create a custom mix.
- Note: there's also a Current Theme URL, for if you want to manually paste stream to a non-HA player, like a phone or something.
