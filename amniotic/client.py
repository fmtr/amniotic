import asyncio
from typing import Self

from amniotic.api import ApiAmniotic
from amniotic.device import Amniotic
from amniotic.obs import logger
from corio import https as http
from haco.client import ClientHaco


class ClientAmniotic(ClientHaco):
    """

    MQTT client that also launches the streaming API.

    """

    API_CLASS = ApiAmniotic

    def __init__(self, device: Amniotic, *args, **kwargs) -> None:
        super().__init__(device=device, *args, **kwargs)

    async def start(self, *, stream_host: str = ApiAmniotic.HOST, stream_port: int = ApiAmniotic.PORT) -> None:
        """

        Connect MQTT and launch the streaming API together.

        """

        logger.info(f'Connecting MQTT client to {self._client.username}@{self._hostname}:{self._port}...')
        await asyncio.gather(
            super().start(),
            self.API_CLASS.launch_async(self, host=stream_host, port=stream_port),
        )

    @classmethod
    @logger.instrument('Instantiating MQTT client from Supervisor API...')
    def from_supervisor(cls, device: Amniotic, **kwargs) -> Self:
        """

        Build the MQTT client from Supervisor MQTT service credentials.

        """

        from amniotic.settings import settings

        response = http.client.get(
                f"{settings.ha_supervisor_api}/services/mqtt",
                headers={
                    "Authorization": f"Bearer {settings.token}",
                    "Content-Type": "application/json",
                },
            )

        data = response.json().get("data", {})

        if not data.get("host"):
            msg = "MQTT service not found in Supervisor API. See https://fmtr.link/amniotic/doc/mqtt for how to install an MQTT broker."
            raise RuntimeError(msg)

        self = cls(device=device, hostname=data['host'], port=data['port'], username=data['username'], password=data['password'], **kwargs)
        return self
