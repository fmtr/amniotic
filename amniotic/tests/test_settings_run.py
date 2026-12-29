import sys
from types import ModuleType

import pytest

from amniotic.api import ApiAmniotic
from amniotic.client import ClientAmniotic
from amniotic.settings import Settings
from amniotic.tests.fakes import HA_STATES, DummyResponse
from corio import Constants, mqtt
from haco.client import ClientHaco


TOKEN = "run-token"
HA_CORE_API = "http://core.local:8123/api"
HA_SUPERVISOR_API = "http://supervisor.local"

MQTT_SERVICE = {"data": {"host": "mqtt.service", "port": 1883, "username": "addons", "password": "pw"}}
NO_MQTT_SERVICE = {"data": {}}


class Boundaries:
    """

    Stubbed external calls made by Settings.run, with a record of each call.

    """

    def __init__(self, monkeypatch, payload: dict) -> None:
        self.payload = payload
        self.requests: list[tuple[str, dict]] = []
        self.clients: list[ClientAmniotic] = []
        self.launches: list[tuple[ClientAmniotic, str, int]] = []

        async def start_mqtt(client: ClientHaco) -> None:
            self.clients.append(client)

        async def launch_api(client: ClientAmniotic, *, host: str, port: int) -> None:
            self.launches.append((client, host, port))

        monkeypatch.setattr("amniotic.device.client_ha.get", lambda url, headers: DummyResponse(HA_STATES))
        monkeypatch.setattr("amniotic.client.http.client.get", self.supervisor_get)
        monkeypatch.setattr(ClientHaco, "start", start_mqtt)
        monkeypatch.setattr(ApiAmniotic, "launch_async", launch_api)

    def supervisor_get(self, url: str, headers: dict) -> DummyResponse:
        """

        Record the Supervisor service lookup and return the configured payload.

        """

        self.requests.append((url, headers))
        response = DummyResponse(self.payload)
        return response


def _prepare(monkeypatch, tmp_path, *, payload: dict = MQTT_SERVICE, mqtt_args: mqtt.Client.Args | None = None):
    """

    Build a real Settings instance over tmp_path with its module singleton and boundaries installed.

    """

    monkeypatch.delenv(Constants.FMTR_REMOTE_DEBUG_ENABLED_KEY, raising=False)

    settings = Settings(
        SUPERVISOR_TOKEN=TOKEN,
        ha_core_api=HA_CORE_API,
        ha_supervisor_api=HA_SUPERVISOR_API,
        stream_url="http://stream.local:8123/api",
        stream_host="127.0.0.1",
        stream_port=18123,
        name="Amniotic Stage",
        path_audio=str(tmp_path / "audio"),
        path_config=str(tmp_path / "config"),
        mqtt=mqtt_args,
    )

    module = ModuleType("amniotic.settings")
    module.settings = settings
    module.Settings = Settings
    monkeypatch.setitem(sys.modules, "amniotic.settings", module)

    return settings, Boundaries(monkeypatch, payload)


@pytest.mark.asyncio
async def test_run_creates_missing_config_dir_and_starts_supervisor_client(monkeypatch, tmp_path):
    settings, boundaries = _prepare(monkeypatch, tmp_path)

    await settings.run()

    assert (tmp_path / "config").is_dir()
    assert boundaries.requests == [
        (f"{HA_SUPERVISOR_API}/services/mqtt", {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}),
    ]

    client, = boundaries.clients
    assert client._hostname == "mqtt.service"
    assert client._port == 1883
    assert boundaries.launches == [(client, "127.0.0.1", 18123)]


@pytest.mark.asyncio
async def test_run_wires_device_from_settings(monkeypatch, tmp_path):
    settings, boundaries = _prepare(monkeypatch, tmp_path)

    await settings.run()

    client, = boundaries.clients
    device = client.device

    assert device.name == "Amniotic Stage"
    assert device.model == "Amniotic"
    assert device.manufacturer == Constants.ORG_NAME
    assert device.sw_version == settings.paths.metadata.version
    assert device.path_audio == settings.path_audio
    assert device.parent is client
    assert device.subscriptions
    assert device.client_ha.api_url == f"{HA_CORE_API}/"
    assert device.client_ha.token == TOKEN
    assert [player.entity_id for player in device.media_player_states] == ["media_player.living_room", "media_player.office"]


@pytest.mark.asyncio
async def test_run_keeps_existing_config_dir(monkeypatch, tmp_path):
    settings, boundaries = _prepare(monkeypatch, tmp_path)

    config = tmp_path / "config"
    config.mkdir()
    (config / "themes.json").write_text("[]")

    await settings.run()

    assert (config / "themes.json").read_text() == "[]"
    assert len(boundaries.clients) == 1


@pytest.mark.asyncio
async def test_run_uses_configured_mqtt_without_supervisor_lookup(monkeypatch, tmp_path):
    args = mqtt.Client.Args(hostname="mqtt.direct", port=1884, username="direct", password="pw")
    settings, boundaries = _prepare(monkeypatch, tmp_path, mqtt_args=args)

    await settings.run()

    client, = boundaries.clients
    assert boundaries.requests == []
    assert client._hostname == "mqtt.direct"
    assert client._port == 1884
    assert boundaries.launches == [(client, "127.0.0.1", 18123)]


@pytest.mark.asyncio
async def test_run_raises_when_supervisor_has_no_mqtt_service(monkeypatch, tmp_path):
    settings, boundaries = _prepare(monkeypatch, tmp_path, payload=NO_MQTT_SERVICE)
    config = tmp_path / "config"

    with pytest.raises(RuntimeError):
        await settings.run()

    assert boundaries.requests == [
        (f"{HA_SUPERVISOR_API}/services/mqtt", {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}),
    ]
    assert boundaries.clients == []
    assert boundaries.launches == []
    assert config.is_dir()
