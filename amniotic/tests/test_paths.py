from amniotic.paths import paths


def test_package_paths_layout():
    assert paths.audio == paths.data / "audio"
    assert paths.config == paths.data / "config"
    assert paths.themes == paths.config / "themes"
    assert paths.example_700KB == paths.audio / "file_example_MP3_700KB.mp3"
    assert paths.gambling == paths.audio / "A Good Bass for Gambling.mp3"
