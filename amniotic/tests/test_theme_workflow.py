from types import SimpleNamespace

import numpy as np
import pytest

from amniotic.recording import RecordingThemeInstance
from amniotic.theme import IndexThemes, ThemeDefinition, ThemeStream


def test_theme_definition_creates_instance_from_current_meta(device):
    theme = ThemeDefinition(amniotic=device, name="Rain Sounds")

    assert [instance.name for instance in theme.instances] == [device.metas.current.name]
    assert theme.instances.current is theme.instances[0]
    assert theme.id == "rain-sounds"
    assert theme.url == "http://stream.local/stream/rain-sounds"
    assert theme.is_enabled is False


def test_theme_definition_without_recordings_has_no_instances(empty_device):
    theme = ThemeDefinition(amniotic=empty_device, name="Empty")

    assert list(theme.instances) == []
    assert theme.instances.current is None


def test_theme_from_data_drops_missing_recordings(device):
    meta = device.metas.name["rain"]

    data = {
        "name": "Old Theme",
        "instances": [
            {"path": meta.path_str, "volume": 0.5, "is_enabled": True},
            {"path": "/gone/missing.mp3"},
        ],
    }

    theme = ThemeDefinition.from_data(device, data)

    assert [instance.name for instance in theme.instances] == ["rain"]
    assert theme.instances.current.volume == 0.5
    assert theme.is_enabled is True


def test_index_themes_save_and_load_round_trip(device):
    theme = ThemeDefinition(amniotic=device, name="Rain Sounds")
    theme.instances.current.is_enabled = True
    theme.instances.current.volume = 0.75

    device.themes.append(theme)
    device.themes.current = theme
    device.themes.save()

    reloaded = IndexThemes.load(device)

    assert [t.name for t in reloaded] == ["Rain Sounds"]

    instance = reloaded[0].instances[0]
    assert instance.path == theme.instances[0].path
    assert instance.volume == 0.75
    assert instance.is_enabled is True


def test_index_themes_load_data_missing_file_returns_empty(empty_device):
    assert IndexThemes.load_data() == []
    assert list(IndexThemes.load(empty_device)) == []


def test_theme_stream_get_streams_creates_and_reuses(device, monkeypatch):
    theme = ThemeDefinition(amniotic=device, name="Mix")

    for meta in device.metas:
        instance = RecordingThemeInstance(device=device, path=meta.path_str)
        instance.is_enabled = True
        theme.instances.append(instance)

    theme.instances.clear()
    for meta in device.metas:
        instance = RecordingThemeInstance(device=device, path=meta.path_str)
        instance.is_enabled = True
        theme.instances.append(instance)

    disabled = RecordingThemeInstance(device=device, path=device.metas.name["rain"].path_str)
    disabled.is_enabled = False
    theme.instances.append(disabled)

    created = []

    def fake_stream(instance):
        stream = SimpleNamespace(name=instance.name)
        created.append(stream)
        return stream

    monkeypatch.setattr("amniotic.theme.RecordingThemeStream", fake_stream)

    stream = ThemeStream(theme_def=theme, request=SimpleNamespace(client=None))

    first = list(stream.get_streams())
    second = list(stream.get_streams())

    assert len(first) == 2
    assert created == first
    assert second == first
    assert list(stream.recording_streams) == first


def test_theme_stream_iter_chunks_emits_silence_without_streams(device):
    theme = ThemeDefinition(amniotic=device, name="Quiet")

    stream = ThemeStream(theme_def=theme, request=SimpleNamespace(client=None))

    chunk = next(stream.iter_chunks())

    assert chunk.shape == stream.chunk_silence.shape
    assert np.count_nonzero(chunk) == 0


def test_theme_stream_close_is_idempotent_and_swallows_errors():
    stream = ThemeStream(theme_def=SimpleNamespace(name="T"), request=SimpleNamespace(client=None))

    class Boom:
        def close(self):
            raise RuntimeError("close failed")

    def gen():
        yield

    stream.iter_chunks_gen = gen()
    stream.recording_streams.append(Boom())
    stream.output = Boom()

    stream.close()

    assert stream.iter_chunks_gen is None
    assert list(stream.recording_streams) == []
    assert stream.output is None

    stream.close()


def test_index_themes_get_path_themes_uses_settings(fake_settings):
    assert IndexThemes.get_path_themes() == fake_settings.path_themes
