import copy
from pathlib import Path
from types import ModuleType, SimpleNamespace
import sys


class FakeClient:
    """

    Minimal stand-in for the MQTT client that records published messages.

    """

    def __init__(self, topic: str = "amniotic") -> None:
        self.topic = Path(topic)
        self.will = SimpleNamespace(topic="amniotic/status")
        self.published = []

    async def publish(self, topic, payload, retain=False) -> None:
        self.published.append({"topic": str(topic), "payload": payload, "retain": retain})

    def for_topic(self, suffix: str) -> list[dict]:
        """

        Published messages whose topic ends with the given suffix.

        """

        return [entry for entry in self.published if entry["topic"].endswith(suffix)]


class DummyResponse:
    """

    Stand-in HTTP response for Home Assistant API calls.

    """

    def __init__(self, data) -> None:
        self._data = data

    def json(self):
        return copy.deepcopy(self._data)

    def raise_for_status(self) -> None:
        return None


HA_STATES = [
    {
        "entity_id": "media_player.living_room",
        "state": "idle",
        "attributes": {"friendly_name": "Living Room", "supported_features": 152461},
    },
    {
        "entity_id": "media_player.office",
        "state": "playing",
        "attributes": {"friendly_name": "Office"},
    },
    {
        "entity_id": "light.lamp",
        "state": "on",
        "attributes": {"friendly_name": "Lamp"},
    },
]


def inject_fake_settings(monkeypatch, tmp_path) -> SimpleNamespace:
    """

    Install a fake amniotic.settings module backed by tmp_path.

    """

    config = tmp_path / "config"
    config.mkdir(exist_ok=True)

    settings = SimpleNamespace(
        ha_core_api="http://ha.local/api",
        ha_supervisor_api="http://supervisor.local",
        token="token123",
        stream_url="http://stream.local",
        path_themes=config / "themes.json",
    )

    module = ModuleType("amniotic.settings")
    module.settings = settings
    monkeypatch.setitem(sys.modules, "amniotic.settings", module)
    return settings
