import asyncio
import json
import warnings
from types import SimpleNamespace

import pytest

from corio import Constants, youtube

from amniotic.theme import ThemeDefinition
from amniotic.tests.fakes import DummyResponse


async def send(device, topic_suffix: str, payload: bytes) -> None:
    """

    Dispatch a Home Assistant style command message to the device.

    """

    topic = next(t for t in device.subscriptions if t.endswith(topic_suffix))
    await device.subscriptions[topic].handle(SimpleNamespace(payload=payload))


def make_fake_downloader(src_path, steps, error=None):
    class FakeDownloader(youtube.AudioStreamDownloader):
        def __init__(self, url_or_id: str) -> None:
            self.url_or_id = url_or_id
            self.path = src_path

        async def download(self):
            for step in steps:
                yield SimpleNamespace(message=step.get("message"), percentage=step.get("percentage"))
            if error:
                raise error

    return FakeDownloader


@pytest.mark.asyncio
async def test_select_theme_state_creates_default_theme_and_cascades(wired_device):
    device, client = wired_device

    await device.select_theme.state()

    assert [theme.name for theme in device.themes] == ["Default"]
    assert device.themes.current.name == "Default"

    assert client.for_topic("/theme/default/state")[-1]["payload"] == "Default"
    assert client.for_topic("/recording/default/state")[-1]["payload"] in {"rain", "waves"}
    assert client.for_topic("/stream-url/default/state")[-1]["payload"] == "http://stream.local/stream/default"
    assert client.for_topic("/theme-streamable/default/state")[-1]["payload"] == "OFF"

    saved = device.themes.get_path_themes().read_json()
    assert [theme["name"] for theme in saved] == ["Default"]


@pytest.mark.asyncio
async def test_new_theme_command_creates_and_selects_theme(wired_device):
    device, client = wired_device

    await device.select_theme.state()
    client.published.clear()

    await send(device, "/new-theme/default/command", b"Rain Sounds")

    assert set(device.themes.name) == {"Default", "Rain Sounds"}
    assert device.themes.current.name == "Rain Sounds"
    assert device.select_theme.options == ["Default", "Rain Sounds"]

    announce = client.for_topic("homeassistant/select/amniotic-test-theme/config")
    assert json.loads(announce[-1]["payload"])["options"] == ["Default", "Rain Sounds"]

    saved = device.themes.get_path_themes().read_json()
    assert set(theme["name"] for theme in saved) == {"Default", "Rain Sounds"}


@pytest.mark.asyncio
async def test_new_theme_command_ignores_empty_value(wired_device):
    device, _ = wired_device

    await device.select_theme.state()

    await send(device, "/new-theme/default/command", b"")

    assert [theme.name for theme in device.themes] == ["Default"]


@pytest.mark.asyncio
async def test_select_theme_command_switches_theme(wired_device):
    device, _ = wired_device

    await device.select_theme.state()
    rain = ThemeDefinition(amniotic=device, name="Rain Sounds")
    device.themes.append(rain)

    await send(device, "/theme/default/command", b"Rain Sounds")

    assert device.themes.current is rain

    await send(device, "/theme/default/command", b"Default")

    assert device.themes.current.name == "Default"


@pytest.mark.asyncio
async def test_delete_theme_command_removes_current_theme(wired_device):
    device, _ = wired_device

    await device.select_theme.state()
    rain = ThemeDefinition(amniotic=device, name="Rain Sounds")
    device.themes.append(rain)
    device.themes.current = rain

    await send(device, "/delete-current-theme/default/command", b"")

    assert set(device.themes.name) == {"Default"}
    assert device.themes.current.name == "Default"

    saved = device.themes.get_path_themes().read_json()
    assert [theme["name"] for theme in saved] == ["Default"]


@pytest.mark.asyncio
async def test_select_recording_command_creates_instance(wired_device):
    device, client = wired_device

    await device.select_theme.state()
    client.published.clear()

    await send(device, "/recording/default/command", b"waves")

    theme = device.themes.current
    assert set(theme.instances.name) >= {"waves"}
    assert theme.instances.current.name == "waves"

    assert client.for_topic("/enable-recording/default/state")[-1]["payload"] == "OFF"
    assert client.for_topic("/recording-volume/default/state")[-1]["payload"] == "20"


@pytest.mark.asyncio
async def test_enable_recording_and_volume_commands(wired_device):
    device, client = wired_device

    await device.select_theme.state()
    await send(device, "/recording/default/command", b"rain")

    await send(device, "/enable-recording/default/command", b"ON")

    instance = device.themes.current.instances.name["rain"]
    assert instance.is_enabled is True
    assert client.for_topic("/theme-streamable/default/state")[-1]["payload"] == "ON"

    saved = device.themes.get_path_themes().read_json()
    dumped = [inst for theme in saved for inst in theme["instances"]]
    assert any(inst["is_enabled"] for inst in dumped)

    await send(device, "/recording-volume/default/command", b"40")

    assert instance.volume == pytest.approx(0.4)
    assert client.for_topic("/recording-volume/default/state")[-1]["payload"] == "40"


@pytest.mark.asyncio
async def test_recording_controls_return_none_without_instance(wired_device):
    from amniotic.controls import EnableRecording, NumberVolume

    device, _ = wired_device

    theme = ThemeDefinition(amniotic=device, name="Empty")
    theme.instances.clear()
    theme.instances.current = None
    device.themes.append(theme)
    device.themes.current = theme

    assert await EnableRecording.command(device.swt_play, True) is None
    assert await EnableRecording.state(device.swt_play) is None
    assert await NumberVolume.command(device.nbr_volume, 50) is None
    assert await NumberVolume.state(device.nbr_volume) is None

    assert list(theme.instances) == []
    assert not device.themes.get_path_themes().exists()


@pytest.mark.asyncio
async def test_instrumentation_without_theme_or_instance_warns_nothing(wired_device):
    """

    Log message templates fall back to placeholders instead of failing to format.

    """

    from amniotic.controls import EnableRecording, NumberVolume, SelectMediaPlayer

    device, _ = wired_device

    assert device.select_media_player.theme_name == Constants.PROMPT_NONE_SPECIFIED
    assert device.swt_play.instance_name == Constants.PROMPT_NONE_SPECIFIED

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")

        await SelectMediaPlayer.command(device.select_media_player, "Office")

        theme = ThemeDefinition(amniotic=device, name="Empty")
        theme.instances.clear()
        theme.instances.current = None
        device.themes.append(theme)
        device.themes.current = theme

        assert await EnableRecording.command(device.swt_play, True) is None
        assert await NumberVolume.command(device.nbr_volume, 50) is None

    assert device.select_media_player.theme_name == "Empty"

    formatting = [w for w in caught if w.category.__name__ == "FormattingFailedWarning"]
    assert formatting == []


@pytest.mark.asyncio
async def test_select_media_player_command_and_state(wired_device):
    device, client = wired_device

    await send(device, "/media-player/default/command", b"Office")

    assert device.media_player_states.current.friendly_name == "Office"
    assert client.for_topic("/media-player/default/state")[-1]["payload"] == "Office"


@pytest.mark.asyncio
async def test_play_stream_button_posts_play_media(wired_device, monkeypatch):
    device, client = wired_device

    posted = []

    def fake_post(url, headers, json):
        posted.append({"url": url, "headers": headers, "json": json})
        return DummyResponse(None)

    monkeypatch.setattr("amniotic.device.client_ha.post", fake_post)

    await device.select_theme.state()
    await send(device, "/media-player/default/command", b"Living Room")

    assert device.btn_play.url == "http://ha.local/api/services/media_player/play_media"

    await send(device, "/stream/default/command", b"")

    assert len(posted) == 1
    assert posted[0]["headers"] == {"Authorization": "Bearer token123"}
    assert posted[0]["json"] == {
        "entity_id": "media_player.living_room",
        "media_content_id": "http://stream.local/stream/default",
        "media_content_type": "music",
    }


@pytest.mark.asyncio
async def test_play_stream_button_swallows_post_errors(wired_device, monkeypatch):
    device, _ = wired_device

    def fake_post(url, headers, json):
        raise RuntimeError("HA API down")

    monkeypatch.setattr("amniotic.device.client_ha.post", fake_post)

    await device.select_theme.state()
    await send(device, "/media-player/default/command", b"Office")

    await send(device, "/stream/default/command", b"")


@pytest.mark.asyncio
async def test_play_stream_button_requires_player_and_instance(wired_device, monkeypatch):
    device, _ = wired_device

    posted = []
    monkeypatch.setattr(
        "amniotic.device.client_ha.post",
        lambda *args, **kwargs: posted.append(1),
    )

    await device.select_theme.state()
    device.media_player_states.current = None

    await send(device, "/stream/default/command", b"")

    theme = device.themes.current
    theme.instances.clear()
    theme.instances.current = None
    device.media_player_states.current = device.media_player_states[0]

    await send(device, "/stream/default/command", b"")

    assert posted == []


@pytest.mark.asyncio
async def test_download_link_moves_file_and_refreshes(wired_device, monkeypatch, tmp_path):
    device, client = wired_device

    await device.select_theme.state()
    client.published.clear()

    src = tmp_path / "downloads" / "new_song.mp3"
    src.parent.mkdir()
    src.write_bytes(b"downloaded-audio")

    steps = [
        {"message": "Fetching stream"},
        {"percentage": 50},
    ]
    monkeypatch.setattr(
        "amniotic.controls.youtube.AudioStreamDownloader",
        make_fake_downloader(src, steps),
    )

    await device.txt_download.download("https://youtu.be/test")

    assert (device.path_audio / "new_song.mp3").exists()
    assert not src.exists()
    assert "new_song" in device.metas.name
    assert "new_song" in device.select_recording.options
    assert device.txt_download.downloader is None

    statuses = client.for_topic("/download-status/default/state")
    assert len(statuses) >= 4

    percents = [
        entry["payload"]
        for entry in client.for_topic("/download-percent-complete/default/state")
    ]
    assert "50" in percents
    assert percents[-1] == "0"
    assert client.for_topic("/download-status/default/state")[-1]["retain"] is True


@pytest.mark.asyncio
async def test_download_link_command_spawns_task(wired_device, monkeypatch, tmp_path):
    device, client = wired_device

    await device.select_theme.state()

    src = tmp_path / "downloads" / "spawned.mp3"
    src.parent.mkdir()
    src.write_bytes(b"downloaded-audio")

    monkeypatch.setattr(
        "amniotic.controls.youtube.AudioStreamDownloader",
        make_fake_downloader(src, [{"percentage": 10}]),
    )

    await send(device, "/download-from-youtube/default/command", b"https://youtu.be/spawn")
    await asyncio.sleep(0.05)

    assert "spawned" in device.metas.name


@pytest.mark.asyncio
async def test_download_link_busy_guard(wired_device, monkeypatch, tmp_path):
    device, client = wired_device

    await device.select_theme.state()
    client.published.clear()

    src = tmp_path / "busy.mp3"
    src.write_bytes(b"x")

    existing = make_fake_downloader(src, [])(url_or_id="busy")
    device.txt_download.downloader = existing

    monkeypatch.setattr(
        "amniotic.controls.youtube.AudioStreamDownloader",
        make_fake_downloader(tmp_path / "unused.mp3", [{"percentage": 99}]),
    )

    recordings_before = set(device.metas.name)

    await device.txt_download.download("https://youtu.be/second")

    assert device.txt_download.downloader is existing
    assert set(device.metas.name) == recordings_before
    assert not (device.path_audio / "unused.mp3").exists()
    assert client.for_topic("/download-percent-complete/default/state") == []
    assert len(client.for_topic("/download-status/default/state")) == 1


@pytest.mark.asyncio
async def test_download_link_error_path_resets_state(wired_device, monkeypatch, tmp_path):
    device, client = wired_device

    await device.select_theme.state()
    client.published.clear()

    src = tmp_path / "failed.mp3"
    src.write_bytes(b"x")

    failure = RuntimeError("injected download failure")
    monkeypatch.setattr(
        "amniotic.controls.youtube.AudioStreamDownloader",
        make_fake_downloader(src, [], error=failure),
    )

    with pytest.raises(RuntimeError) as raised:
        await device.txt_download.download("https://youtu.be/fail")

    assert raised.value is failure
    assert device.txt_download.downloader is None
    assert not (device.path_audio / "failed.mp3").exists()
    assert "failed" not in device.metas.name

    statuses = client.for_topic("/download-status/default/state")
    assert len(statuses) >= 2
    assert client.for_topic("/download-percent-complete/default/state")[-1]["payload"] == "0"


@pytest.mark.asyncio
async def test_download_status_percent_and_prompt_states(wired_device):
    device, client = wired_device

    status = await device.sns_download_status.state()
    percent = await device.sns_download_percent.state()
    prompt = await device.txt_download.state()

    assert status
    assert percent == "0"
    assert prompt == Constants.PROMPT_NONE_SPECIFIED

    assert client.for_topic("/download-status/default/state")[-1]["payload"] == status
    assert client.for_topic("/download-percent-complete/default/state")[-1]["payload"] == percent
    assert client.for_topic("/download-from-youtube/default/state")[-1]["payload"] == prompt
    assert all(entry["retain"] for entry in client.published)


@pytest.mark.asyncio
async def test_recordings_present_and_theme_streamable(wired_device):
    device, client = wired_device

    await device.select_theme.state()
    await send(device, "/recording/default/command", b"rain")
    await send(device, "/enable-recording/default/command", b"ON")
    await device.bsn_recordings_present.state()

    assert device.themes.current.instances.name["rain"].is_enabled is True
    assert client.for_topic("/recordings-present/default/state")[-1]["payload"] == "ON"
    assert client.for_topic("/theme-streamable/default/state")[-1]["payload"] == "ON"
