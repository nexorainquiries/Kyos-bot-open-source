from typing import Literal

from discord.ext.commands import Flag, Range
from discord.ext import commands


from discord.ext.commands import (
    MissingRequiredArgument,
    CommandError,
    Converter,
    MemberConverter,
    RoleConverter,
)
from kyos_core.utils import *

class Status(Converter):
    async def convert(self, ctx: commands.Context, argument: str) -> bool:
        if argument.lower() in (
            "enable",
            "true",
            "yes",
            "on",
        ):
            return True

        elif argument.lower() in (
            "disable",
            "false",
            "none",
            "null",
            "off",
            "no",
        ):
            return False

        else:
            return await send_error(ctx, f"invalid **state** provided, must be **on or off**")
