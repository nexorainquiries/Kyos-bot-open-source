from io import BytesIO
from mimetypes import guess_type
from typing import Literal, Optional

import discord

from discord.ext.commands import (
    BadArgument,
    CommandError,
    Converter,
    MemberConverter,
    RoleConverter,
)

from helpers import regex
from helpers.context import Context
from helpers.utilities import get_color, human_join
from helpers.variables import regions



class Percentage(Converter):
    async def convert(self, ctx: Context, argument: str) -> int:
        if argument.isdigit():
            argument = int(argument)

        elif match := regex.PERCENTAGE.match(argument):
            argument = int(match.group(1))

        else:
            argument = 0

        if argument < 0 or argument > 100:
            raise CommandError("Please **specify** a valid percentage")

        return argument



class Position(Converter):
    async def convert(self, ctx: Context, argument: str) -> int:
        argument = argument.lower()
        player = ctx.voice_client
        ms: int = 0

        if ctx.invoked_with == "ff" and not argument.startswith("+"):
            argument = f"+{argument}"

        elif ctx.invoked_with == "rw" and not argument.startswith("-"):
            argument = f"-{argument}"

        if match := regex.Position.HH_MM_SS.fullmatch(argument):
            ms += (
                int(match.group("h")) * 3600000
                + int(match.group("m")) * 60000
                + int(match.group("s")) * 1000
            )

        elif match := regex.Position.MM_SS.fullmatch(argument):
            ms += int(match.group("m")) * 60000 + int(match.group("s")) * 1000

        elif (match := regex.Position.OFFSET.fullmatch(argument)) and player:
            ms += player.position + int(match.group("s")) * 1000

        elif match := regex.Position.HUMAN.fullmatch(argument):
            if m := match.group("m"):
                if match.group("s") and argument.endswith("m"):
                    raise CommandError(f"Position `{argument}` is not valid")

                ms += int(m) * 60000

            elif s := match.group("s"):
                if argument.endswith("m"):
                    ms += int(s) * 60000
                else:
                    ms += int(s) * 1000

        else:
            raise CommandError(f"Position `{argument}` is not valid")

        return ms


class Color(Converter):
    async def convert(self, ctx: Context, argument: str) -> discord.Color:
        if argument.lower() == "random":
            return discord.Color.random()

        try:
            return (await MemberConverter().convert(ctx, argument)).color
        except (CommandError, BadArgument):
            pass

        try:
            return (await RoleConverter().convert(ctx, argument)).color
        except (CommandError, BadArgument):
            pass

        if not (color := get_color(argument)):
            raise CommandError(f"**#{argument}** is an invalid hex code")

        return color
