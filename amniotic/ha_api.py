from corio import https as http


class ClientHA(http.Client):
    """

    HTTP client for the Home Assistant core add-on API.

    """

    @property
    def url_api(self) -> str:
        """

        Base URL of the Home Assistant core add-on API.

        """

        from amniotic.settings import settings

        return f"{settings.ha_core_api}"

    @property
    def headers_auth(self) -> dict[str, str]:
        """

        Supervisor token authorizing Home Assistant API calls.

        """

        from amniotic.settings import settings
        return {"Authorization": f"Bearer {settings.token}"}


client_ha = ClientHA()
