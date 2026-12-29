import pytest

from amniotic.recording import RecordingThemeStream


def test_recording_metadata_instance_helpers(device):
    meta = device.metas.name["rain"]

    instance = meta.get_instance(device)

    assert instance.path == meta.path_str
    assert instance.name == "rain"
    assert instance.meta is meta

    stream = instance.get_stream()
    assert stream.instance is instance
    stream.close()


def test_recording_stream_close_swallows_container_errors():
    stream = RecordingThemeStream.__new__(RecordingThemeStream)
    stream.instance = type("I", (), {"name": "x"})()
    stream.started_at_str = "test"
    stream._is_closed = False
    stream.chunks = None

    class Boom:
        def close(self):
            raise RuntimeError("container close failed")

    stream.container = Boom()
    stream.stream = object()

    stream.close()

    assert stream.container is None
    assert stream.stream is None
    assert stream._is_closed is True

    with pytest.raises(StopIteration):
        next(stream)
