import pytest

from amniotic.client import ClientAmniotic


@pytest.mark.asyncio
async def test_client_init_wires_device_parent(device):
    client = ClientAmniotic(device=device, hostname="mqtt.local")

    assert client.device is device
    assert device.parent is client
    assert device.identifiers == [device.name_san]
    assert device.subscriptions
