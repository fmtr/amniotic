import asyncio
from functools import cached_property
from pydantic import Field

import corio
from amniotic.api import ApiAmniotic
from amniotic.client import ClientAmniotic
from amniotic.device import Amniotic
from amniotic.paths import paths
from corio import sets, ha, Path, Constants


class Settings(sets.Base):
    """

    Runtime settings for the Amniotic streaming service.

    """

    paths = paths

    ha_core_api: str = Field(default=ha.constants.URL_CORE_ADDON)
    ha_supervisor_api: str = Field(default=ha.constants.URL_SUPERVISOR_ADDON)

    token: str = Field(alias=ha.constants.SUPERVISOR_TOKEN_KEY)

    stream_url: str
    stream_host: str = ApiAmniotic.HOST
    stream_port: int = ApiAmniotic.PORT
    name: str = Amniotic.__name__
    mqtt: corio.mqtt.Client.Args | None = None

    path_audio: Path
    path_config: Path = ha.constants.PATH_ADDON_CONFIG / Amniotic.__name__.lower()  # todo make add-specific defaults on settings subclass

    @cached_property
    def path_themes(self) -> Path:
        """

        JSON file persisting the theme list.

        """

        return self.path_config / 'themes.json'

    async def run(self) -> None:
        """

        Start the service and log the running versions.

        """

        await super().run()
        from corio import debug
        debug.trace()

        from amniotic.obs import logger

        logger.info(f'Launching {paths.name} {paths.metadata.version=} {corio.get_version()=} from entrypoint.')
        logger.debug(f'{paths.settings.exists()=} {str(paths.settings)=}')

        logger.info('Launching...')

        if not self.path_config.exists():
            logger.warning(f'Config directory does not exist at "{self.path_config}". Will be created.')
            self.path_config.mkdir()

        client_ha = ha.core.Client(api_url=self.ha_core_api, token=self.token)
        device = Amniotic(name=self.name, client_ha=client_ha, path_audio=self.path_audio, sw_version=paths.metadata.version, manufacturer=Constants.ORG_NAME, model=Amniotic.__name__)

        if self.mqtt:
            client = ClientAmniotic.from_args(self.mqtt, device=device)
        else:
            client = ClientAmniotic.from_supervisor(device=device)

        await client.start(stream_host=self.stream_host, stream_port=self.stream_port)


ha.apply_addon_env()
settings = Settings()
settings
