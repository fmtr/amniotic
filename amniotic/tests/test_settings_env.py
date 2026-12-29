import importlib
import sys

import pytest


@pytest.mark.parametrize(
    ("token_env", "stream_url", "path_audio"),
    [
        ("supervisor-token", "http://stream.local", "audio"),
        ("another-token", "https://fmtr.example:8443", "other-audio"),
    ],
)
def test_settings_module_builds_from_environment(monkeypatch, tmp_path, token_env, stream_url, path_audio):
    monkeypatch.delitem(sys.modules, "amniotic.settings", raising=False)
    monkeypatch.setenv("SUPERVISOR_TOKEN", token_env)
    monkeypatch.setenv("AMNIOTIC__STREAM_URL", stream_url)
    monkeypatch.setenv("AMNIOTIC__PATH_AUDIO", str(tmp_path / path_audio))

    module = importlib.import_module("amniotic.settings")

    assert module.settings.token == token_env
    assert module.settings.stream_url == stream_url
    assert str(module.settings.path_audio) == str(tmp_path / path_audio)
    assert module.settings.path_themes == module.settings.path_config / "themes.json"
    assert module.settings.ha_core_api
