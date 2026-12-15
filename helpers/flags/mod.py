from typing import Literal

from discord.ext.commands import Flag, Range

from helpers.antinuke.flags import Status
from discord.ext import commands
class KyosFlags(
    commands.FlagConverter,
    case_insensitive=True,
    prefix="--",
    delimiter=" ",
):
    pass


class Parameters(KyosFlags):
    silent: Literal["silent"] = Flag(
        aliases=["s"],
        default=None,
    )