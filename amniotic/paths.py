from functools import cached_property

from corio import PackagePaths, Path


class PackagePaths(PackagePaths):
    """

    Package paths adding the audio, config, and theme locations.

    """

    @cached_property
    def audio(self) -> Path:
        return self.data / 'audio'

    @cached_property
    def config(self) -> Path:
        return self.data / 'config'

    @cached_property
    def themes(self) -> Path:
        return self.config / 'themes'

    @cached_property
    def example_700KB(self) -> Path:
        return self.audio / 'file_example_MP3_700KB.mp3'

    @cached_property
    def gambling(self) -> Path:
        return self.audio / 'A Good Bass for Gambling.mp3'


paths = PackagePaths()
