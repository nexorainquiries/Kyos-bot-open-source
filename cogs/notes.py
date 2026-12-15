import string
from async_timeout import timeout
from asyncio import (
    TimeoutError, 
    ensure_future, 
    gather, 
    sleep, 
    wait_for
)
from collections import defaultdict
from PIL import Image, ImageEnhance, ImageOps
from discord.ext.commands import (
    Greedy,
    max_concurrency
)

from helpers.context import Context
from PIL import Image
import textwrap
import discord
import arrow
import asyncio
import humanize
import datetime
import os
import http
from io import BytesIO
from http import client
from discord import app_commands, guild
from discord import AppCommandOptionType, app_commands
from discord.ext import commands, tasks
import unicodedata
import typing
import difflib
from datetime import timedelta
import time
from kyos_core import confirm as cop_is_gae
import humanfriendly
import re
import pymongo
import base64
from pymongo.mongo_client import MongoClient
import kyos_core.confirm as confirm
from bs4 import BeautifulSoup
from pymongo.server_api import ServerApi
from kyos import bot
import pytz
import aiohttp
from funcs import mod_log_chan
from helpers.ctxpaginator import Paginator
from _db_initiator import db
import kyos_core.utils as utils
import aiohttp
import kyos_core.utils as utils
import kyos_core.mod_utils as mutils
from funcs import *
from kyos_core.mod_utils import ModLogs
from helpers.antinuke.limiter import ratelimiter
import io 
import yarl
from kyos_core.converter import NewRoleConverter
from collections import defaultdict, deque
PROXY = 'http://p.webshare.io:9999'
import discord
from discord.ext import commands
from typing import Optional, List, Dict
from datetime import datetime
import secrets
import string
from aiocache import SimpleMemoryCache
from async_timeout import timeout

load_dotenv()

import secrets
import string


notes_collection = db['notes']
guilds_collection = db['guilds']
note_cache = SimpleMemoryCache()
def shorten(value: str, length: int = 20) -> str:
    if len(value) > length:
        value = value[: length - 2] + ("..." if len(value) > length else "").strip()
    return value


def generate_unique_id(length: int = 6) -> str:
    characters = string.ascii_lowercase + string.digits
    return ''.join(secrets.choice(characters) for _ in range(length))


async def get_unique_note_id(guild_id) -> str:
    while True:
        unique_id = generate_unique_id()
        exists = await notes_collection.find_one({"guild_id": guild_id, f"notes.{unique_id}": {"$exists": True}})
        if not exists:
            return unique_id


class Notes(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def fetch_notes(self, guild_id: int, group_id: str) -> Dict:
        cache_key = f"notes:{guild_id}:{group_id}"
        notes = await note_cache.get(cache_key)
        if not notes:
            note_group = await notes_collection.find_one(
                {"guild_id": guild_id, "group_id": group_id},
                projection={"notes": True, "role_restrictions": True}
            )
            if note_group:
                notes = note_group
                await note_cache.set(cache_key, notes)
        return notes or {}

    async def invalidate_cache(self, guild_id: int, group_id: str) -> None:
        cache_key = f"notes:{guild_id}:{group_id}"
        await note_cache.delete(cache_key)

    @commands.group(name="mynotes", aliases=["mn", "myn"], invoke_without_command=True)
    async def note_group(self, ctx: Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)

    @note_group.command(name="create", aliases=["add", "new"])
    async def create_note(self, ctx: Context, groupid: str, *, content: str):
        try:
            title, description = [item.strip() for item in content.split(",", 1)]
        except ValueError:
            return await ctx.send(f"**Invalid** command usage - `{ctx.prefix}mynotes create (title), (description)`")

        note_group = await self.fetch_notes(ctx.guild.id, groupid)
        role_restrictions = note_group.get("role_restrictions", [])

        if role_restrictions and not any(role.id in role_restrictions for role in ctx.author.roles):
            return await utils.send_error(ctx, "You do not have permission to add notes to this group")

        note_id = await get_unique_note_id(ctx.guild.id)
        note = {
            "title": title,
            "description": description,
            "author_id": ctx.author.id,
            "timestamp": discord.utils.format_dt(datetime.now(), "R"),
            "pinned": False,
            "archived": False
        }

        async with timeout(10):
            await notes_collection.update_one(
                {"guild_id": ctx.guild.id, "group_id": groupid},
                {"$set": {f"notes.{note_id}": note}},
                upsert=True
            )

        await self.invalidate_cache(ctx.guild.id, groupid)
        await utils.send_blurple(ctx, f"Added **new note** to `{groupid}` with ID `{note_id}`")



    @note_group.command(name="delete", aliases=["remove", "del"])
    async def delete_note(self, ctx: Context, groupid: str, noteid: str):
        note_group = await self.fetch_notes(ctx.guild.id, groupid)
        role_restrictions = note_group.get("role_restrictions", [])

        if role_restrictions and not any(role.id in role_restrictions for role in ctx.author.roles):
            return await utils.send_error(ctx, "You do not have permission to delete notes in this group")

        note = note_group.get("notes", {}).get(noteid)
        if not note:
            return await utils.send_error(ctx, f"No note found with ID `{noteid}` in group `{groupid}`")

        async with timeout(10):
            await notes_collection.update_one(
                {"guild_id": ctx.guild.id, "group_id": groupid},
                {"$unset": {f"notes.{noteid}": ""}}
            )

        await self.invalidate_cache(ctx.guild.id, groupid)
        await utils.send_blurple(ctx, f"Deleted note with ID `{noteid}` from group `{groupid}`")
        
    @note_group.command(name="edit")
    async def edit_note(self, ctx: Context, groupid: str, noteid: str, *, content: str):
        try:
            title, description = [item.strip() for item in content.split(",", 1)]
        except ValueError:
            return await ctx.send(f"**Invalid** command usage - `{ctx.prefix}mynotes edit (groupid) (noteid) (title), (description)`")
        
        note_group = await self.fetch_notes(ctx.guild.id, groupid)
        role_restrictions = note_group.get("role_restrictions", [])

        if role_restrictions and not any(role.id in role_restrictions for role in ctx.author.roles):
            return await utils.send_error(ctx, "You do not have permission to edit notes in this group")
        
        note = note_group.get("notes", {}).get(noteid)
        if not note:
            return await utils.send_error(ctx, f"No note found with ID `{noteid}` in group `{groupid}`")
        
        async with timeout(10):
            await notes_collection.update_one(
                {"guild_id": ctx.guild.id, "group_id": groupid},
                {"$set": {f"notes.{noteid}.title": title, f"notes.{noteid}.description": description}}
            )
            
        await self.invalidate_cache(ctx.guild.id, groupid)
        await utils.send_blurple(ctx, f"Edited note `{noteid}` in group `{groupid}`\n**Title** set to `{shorten(title)}`\n**Description** set to `{shorten(description)}`")
        
        
    @note_group.command(name="pin")
    async def pin_note(self, ctx: Context, groupid: str, noteid: str):
        note_group = await self.fetch_notes(ctx.guild.id, groupid)
        role_restrictions = note_group.get("role_restrictions", [])

        if role_restrictions and not any(role.id in role_restrictions for role in ctx.author.roles):
            return await utils.send_error(ctx, "You do not have permission to pin notes in this group")

        note = note_group.get("notes", {}).get(noteid)
        if not note:
            return await utils.send_error(ctx, f"No note found with ID `{noteid}` in group `{groupid}`")

        async with timeout(10):
            await notes_collection.update_one(
                {"guild_id": ctx.guild.id, "group_id": groupid},
                {"$set": {f"notes.{noteid}.pinned": True}}
            )

        await self.invalidate_cache(ctx.guild.id, groupid)
        await utils.send_blurple(ctx, f"Pinned note with ID `{noteid}` in group `{groupid}`")
    
    @note_group.command(name="unpin")
    async def unpin_note(self, ctx: Context, groupid: str, noteid: str):
        note_group = await self.fetch_notes(ctx.guild.id, groupid)
        role_restrictions = note_group.get("role_restrictions", [])

        if role_restrictions and not any(role.id in role_restrictions for role in ctx.author.roles):
            return await utils.send_error(ctx, "You do not have permission to unpin notes in this group")

        note = note_group.get("notes", {}).get(noteid)
        if not note:
            return await utils.send_error(ctx, f"No note found with ID `{noteid}` in group `{groupid}`")

        await notes_collection.update_one(
            {"guild_id": ctx.guild.id, "group_id": groupid},
            {"$set": {f"notes.{noteid}.pinned": False}}
        )

        await self.invalidate_cache(ctx.guild.id, groupid)
        await utils.send_blurple(ctx, f"Unpinned note with ID `{noteid}` in group `{groupid}`")
    
    @note_group.command(name="archive", aliases=["arc"], description="Archive a note", usage='manage_guild', brief='groupid, noteid', help='```Syntax: mynotes archive (groupid) (noteid)```')
    async def archive_note(self, ctx: Context, groupid: str, noteid: str):
        note_group = await self.fetch_notes(ctx.guild.id, groupid)
        role_restrictions = note_group.get("role_restrictions", [])

        if role_restrictions and not any(role.id in role_restrictions for role in ctx.author.roles):
            return await utils.send_error(ctx, "You do not have permission to archive notes in this group")

        note = note_group.get("notes", {}).get(noteid)
        if not note:
            return await utils.send_error(ctx, f"No note found with ID `{noteid}` in group `{groupid}`")

        await notes_collection.update_one(
            {"guild_id": ctx.guild.id, "group_id": groupid},
            {"$set": {f"notes.{noteid}.archived": True}}
        )

        await self.invalidate_cache(ctx.guild.id, groupid)
        await utils.send_blurple(ctx, f"Archived note with ID `{noteid}` in group `{groupid}`")
        
    @note_group.command(name="unarchive", description='Unarchive a note', usage='manage_guild', aliases=['unarch'], brief='groupid, noteid', help='```Syntax: mynotes unarchive (groupid) (noteid)```')
    async def unarchive_note(self, ctx: Context, groupid: str, noteid: str):
        note_group = await self.fetch_notes(ctx.guild.id, groupid)
        role_restrictions = note_group.get("role_restrictions", [])

        if role_restrictions and not any(role.id in role_restrictions for role in ctx.author.roles):
            return await utils.send_error(ctx, "You do not have permission to unarchive notes in this group")

        note = note_group.get("notes", {}).get(noteid)
        if not note:
            return await utils.send_error(ctx, f"No note found with ID `{noteid}` in group `{groupid}`")

        async with timeout(10):
            await notes_collection.update_one(
                {"guild_id": ctx.guild.id, "group_id": groupid},
                {"$set": {f"notes.{noteid}.archived": False}}
            )

        await self.invalidate_cache(ctx.guild.id, groupid)
        await utils.send_blurple(ctx, f"Unarchived note with ID `{noteid}` in group `{groupid}`")
    
    
    async def fetch_all_note_groups(self, guild_id: int):
        print(f"Fetching note groups for guild: {guild_id}")
        
        groups = await notes_collection.find({"guild_id": guild_id}).to_list(length=None)

        
        return [group["group_id"] for group in groups if "group_id" in group]


    @note_group.command(name="view", aliases=["show"])
    async def view_note(
        self, 
        ctx: Context, 
        groupid: str, 
        search: Optional[str] = None, 
        sort_by: Optional[str] = None, 
        ascending: Optional[bool] = False, 
        show_archived: Optional[bool] = False
    ):
        if groupid.lower() == "all":
            all_groups = await self.fetch_all_note_groups(ctx.guild.id)

            group_list = "\n".join(f"• `{str(gid)}`" for gid in all_groups)
            msg = await ctx.send(embed=discord.Embed(title="Available Note Groups", color=discord.Color.dark_gray(), description=group_list, timestamp=ctx.message.created_at).set_footer(text='Please provide a valid Group ID within **5 seconds**.'))

            try:
                def check(m: discord.Message):
                    return m.author == ctx.author and m.channel == ctx.channel and m.content in all_groups
                
                reply = await self.bot.wait_for("message", timeout=5.0, check=check)
                groupid = reply.content
            except Exception:
                return await utils.send_error(ctx, "Timed out No valid Group ID provided.")
            finally:
                await msg.delete()  

        note_group = await self.fetch_notes(ctx.guild.id, groupid)

        if not note_group or not note_group.get("notes"):
            return await utils.send_error(ctx, f"No notes found in the group `{groupid}`")

        notes = note_group["notes"]
        embeds = []

        filtered_notes = [
            (note_id, note) for note_id, note in notes.items()
            if (show_archived or not note.get("archived", False)) and 
            (not search or search.lower() in note["title"].lower() or search.lower() in note["description"].lower())
        ]

        if sort_by in ["title", "timestamp"]:
            filtered_notes.sort(key=lambda x: x[1][sort_by], reverse=not ascending)

        for note_id, note in filtered_notes:
            embed = discord.Embed(
                title=f"📓 {note['title']}",
                description=f"{note['description']}\n**Time:** {note['timestamp']}",
                color=discord.Color.dark_gray(),
                timestamp=ctx.message.created_at
            )
            embed.set_footer(text=f"Note ID: {note_id} • Group ID: {groupid}")
            embed.add_field(name="Author", value=f"<@{note['author_id']}>", inline=True)
            if note.get("pinned"):
                embed.add_field(name="Pinned", value="📌 Yes", inline=True)
            if note.get("archived"):
                embed.add_field(name="Archived", value="🗃️ Yes", inline=True)
            embeds.append(embed)

        if not embeds:
            return await utils.send_error(ctx, f"No notes found matching your criteria in `{groupid}`")

        await ctx.paginate(embeds)

            
async def setup(bot):
    await bot.add_cog(Notes(bot))