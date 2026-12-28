from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from corio.sets import SubcommandResult


def main() -> SubcommandResult | None:
    from amniotic.settings import settings

    return settings.launch()


if __name__ == '__main__':
    main()
