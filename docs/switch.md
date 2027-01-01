# Switch to the new Amniotic add-on

**You can keep your recordings, themes and dashboard controls.** You're just changing where Home Assistant gets updates. If you use Docker, there's nothing to do.

1. [Open the old copy][addon-old], turn off **Start on boot** and **Watchdog**, then **Stop** it.
2. [Add the new repository][addon-install], then [install the new copy][addon-stable]. Copy over any settings or ports you changed, then press **Start**.
3. Try playing a theme from your dashboard. Once everything sounds right, [uninstall the old copy][addon-old]. Turn **Start on boot** and **Watchdog** back on in the new copy if you used them before.

!!! tip "Which copy is which?"
    Both copies look the same in Home Assistant. Use the **old copy** and **new copy** links in the steps above to open the right one.

## Why switch?

I can now test each update in Home Assistant before you get it. The old repository will start offering test builds too. Switch to the new one to keep getting only stable releases.

--8<-- "docs/addon-links.hidden.md"
