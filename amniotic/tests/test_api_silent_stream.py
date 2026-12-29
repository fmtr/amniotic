from types import SimpleNamespace

import pytest

from amniotic.api import ApiAmniotic, Stream


@pytest.mark.asyncio
async def test_stream_run_accepts_silent_theme(monkeypatch):
    theme_def = SimpleNamespace(name="Silent", id="silent")
    device = SimpleNamespace(themes=SimpleNamespace(id={"silent": theme_def}))
    client = SimpleNamespace(device=device)

    api = ApiAmniotic(client=client)

    class SilentStream:
        def __init__(self, theme_def, request):
            self.is_enabled = False

        def __iter__(self):
            return iter(())

        def close(self):
            return None

    monkeypatch.setattr("amniotic.api.ThemeStream", SilentStream)

    response = await api.endpoints.cls[Stream].run("silent", SimpleNamespace(client=None))

    assert response.media_type == "audio/mpeg"
