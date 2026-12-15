import discord, re
from discord.utils import cached_property
from discord.ext import commands, tasks
from _db_initiator import db 
import aiohttp
import datetime
from discord import Embed
from discord import Message as MessageSuper
from discord.message import Message
from typing import List, Optional, Sequence
from typing import Optional
from typing import Any, Dict
from datetime import timedelta
import io
import typing
from PIL import Image
from helpers.paginator import Paginator

def as_chunks(data, size):
    if isinstance(data, list):
        for i in range(0, len(data), size):
            yield data[i:i + size]
    elif isinstance(data, str):
        lines = data.splitlines() 
        for i in range(0, len(lines), size):
            yield lines[i:i + size]
    else:
        raise ValueError("Unsupported data type for chunking")


def strip_codeblock(content):
    if content.startswith('```') and content.endswith('```'):
        return content.strip('```')
    return content.strip('` \n')

class Flags(commands.FlagConverter, prefix='--', delimiter=' ', case_insensitive=True):
    @classmethod
    async def convert(cls, ctx, argument: str):
        argument = strip_codeblock(argument).replace(' —', ' --')
        return await super().convert(ctx, argument)
    do: str 
    limit: int

async def neutral(
    self, content: str, color: int = discord.Color.dark_gray(), emoji: str = "", **kwargs
) -> Message:
    return await self.channel.send(
        embed=Embed(
            color=color,
            description=f"{emoji} {self.author.mention}: {content}",
        ),
        **kwargs,
    )
    

MessageSuper.neutral = neutral
class plural:
    def __init__(self, value: int | List, number: bool = True, code: bool = False):
        self.value: int = len(value) if isinstance(value, list) else value
        self.number: bool = number
        self.code: bool = code

    def __format__(self, format_spec: str) -> str:
        v = self.value
        singular, sep, plural = format_spec.partition("|")
        plural = plural or f"{singular}s"
        if self.number:
            result = f"`{v}` " if self.code else f"{v} "
        else:
            result = ""

        if abs(v) != 1:
            result += plural
        else:
            result += singular

        return result
    
def shorten(value: str, length: int = 20) -> str:
    if len(value) > length:
        value = value[: length - 2] + (".." if len(value) > length else "").strip()

    return value

class Context(commands.Context):
    flags: Dict[str, Any] = {}

    @cached_property
    def replied_message(self) -> discord.Message:
        if (reference := self.message.reference) and isinstance(
            reference.resolved, discord.Message
        ):
            return reference.resolved

    async def send(self, *args, **kwargs) -> discord.Message:
        if embed := kwargs.get("embed"):
            await self.style_embed(embed)

        elif embeds := kwargs.get("embeds"):
            for embed in embeds:
                await self.style_embed(embed)

        if previous_message := kwargs.pop("previous_message", None):
            return await previous_message.edit(*args, **kwargs)

        return await super().send(*args, **kwargs)

    
    async def paginate(
        self,
        data: discord.Embed | list[discord.Embed | str],
        chunk_after: int = 10,
        entry_difference: int = 0,
        display_entries: bool = True,
        text: str = "entry|entries",
        of_text: str = None,
    ) -> discord.Message:
        if isinstance(data, discord.Embed):
            entries: int = 0
            temp_data: list[discord.Embed] = []
            embed: discord.Embed = data.copy()
            if description := data.description:
                for chunk in as_chunks(description, chunk_after):
                    _chunk = list()
                    for entry in chunk:
                        entries += 1
                        _chunk.append(
                            (f"`{entries}` " if display_entries else "") + entry
                        )

                    embed.description = "\n".join(_chunk)
                    temp_data.append(embed.copy())
            elif fields := data._fields:
                for chunk in as_chunks(fields, chunk_after):
                    embed._fields = list()
                    for field in chunk:
                        entries += 1
                        embed.add_field(**field)

                    temp_data.append(embed.copy())

            data = temp_data
        else:
            entries = len(data)

        if isinstance(data[0], discord.Embed):
            if entry_difference:
                entries -= entry_difference

            for page, embed in enumerate(data):
                await self.style_embed(embed)
                if footer := embed.footer:
                    embed.set_footer(
                        text=(
                            f"Page {page + 1}/{len(data)} "
                            + (
                                f"({plural(entries):{text}})"
                                if of_text is None
                                else f"of {of_text}"
                            )
                            + (f" ∙ {footer.text}" if footer.text else "")
                        ),
                        icon_url=footer.icon_url,
                    )
                else:
                    embed.set_footer(
                        text=(
                            f"Page {page + 1}/{len(data)} "
                            + (
                                f"({plural(entries):{text}})"
                                if of_text is None
                                else f"of {of_text}"
                            )
                            + (f" ∙ {footer.text}" if footer.text else "")
                        ),
                    )

        paginator = Paginator(self, data)
        return await paginator.start()
    
    
    
    async def style_embed(self, embed: discord.Embed) -> discord.Embed:
        if not embed.color:
            embed.color = (
                self.author.color
                if (self.author.color != discord.Color.default()) and embed.title
                else discord.Color.blue()
            )

        if not embed.author and embed.title:
            embed.set_author(
                name=self.author.name,
                icon_url=self.author.avatar if self.author.avatar else '',
            )

        if embed.title:
            embed.title = shorten(embed.title, 256)

        if embed.description:
            embed.description = shorten(embed.description, 4096)

        for field in embed.fields:
            embed.set_field_at(
                index=embed.fields.index(field),
                name="**" + field.name + "**",
                value=shorten(field.value, 1024),
                inline=field.inline,
            )

        return embed
    
    async def neutral(
        self, content: str, color: int = discord.Color.dark_gray(), emoji: str = "", **kwargs
    ) -> Message:
        return await self.send(
            embed=Embed(
                color=color,
                description=f"{emoji} {self.author.mention}: {content}",
            ),
            **kwargs,
        )