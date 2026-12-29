import sys
from types import ModuleType, SimpleNamespace

from amniotic import entrypoint


def test_main_delegates_to_settings_launch(monkeypatch):
    calls = []

    def launch():
        calls.append(1)
        return "launched"

    module = ModuleType("amniotic.settings")
    module.settings = SimpleNamespace(launch=launch)
    monkeypatch.setitem(sys.modules, "amniotic.settings", module)

    assert entrypoint.main() == "launched"
    assert calls == [1]
