# Switching to the new Home Assistant repository

I added Home Assistant support after building Amniotic. I could test the mixer, but I couldn't easily check whether Home Assistant could build and install an update before everyone got it. A few broken releases slipped through that way.

The new repository lets me try updates in Home Assistant first. Switch once to keep getting stable updates. Docker users don't need to change anything.

## Do I need to switch?

Open [the new Amniotic add-on][addon-stable]. If it's already installed and running, you're all set. Otherwise, follow the steps below. The two copies can look identical in the store, so use the links here to tell them apart.

## Switch without losing your setup

1. Open [the old Amniotic add-on][addon-old]. Copy any custom settings and port numbers from **Configuration**. Your themes and recordings live outside the add-on, so leave those files in place.
2. Turn off **Start on boot** and **Watchdog**, then stop the old copy. Don't run both at once.
3. [Add the new repository][addon-install]. Check that the address ends in `#stable` and confirm.
4. [Open the new copy][addon-stable], install it, copy your settings across and start it. Turn **Start on boot** and **Watchdog** back on if you used them before.
5. Check your themes, recordings and dashboard controls. Leave the MQTT device and its entities alone. If something's wrong, stop the new copy and restart the old one.
6. Once you're happy, [uninstall the old copy][addon-old]. You can leave the old repository listed if you can't tell the entries apart.

If you use an automation to monitor add-on updates, check which update entity it watches. Home Assistant may create a new one for the new copy. This is separate from your MQTT controls.

## Add the stable repository

--8<-- "docs/addon-links.hidden.md"
