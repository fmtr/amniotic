---
weight: 30
---

# Docker

The [Amniotic Docker image](https://hub.docker.com/r/fmtr/amniotic) can run on a NAS or home server. Use the Compose example below and replace `<ip_or_hostname>` with the Docker host's LAN address or hostname.

To serve players on port `8080`, set `STREAM_PUBLISHED_PORT=8080` in the `.env` file next to your Compose file. This updates both the published port and the URL given to players. The container still listens on `0.0.0.0:8007`. To change the internal port separately, set `AMNIOTIC__STREAM_PORT`.

In the Home Assistant add-on, change the published port in **Network** and update **Stream URL** to match.

```yaml
--8<--
compose.example.yml
--8<--
```
