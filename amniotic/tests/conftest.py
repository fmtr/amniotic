import sys
from types import ModuleType, SimpleNamespace

import pytest

from corio import Path

from amniotic.device import Amniotic
from amniotic.tests.fakes import HA_STATES, DummyResponse, FakeClient


@pytest.fixture
def fake_settings(monkeypatch, tmp_path):
    """

    Fake amniotic.settings module backed by tmp_path.

    """

    config = tmp_path / "config"
    config.mkdir(exist_ok=True)

    settings = SimpleNamespace(
        ha_core_api="http://ha.local/api",
        ha_supervisor_api="http://supervisor.local",
        token="token123",
        stream_url="http://stream.local",
        path_themes=Path(str(config)) / "themes.json",
    )

    module = ModuleType("amniotic.settings")
    module.settings = settings
    monkeypatch.setitem(sys.modules, "amniotic.settings", module)
    return settings


def _make_device(monkeypatch, tmp_path, audio_names):
    audio = tmp_path / "audio"
    audio.mkdir()

    for name in audio_names:
        (audio / name).write_bytes(b"fake-audio")

    monkeypatch.setattr(
        "amniotic.device.client_ha.get",
        lambda url, headers: DummyResponse(HA_STATES),
    )

    return Amniotic(name="Amniotic Test", path_audio=str(audio))


@pytest.fixture
def device(monkeypatch, tmp_path, fake_settings):
    """

    Real Amniotic device with two dummy recordings and fake HA boundaries.

    """

    return _make_device(monkeypatch, tmp_path, ["rain.mp3", "waves.mp3"])


@pytest.fixture
def empty_device(monkeypatch, tmp_path, fake_settings):
    """

    Real Amniotic device with an empty audio directory.

    """

    return _make_device(monkeypatch, tmp_path, [])


@pytest.fixture
def wired_device(device):
    """

    Device wired to a recording fake MQTT client.

    """

    client = FakeClient()
    device.set_parent(client)
    return device, client
