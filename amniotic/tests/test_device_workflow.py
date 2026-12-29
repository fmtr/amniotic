import asyncio
import contextlib

import pytest

from amniotic.device import Amniotic
from amniotic.tests.fakes import DummyResponse


def test_device_bootstraps_recordings_players_and_controls(device):
    assert set(device.metas.name) == {"rain", "waves"}
    assert device.metas.current in list(device.metas)

    assert list(device.themes) == []

    assert [p.friendly_name for p in device.media_player_states] == ["Living Room", "Office"]

    assert len(device.controls) == 14
    assert device.select_recording.options == ["rain", "waves"]
    assert device.select_media_player.options == ["Living Room", "Office"]
    assert device.select_theme.options == []

    assert device.select_theme is device.select_theme
    assert device.txt_download is device.txt_download


def test_device_creates_missing_audio_directory(monkeypatch, tmp_path, fake_settings):
    monkeypatch.setattr(
        "amniotic.device.client_ha.get",
        lambda url, headers: DummyResponse([]),
    )

    path_audio = tmp_path / "fresh-audio"
    device = Amniotic(name="Fresh Device", path_audio=str(path_audio))

    assert path_audio.is_dir()
    assert list(device.metas) == []
    assert device.metas.current is None


def test_refresh_metas_reports_additions(device):
    assert device.refresh_metas() is False

    (device.path_audio / "new.mp3").write_bytes(b"fake-audio")

    assert device.refresh_metas() is True
    assert "new" in device.metas.name
    assert device.metas.current in list(device.metas)


@pytest.mark.asyncio
async def test_refresh_metas_task_once_publishes_changes(wired_device):
    device, client = wired_device

    await device.select_theme.state()
    client.published.clear()

    (device.path_audio / "new.mp3").write_bytes(b"fake-audio")
    await device.refresh_metas_task(loop=False)

    assert client.for_topic("/recordings-present/default/state")
    assert client.for_topic("/recording/default/state")
    assert "new" in device.select_recording.options


@pytest.mark.asyncio
async def test_refresh_metas_task_once_is_quiet_without_changes(wired_device):
    device, client = wired_device

    await device.select_theme.state()
    client.published.clear()

    await device.refresh_metas_task(loop=False)

    assert client.published == []


@pytest.mark.asyncio
async def test_refresh_metas_task_logic_swallows_errors(device, monkeypatch):
    def boom(self):
        raise RuntimeError("disk vanished")

    monkeypatch.setattr(type(device), "refresh_metas", boom)

    await device._refresh_metas_task_logic()


@pytest.mark.asyncio
async def test_refresh_metas_task_loop_survives_errors(device, monkeypatch):
    calls = []

    def boom(self):
        calls.append(1)
        raise RuntimeError("disk vanished")

    monkeypatch.setattr(type(device), "refresh_metas", boom)
    device.path_audio_schedule_duration = 0

    task = asyncio.create_task(device.refresh_metas_task(loop=True))
    await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task

    assert len(calls) >= 1


@pytest.mark.asyncio
async def test_initialise_announces_controls_and_creates_tasks(wired_device):
    device, client = wired_device

    await device.initialise()

    try:
        topics = [entry["topic"] for entry in client.published]

        assert "homeassistant/select/amniotic-test-theme/config" in topics
        assert "homeassistant/switch/amniotic-test-enable-recording/config" in topics
        assert "homeassistant/sensor/amniotic-test-stream-url/config" in topics
        assert "homeassistant/binary_sensor/amniotic-test-recordings-present/config" in topics

        assert [theme.name for theme in device.themes] == ["Default"]
        assert device.themes.current.name == "Default"

        assert client.for_topic("/theme/default/state")[-1]["payload"] == "Default"
        assert client.for_topic("/recordings-present/default/state")[-1]["payload"] == "ON"
        assert client.for_topic("/theme-streamable/default/state")[-1]["payload"] == "OFF"
        assert client.for_topic("/stream-url/default/state")[-1]["payload"] == "http://stream.local/stream/default"

        assert device.themes.get_path_themes().exists()

        assert device.path_audio_schedule_task is not None
        assert device.monitor_task is not None
    finally:
        for task in (device.path_audio_schedule_task, device.monitor_task):
            task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await asyncio.gather(device.path_audio_schedule_task, device.monitor_task)


@pytest.mark.asyncio
async def test_monitor_objects_task_runs_iteration(device):
    device.monitor_interval = 0

    task = asyncio.create_task(device.monitor_objects_task())
    await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
