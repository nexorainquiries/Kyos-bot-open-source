
from __future__ import annotations

from typing import NamedTuple

from .connect_four import ConnectFourGame
from .rps import RockPaperScissors
__all__: tuple[str, ...] = (
    "ConnectFourGame",
    "RockPaperScissors"
)

__title__ = "discord_games"
__version__ = "1.10.6"
__author__ = "Kyos"
__license__ = "MIT"
__copyright__ = "Copyright 2025-present Kyos"


class VersionInfo(NamedTuple):
    major: int
    minor: int
    micro: int


version_info: VersionInfo = VersionInfo(
    major=1,
    minor=10,
    micro=6,
)

del NamedTuple, VersionInfo
