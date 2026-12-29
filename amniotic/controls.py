from __future__ import annotations

import asyncio
import shutil
from functools import cached_property
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from amniotic.ha_api import client_ha
from amniotic.obs import logger
from amniotic.recording import RecordingThemeInstance
from amniotic.theme import IndexInstances, IndexThemes, ThemeDefinition
from corio import youtube, Constants
from haco import binary_sensor
from haco.binary_sensor import BinarySensor
from haco.button import Button
from haco.number import Number
from haco.select import Select
from haco.sensor import Sensor
from haco.switch import Switch
from haco.text import Text
from haco.uom import Uom
from pydantic import Field

if TYPE_CHECKING:
    from amniotic.device import MediaState


class ThemeRelativeControl:
    """

    Mixin exposing the theme, recording instances, and current selection.

    """

    @property
    def themes(self) -> IndexThemes:
        """

        Themes owned by the parent device.

        """

        return self.device.themes

    @property
    def theme(self) -> ThemeDefinition:
        """

        Currently selected theme.

        """

        return self.themes.current

    @property
    def instances(self) -> IndexInstances:
        """

        Recording instances of the current theme.

        """

        return self.theme.instances

    @property
    def instance(self) -> RecordingThemeInstance | None:
        """

        Currently selected recording instance, if any.

        """

        return self.instances.current

    @property
    def theme_name(self) -> str:
        """

        Current theme name for log messages, or a placeholder before one is chosen.

        """

        theme = self.themes.current
        return theme.name if theme else Constants.PROMPT_NONE_SPECIFIED

    @property
    def instance_name(self) -> str:
        """

        Current recording instance name for log messages, or a placeholder when none is chosen.

        """

        theme = self.themes.current
        instance = theme.instances.current if theme else None
        return instance.name if instance else Constants.PROMPT_NONE_SPECIFIED


class SelectTheme(Select, ThemeRelativeControl):
    """

    Select the active theme.

    """

    icon: str = 'access-point'
    name: str = 'Theme'

    @logger.instrument('Setting Theme to "{value}"...')
    async def command(self, value: str) -> str:
        theme = self.themes.name[value]
        self.themes.current = theme
        return value


    async def state(self, value: str | None = None) -> str:
        if self.theme not in self.themes:
            if self.themes:
                self.themes.current = next(iter(self.themes))
            else:
                logger.warning('No themes exist. Creating default...')
                theme = ThemeDefinition(amniotic=self.device, name="Default")
                self.themes.append(theme)
                self.themes.current = theme
                self.themes.save()

        options = sorted(self.themes.name.keys())
        if self.options != options:
            self.options = options
            await self.announce()

        name = self.theme.name

        await self.device.select_recording.state()
        await self.device.sns_url.state()
        await self.device.bsn_theme_streamable.state()
        return name

class SelectRecording(Select, ThemeRelativeControl):
    """

    Select the recording instance edited by the other controls.

    """

    icon: str = 'waveform'
    name: str = 'Recording'

    def set_default(self, value: str) -> RecordingThemeInstance:
        """

        Make an instance current, creating it when first selected.

        """

        instance = self.instances.name.get(value)
        if not instance:
            logger.info(f'Creating new recording instance "{value}" for Theme "{self.theme.name}"...')
            meta = self.device.metas.name[value]
            instance = RecordingThemeInstance(path=meta.path_str, device=self.device)
            self.instances.append(instance)

        self.instances.current = instance
        return instance

    @logger.instrument('Setting Theme "{self.theme_name}" current recording instance to "{value}"...')
    async def command(self, value: str) -> str:
        self.set_default(value)
        return value

    async def state(self, value: str | None = None) -> str | None:
        options = sorted(self.device.metas.name.keys())
        if self.options != options:
            self.options = options
            await self.announce()

        if not self.instance:
            if not self.device.metas.current:
                return None

            name = self.device.metas.current.name
            instance = self.set_default(name)

        await self.device.swt_play.state()
        await self.device.nbr_volume.state()
        return self.instance.name



class EnableRecording(Switch, ThemeRelativeControl):
    """

    Include or exclude the current recording from its theme.

    """

    icon: str = 'playlist-plus'
    name: str = 'Enable Recording'

    @logger.instrument('Toggling {value=} recording instance "{self.instance_name}" for Theme "{self.theme_name}"...')
    async def command(self, value: bool) -> bool | None:

        if not self.instance:
            return None

        self.instance.is_enabled = value
        self.themes.save()


    async def state(self, value: bool | None = None) -> bool | None:
        if not self.instance:
            return None

        await self.device.bsn_theme_streamable.state()
        return self.instance.is_enabled



class NumberVolume(Number, ThemeRelativeControl):
    """

    Set the playback volume of the current recording.

    """

    icon: str = 'volume-medium'
    name: str = 'Recording Volume'

    @logger.instrument('Setting volume to {value} for recording instance "{self.instance_name}" for Theme "{self.theme_name}"...')
    async def command(self, value: float) -> float | None:

        if not self.instance:
            return None

        self.instance.volume = value / 100
        self.themes.save()


    async def state(self, value: float | None = None) -> float | None:
        if not self.instance:
            return None

        return int(self.instance.volume * 100)



class SelectMediaPlayer(Select, ThemeRelativeControl):
    """

    Select the Home Assistant media player that plays the theme.

    """

    icon: str = 'cast-audio'
    name: str = 'Media Player'

    @logger.instrument('Selecting Media Player "{value}" for Theme "{self.theme_name}"...')
    async def command(self, value: str) -> str:
        state = self.device.media_player_states.friendly_name[value]
        self.device.media_player_states.current = state
        return value

    async def state(self, value: str | None = None) -> str | None:
        player = self.device.media_player_states.current
        if player:
            return player.friendly_name
        return None


class StreamURL(Sensor, ThemeRelativeControl):
    """

    Reports the URL a media player can play to hear the current theme.

    """

    icon: str = 'link-variant'
    name: str = 'Stream URL'

    async def state(self, value: str | None = None) -> str:
        return self.theme.url


class PlayStreamButton(Button, ThemeRelativeControl):
    """

    Ask the selected Home Assistant media player to play the theme.

    """

    icon: str = 'play-network'
    name: str = 'Stream'

    @cached_property
    def url(self) -> str:
        """

        Home Assistant service URL that starts media playback.

        """

        return f'{client_ha.url_api}/services/media_player/play_media'

    async def command(self, value: None) -> None:
        if not self.instance:
            return

        state = self.device.media_player_states.current

        if not state:
            return

        with logger.span(f'Posting request to HA API {self.url} {state.entity_id=} {self.theme.url=}') as span:
            try:
                await self.post(state)
            except Exception as exception:
                logger.error(f'Error posting to HA API: {repr(exception)}.')
                span.record_exception(exception=exception)

    async def post(self, state: MediaState) -> None:
        """

        Post the play-media request to the Home Assistant API.

        """

        response = client_ha.post(
            self.url,
            headers=client_ha.headers_auth,
            json={
                "entity_id": state.entity_id,
                "media_content_id": self.theme.url,
                "media_content_type": "music",
            }
        )

        response.raise_for_status()


class NewTheme(Text, ThemeRelativeControl):
    """

    Create a new theme from the entered name.

    """

    icon: str = 'access-point-plus'
    name: str = 'New Theme'

    @logger.instrument('Creating new Theme "{value}"...')
    async def command(self, value: str) -> None:
        if not value:
            return

        theme = ThemeDefinition(amniotic=self.device, name=value)
        self.themes.append(theme)
        self.themes.current = theme
        self.themes.save()

        await self.device.select_theme.state()

    async def state(self, value: str | None = None) -> str:
        return 'My New Theme'


class DeleteTheme(Button, ThemeRelativeControl):
    """

    Delete the currently selected theme.

    """

    icon: str = 'access-point-remove'
    name: str = 'Delete Current Theme'

    @logger.instrument('Deleting Theme "{self.theme_name}"...')
    async def command(self, value: None) -> None:
        self.themes.remove(self.theme)
        self.themes.save()
        await self.device.select_theme.state()
        return value


class DownloadLink(Text):
    """

    YouTube audio stream downloader URL input.

    """

    icon: str = 'cloud-download-outline'
    name: str = 'Download from YouTube'
    downloader: youtube.AudioStreamDownloader | None = Field(default=None, exclude=True, repr=False)

    @cached_property
    def status_state(self) -> Callable[..., Awaitable[str]]:
        """

        State setter for the download status sensor.

        """

        return self.device.sns_download_status.state

    @cached_property
    def percent_state(self) -> Callable[..., Awaitable[float]]:
        """

        State setter for the download percent sensor.

        """

        return self.device.sns_download_percent.state

    @logger.instrument('Downloading YouTube Link "{value}"...')
    async def command(self, value: str) -> str:
        asyncio.create_task(self.download(value))
        return value

    async def state(self, value: str | None = None) -> str:
        return value or Constants.PROMPT_NONE_SPECIFIED

    @logger.instrument('Downloading "{url}"...')
    async def download(self, url: str) -> None:

        if self.downloader:
            message = f'Cannot download "{url}". Downloader already running.'
            logger.warning(message)
            await self.status_state(value=message)
            return None

        self.downloader = youtube.AudioStreamDownloader(url_or_id=url)

        try:
            async for data in self.downloader.download():

                if data.message:
                    logger.info(data.message)
                    await self.status_state(value=data.message)
                if data.percentage is not None:
                    message = f"Downloading: {data.percentage}% complete..."
                    logger.info(message)
                    await self.percent_state(value=data.percentage)

            await self.status_state(value='Moving download to audio directory...')
            src = self.downloader.path
            dst = self.device.path_audio / src.name
            shutil.move(src, dst)
            await self.device.refresh_metas_task(loop=False)
            await self.device.select_recording.state()

            await self.status_state(value='Finished')

        except Exception as exception:
            message = 'Error downloading. See container logs for details.'
            logger.exception(message)
            await self.status_state(value=message)
            raise exception
        finally:
            await self.status_state(value=None)
            await self.percent_state(value=None)
            self.downloader = None


class DownloadStatus(Sensor):
    """

    Reports the current YouTube download status message.

    """

    icon: str = 'cloud-sync-outline'
    name: str = 'Download Status'

    async def state(self, value: str | None = None) -> str:
        return value or 'Idle'


class DownloadPercent(Sensor):
    """

    Reports YouTube download progress as a percentage.

    """

    icon: str = 'cloud-percent-outline'
    name: str = 'Download Percent Complete'
    unit_of_measurement: Uom = Uom.PERCENTAGE

    async def state(self, value: float | None = None) -> float:
        return value or 0


class RecordingsPresent(BinarySensor):
    """

    Indicates whether any recordings exist on disk.

    """

    icon: str = 'waves'
    name: str = 'Recordings Present'

    async def state(self, value: bool | None = None) -> bool:
        value = bool(self.device.metas)
        return value


class ThemeStreamable(BinarySensor, ThemeRelativeControl):
    """

    Indicates whether the current theme can produce audio.

    """

    icon: str = 'volume-vibrate'
    name: str = 'Theme Streamable'
    device_class: binary_sensor.DeviceClass = binary_sensor.DeviceClass.SOUND

    async def state(self, value: bool | None = None) -> bool:
        value = self.theme.is_enabled
        return value
