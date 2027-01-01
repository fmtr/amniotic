# Switch to the new Amniotic add-on

**You can keep your recordings, themes and dashboard controls.** You're just changing where Home Assistant gets updates. If you use Docker, there's nothing to do.

1. [Open the old copy][addon-old], turn off **Start on boot** and **Watchdog**, then **Stop** it.
2. [Add the new repository][addon-install], then [install the new copy][addon-stable]. If you changed any settings or ports, copy them over before you press **Start**.
3. Once everything sounds right, [uninstall the old copy][addon-old].

## Why switch?

I added Home Assistant support as an afterthought. A few updates broke because I couldn't test the installation until you got the update too. The new repository lets me try each build first, so you only get stable releases.

--8<-- "docs/addon-links.hidden.md"
