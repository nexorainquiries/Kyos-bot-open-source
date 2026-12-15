import asyncio
import datetime
import sys
from contextlib import suppress
from typing import (
    Any,
    Callable,
    Coroutine,
    Dict,
    List,
    Literal,
    Mapping,
    Optional,
    Union,
)

import discord
import humanize
import orjson
from discord import (
    Attachment,
    ButtonStyle,
    Color,
    Embed,
    Guild,
    HTTPException,
    Interaction,
    Member,
    Message,
    PartialMessage,
    Role,
    StickerItem,
    TextChannel,
    User,
    WebhookMessage,
    utils,
)
from discord.ext.commands import AutoShardedBot as AB
from discord.ext.commands import BadArgument, Command, Context, Group
from discord.ext.commands import HelpCommand as Help
from discord.ext.commands import (
    MissingPermissions,
    UserInputError,
    check,
)
from discord.ext import commands
import kyos_core.utils as utils
from discord.ext.commands import BotMissingPermissions

def find_role(guild, argument: str) -> Optional[Role]:
    for role in guild.roles:
        if role.name == "@everyone":
            continue
        if argument.lower() in role.name.lower():
            return role
    return None

class NewRoleConverter(commands.RoleConverter):
    async def convert(self, ctx: commands.Context, argument: str):
        try:
            role = await super().convert(ctx, argument)
        except BadArgument:
            role = find_role(ctx.guild, argument)
            if not role:
                await utils.send_error(ctx, f"Invalid **role**")
                return None
        
        if role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            await utils.send_error(ctx, f"You cannot **manage** that role")
            return None
        
        if role.position >= ctx.guild.me.top_role.position:
            await utils.send_error(ctx, f"I **cannot** manage that role")
            return None

        if not role.is_assignable():
            await utils.send_error(ctx, f"I **cannot** manage **application managed** roles")
            return None

        if ctx.author.id == ctx.guild.owner_id:
            return role
        
        return role