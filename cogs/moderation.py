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

async def snd_error(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.yellow(), description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: {message}"))
    return msg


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

PROXY = 'http://p.webshare.io:9999'
def parse_duration(duration: str) -> int:
    if duration[-1] in ("h", "H"):
        return int(duration[:-1]) * 3600
    elif duration[-1] in ("m", "M"):
         return int(duration[:-1]) * 60
    elif duration[-1] in ("d", "D"):
        return int(duration[:-1]) * 86400
    elif duration[-1] in ("s", "S"):
        return int(duration[:-1])
    else:
        raise ValueError("Invalid duration format.")



from typing import *

def strip_codeblock(content):
	if content.startswith('```') and content.endswith('```'):
		return content.strip('```')
	return content.strip('` \n')

class Flags(commands.FlagConverter, prefix='--', delimiter=' ', case_insensitive=True):
    @classmethod
    async def convert(cls, ctx, argument: str):
        argument = strip_codeblock(argument).replace(' —', ' --')
        
        if '--silent' in argument or '--s' in argument or '--sil' in argument:
            argument = argument.replace('--silent', '--silent True').replace('--s', '--s True').replace('--sil', '--sil True')
        
        return await super().convert(ctx, argument)

    reason: str = 'No reason provided'
    silent: bool = commands.Flag(
        name='silent',
        aliases=["s", "sil"],
        default=None
    )
    
class LockdownFlags(commands.FlagConverter, prefix='--', delimiter=' ', case_insensitive=True):
    @classmethod
    async def convert(cls, ctx, argument: str):
        argument = strip_codeblock(argument).replace(' —', ' --')
        
        if '--hidden' in argument or '--hide' in argument:
            argument = argument.replace('--hidden', '--hidden True').replace('--hide', '--hide True')
        
        return await super().convert(ctx, argument)

    hidden: bool = commands.Flag(
        name='hidden',
        aliases=["hide"],
        default=None
    )

import asyncio
from humanfriendly import format_timespan
import random
uri = os.getenv("uri")
guilds = db["guilds"]

def get_parts(params):
    params = params.replace("{embed}", "")
    return [p[1:][:-1] for p in params.split("$v")]


async def to_object(params):

    x = {}
    fields = []
    content = None
    timestamp=None
    files = []
    view = discord.ui.View()

    for part in get_parts(params):

        if part.startswith("content:"):
            content = part[len("content:") :]

        if part.startswith("url:"):
            x["url"] = part[len("url:") :]

        if part.startswith("title:"):
            x["title"] = part[len("title:") :]

        if part.startswith("description:"):
            x["description"] = part[len("description:") :]

        if part.startswith("footer:"):
            x["footer"] = part[len("footer:") :]

        if part.startswith("color:"):
            try:
                x["color"] = int(part[len("color:") :].replace(' ', '').replace('#', ''), 16)
            except:
                x["color"] = 0x2F3136

        if part.startswith("image:"):
            x["image"] = {"url": part[len("description:") :]}

        if part.startswith("thumbnail:"):
            x["thumbnail"] = {"url": part[len("thumbnail:") :]}

        if part.startswith("attach:"):
            async with aiohttp.ClientSession() as session:
                async with session.get(part[len("attach:") :].replace(' ', '')) as resp:
                    balls = await resp.read()
            files.append(
                discord.File(io.BytesIO(balls), yarl.URL(part[len("attach:") :].replace(' ', '')).name)
            )

        if part.startswith("author:"):
            z = part[len("author:") :].split(" && ")
            icon_url=None
            url=None
            for p in z[1:]:
                if p.startswith('icon:'):
                    p=p[len('icon:') :]
                    icon_url=p.replace(' ', '')
                elif p.startswith('url:'):
                    p=p[len('url:') :]
                    url=p.replace(' ', '')
            try:
                name = z[0] if z[0] else None
            except:
                name = None

            x["author"] = {"name": name}
            if icon_url:
                x["author"]["icon_url"] = icon_url
            if url:
                x["author"]["url"] = url

        if part.startswith("field:"):
            z = part[len("field:") :].split(" && ")
            value=None
            inline='true'
            for p in z[1:]:
                if p.startswith('value:'):
                    p=p[len('value:') :]
                    value=p
                elif p.startswith('inline:'):
                    p=p[len('inline:') :]
                    inline=p.replace(' ', '')
            try:
                name = z[0] if z[0] else None
            except:
                name = None
            
            if isinstance(inline, str):
                if inline == "true":
                    inline = True

                elif inline == "false":
                    inline = False

            fields.append({"name": name, "value": value, "inline": inline})

        if part.startswith("footer:"):
            z = part[len("footer:") :].split(" && ")
            text=None
            icon_url=None
            for p in z[1:]:
                if p.startswith('icon:'):
                    p=p[len('icon:') :]
                    icon_url=p.replace(' ', '')
            try:
                text = z[0] if z[0] else None
            except:
                pass
                
            x["footer"] = {"text": text}
            if icon_url:
                x["footer"]["icon_url"] = icon_url

        if part.startswith("label:"):
            z = part[len("label:") :].split(" && ")
            label='no label'
            url=None
            emoji = None
            for p in z[1:]:
                if p.startswith('link:'):
                    p=p[len('link:') :]
                    url=p.replace(' ', '')
                if p.startswith('emoji:'):
                    p=p[len('emoji:') :]
                    emoji=p.replace(' ', '')
                    
            try:
                label = z[0] if z[0] else None
            except:
                pass
                

            view.add_item(
                discord.ui.Button(
                    style=discord.ButtonStyle.link, label=label, url=url, emoji=emoji
                )
            )
            
        if part.startswith('image:'):
            z=part[len('image:') :]
            x['image']={'url': z}
            
        if part.startswith('timestamp:'):
            z=part[len('timestamp:') :].replace(' ', '')
            if z == 'true':
                timestamp=True
                
    if not x:
        embed = None
    else:
        x["fields"] = fields
        embed = discord.Embed.from_dict(x)

    if not params.count("{") and not params.count("}"):
        content = params
        
    if timestamp:
        embed.timestamp=datetime.datetime.now(__import__('pytz').timezone('America/New_York'))

    return {"content": content, "embed": embed, "files": files, "view": view}

from .antinuke import AntinukeSuccessEmbed

def resolve_command(bot: commands.Bot, command_str: str) -> commands.Command | None:
    parts = command_str.split('.')
    cmd = bot.get_command(parts[0])  
    
    if cmd is None:
        return None
    
    for part in parts[1:]:
        if isinstance(cmd, commands.Group):
            cmd = cmd.get_command(part)
            if cmd is None:
                return None
        else:
            return None
    
    return cmd

import json
COOLDOWN_SECONDS = 9
class moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.status = db['commandStatus']
        self.notes_db = db['notes']
        self.userhistory_db = db['userhistory']
        self.hardban_db = db['hardban']
        self.bans = db['bans']
        self.modstats = db['modStats']
        self.bandm_db = db['bandm']
        self.kickdm_db = db['kickDM']
        self.kick_msg = db['kicks']
        self.channelFind = db['antinukeLogs']
        self.fp_db = db['fakeperms']
        self.guildTasks = []
        self.warnmsg_db = db['warnmsg']
        self.mutes = db['mutes']
        self.penalty = self.bot.an_penalty 
        self.cache = self.bot.an_cache
        self.events = self.bot.an_events
        self.mut_r = db['mute_r']
        self.check_mute_loop.start()
        self.role_restore = {}
        self.cache_mute_role.start()
        self.hbCache.start()
        self.mute_cache = {}
        self.modhistory_db = db['modhistory']
        self.bandm_cache = {}
        self.banmsg_cache = {}
        self.hardban_cache = {}
        self.kickmsg_cache = {}
        self.lockdown_db = db['lockdown']
        self.sticky_db = db['sticky']
        self._sticky_cache: dict[int, str] = {}
        self._last_post: dict[int, float] = {}
        self.wmg_cache = {}
        self.kickdm_cache = {}
        self.hbaned_cache = {}
        self.bandmCache.start()
        self.hardbanmsg = db['hardbanmsg']
        self.banmsgCache.start()
        self.kickdmCache.start()
        self.kicmsgCache.start()
        self.hardbanCache.start()
        self.ratelimit = []
        self.ignored_db = db['ignored']
        self.update_ignored_cache.start()
        self.cmd_statuses.start()
        self._last_post: dict[int, float] = {}
        self.bot.loop.create_task(self._load_stickies())

        
    async def _load_stickies(self):
        docs = self.sticky_db.find({})
        async for doc in docs:
            self._sticky_cache[doc['_id']] = doc['message']

    async def add_sticky(self, channel_id: int, message: str):
        await self.sticky_db.update_one(
            {"_id": channel_id},
            {"$set": {"message": message}},
            upsert=True
        )
        self._sticky_cache[channel_id] = message 

    async def remove_sticky(self, channel_id: int) -> bool:
        res = await self.sticky_db.delete_one({"_id": channel_id})
        self._sticky_cache.pop(channel_id, None)  
        return res.deleted_count > 0

    async def get_sticky(self, channel_id: int) -> Optional[str]:
        return self._sticky_cache.get(channel_id)  

    async def list_stickies(self) -> dict[int, str]:
        return dict(self._sticky_cache)           
   
   
    def an_admin():
        async def predicate(ctx: commands.Context):
            dataa = ctx.bot.an_penalty.get(ctx.guild.id, {})
            admins = dataa.get("admins", [])
            if ctx.author.id == ctx.guild.owner_id or ctx.author.id in admins:
                return True
            await utils.send_error(ctx, f"Only **antinuke admins** may use this command.")
            return False
        return commands.check(predicate)

    async def add_welcome(self, channel_id: int):
        await self.welcome.update_one(
            {"_id": channel_id},
            {"$set": {}},
            upsert=True
        )

    async def remove_welcome(self, channel_id: int) -> bool:
        res = await self.welcome.delete_one({"_id": channel_id})
        return res.deleted_count > 0

    async def list_welcome(self) -> list[int]:
        cursor = self.welcome.find({})
        return [doc["_id"] async for doc in cursor]
    
    @commands.group(name='sticky', description='Manage sticky messages', usage='manage_guild', brief='subcommand, argument', aliases=['stck'],  help='```Syntax: sticky (subcommand) (arguments)```')
    @commands.guild_only()
    @utils.server_premium()
    async def sticky_group(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            return 
        
    @sticky_group.command(name="add", description="Add a sticky message to a channel", aliases=['new', 'set'], usage='manage_guild', brief='channel, message', help='```Syntax: sticky add (channel) (message)\nExample: sticky add #general Welcome to the server!```')
    @commands.has_permissions(manage_guild=True)
    async def sticky_add(
        self,
        ctx: Context,
        channel: discord.TextChannel,
        *,
        message: str
    ):
        if channel is None:
            channel = ctx.channel
        await self.add_sticky(channel.id, message)
        await utils.send_blurple(ctx,
            f"Added **sticky message** for {channel.mention}"
        )

    @sticky_group.command(name="remove", description="Remove a sticky message", aliases=['rm', 'del'], usage='manage_guild', brief='channel', help='```Syntax: sticky remove (channel)\nExample: sticky remove #general```')
    @commands.has_permissions(manage_guild=True)
    async def sticky_remove(
        self,
        ctx: Context,
        channel: discord.TextChannel
    ):
        if channel is None:
            channel = ctx.channel
        removed = await self.remove_sticky(channel.id)
        text = f"Removed **sticky message** for {channel.mention}" if removed else f"No sticky found for {channel.mention}"
        await utils.send_blurple(ctx, text)

    @sticky_group.command(name="view", description="View the sticky for a channel", aliases=['show', 'get'], usage='manage_guild', brief='channel', help='```Syntax: sticky view (channel)\nExample: sticky view #general```')
    @commands.has_permissions(manage_guild=True)
    async def sticky_view(
        self,
        ctx: Context,
        channel: discord.TextChannel = None
    ):
        if channel is None:
            channel = ctx.channel
        msg = await self.get_sticky(channel.id)
        if msg:
            await ctx.send(f"{msg}")
        else:
            await ctx.message.add_reaction('❌')

    @sticky_group.command(name="list", description="List all stickies", aliases=['lall', 'all'], usage='manage_guild', brief='None', help='```Syntax: sticky list```')
    @commands.has_permissions(manage_guild=True)
    async def sticky_list(self, ctx: Context):
        stickies = await self.list_stickies()
        if not stickies:
            return await ctx.send("❌ No stickies configured.")
        lines = []
        for cid, txt in stickies.items():
            lines.append(f"<#{cid}>")
        embed = discord.Embed(
            title='Sticky Messages',
            color=discord.Color.dark_gray(),
            description='\n'.join(lines) or "No stickies found."
        )
        await ctx.paginate(embed)
    
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        sticky = self._sticky_cache.get(message.channel.id)
        if not sticky:
            return

        now = time.time()
        last = self._last_post.get(message.channel.id, 0)
        if now - last < COOLDOWN_SECONDS:
            return
        self._last_post[message.channel.id] = now
        await ensure_future(message.channel.send(sticky))


    @commands.group(invoke_without_command=True,name='notes', aliases=['nts', 'nt', 'note'], description='View a member\'s notes', usage='manage server, manage roles', brief='subcommand')
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    @commands.cooldown(1, 6, commands.BucketType.member)
    async def notes_group(self, ctx: commands.Context, member: discord.Member = None):
        if ctx.invoked_subcommand is None:
            if member is None:
                member = ctx.author

            member_data = await self.notes_db.find_one(
                {"guild_id": ctx.guild.id, "user_id": member.id},
                {"notes": 1, "_id": 0}  
            )

            if not member_data or not member_data.get("notes"):
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No notes were found for **{member.name}**"))
            
            sorted_notes = sorted(member_data["notes"], key=lambda n: n["note_id"], reverse=True)

            embed = discord.Embed(
                color=discord.Color.light_gray(),
                title=f"Notes for {member}"
            )
            embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)

            rows = []
            for note in sorted_notes:
                rows.append(
                    f"**Note ID #{note['note_id']}**\n"
                    f"**Date:** {note['timestamp']}\n"
                    f"**Moderator:** {note['moderator']}\n"
                    f"**Note:** {note['text']}"
                )

            embed.description = "\n\n".join(rows)[:4096]
            embed.set_footer(text=f"{len(rows)} entries")
            
            await ctx.send(embed=embed)
        
    @notes_group.command(name='add', aliases=['new', 'addd', 'append'], description='Add a new note to a user', brief='member, note', help='```Syntax: notes add (member) (note)\nExample: notes add @kapo toxic```', usage='manage server, manage roles')
    @commands.cooldown(1, 6, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    async def notes_add(self, ctx: commands.Context, member: discord.Member, *, note: str):
        blacklisted_words = [
            'hello', 'yo', 'nigger', 'nigga', 'fat', 'fatass', 'diddy', 'wsg',
            'twin', 'fag', 'faggot', 'twat', 'fuck', 'shit', 'dick', 'hey', 'fagg'
        ]

        if any(word in note.lower() for word in blacklisted_words):
            return await utils.send_error(ctx, "Your **note** contains a **blacklisted word**.")

        if len(note) > 64:
            return await utils.send_error(ctx, "Please provide a **valid** note under 64 characters.")

        existing_notes = await self.notes_db.find_one(
            {"guild_id": ctx.guild.id, "user_id": member.id, "notes": {"$elemMatch": {"text": note}}}
        )
        if existing_notes:
            return await utils.send_error(ctx, f"That is **already** a note for **{member}**.")

        member_data = await self.notes_db.find_one({"guild_id": ctx.guild.id, "user_id": member.id})
        note_id = max((n["note_id"] for n in member_data["notes"]), default=0) if member_data else 0

        timestamp = discord.utils.format_dt(datetime.datetime.now())
        new_note = {
            "note_id": note_id + 1,
            "text": note,
            "timestamp": timestamp,
            "moderator": f"{ctx.author.display_name} (`{ctx.author.id}`)"
        }

        await self.notes_db.update_one(
            {"guild_id": ctx.guild.id, "user_id": member.id},
            {
                "$push": {"notes": new_note},
                "$setOnInsert": {"guild_id": ctx.guild.id, "user_id": member.id}
            },
            upsert=True
        )

        await utils.send_blurple(ctx, f"Added **note** for **{member}**")
    
    @notes_group.command(name='remove', aliases=['del', 'delete', 'rem', 'remo', 'rmv'], description='Remove a note from a member', brief='member, note id', usage='manage server, manage roles', help='```Syntax: notes remove (member) (note id)\nExample: notes remove @kapo 1```')
    @commands.cooldown(1, 6, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    async def notes_remove(self, ctx: commands.Context, member: discord.Member, note_id: int):
        member_data = await self.notes_db.find_one(
            {"guild_id": ctx.guild.id, "user_id": member.id},
            {"notes": 1, "_id": 0} 
        )

        if not member_data or not member_data.get("notes"):
            return await utils.send_error(ctx, "That member has no notes")

        notes = member_data["notes"]
        note_to_remove = next((note for note in notes if note["note_id"] == note_id), None)

        if not note_to_remove:
            return await utils.send_error(ctx, "Please provide a **valid** note ID for that member")

        await self.notes_db.update_one(
            {"guild_id": ctx.guild.id, "user_id": member.id},
            {"$pull": {"notes": {"note_id": note_id}}}
        )

        return await utils.send_blurple(ctx, f"**Removed** note **ID {note_id}** from **{member.name}**")


        
    
    @tasks.loop(minutes=30) 
    async def cmd_statuses(self):
        get_ignored_data = self.status.find({})
        command_status = {}

        async for entry in get_ignored_data:
            guild_id = entry['guild_id']
            cmds = entry.get('disabled', {})
            command_status[guild_id] = {'disabled': cmds}

        self.bot.command_status = command_status

        
    @cmd_statuses.before_loop
    async def before_cmdstats(self):
        await self.bot.wait_until_ready()
        
    @tasks.loop(minutes=30) 
    async def update_ignored_cache(self):
        get_ignored_data = self.ignored_db.find({})
        guild_ids = []
        ignored_roles = []
        ignored_channels = []
        ignored_members = []
        ignored_whitelisted = []
        
        for entry in await get_ignored_data.to_list(length=999):
            guild_id = entry['guild_id']
            roles = entry.get('roles', [])
            channels = entry.get('channels', [])
            members = entry.get('members', [])
            whl = entry.get('whitelisted', [])
            guild_ids.append(guild_id)
            ignored_roles.append(roles)
            ignored_channels.append(channels)
            ignored_members.append(members)
            ignored_whitelisted.append(whl)
        
        self.bot.ignore_cache = {
            guild_id: {
                'roles': roles,
                'channels': channels,
                'members': members,
                'whitelisted': ignored_whitelisted
            }
            for guild_id, roles, channels, members, ignored_whitelisted in zip(guild_ids, ignored_roles, ignored_channels, ignored_members, ignored_whitelisted)
        }

    @update_ignored_cache.before_loop
    async def before_update_ignored_cache(self):
        await self.bot.wait_until_ready()
    
    @commands.group(invoke_without_subcommand=True,name='ignore', aliases=['ignored', 'ign', 'igno', 'ignr'], description='Make kyos ignore users, roles, or channels in your server', usage='antinuke admin', brief='subcommand')
    @commands.cooldown(1, 6, commands.BucketType.member)
    async def ignored_group(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
        
    @ignored_group.command(name='add', aliases=['new', 'ad'], description='Ignore an object', usage='administrator', brief='role, member or channel', help='```Syntax: ignore add (object)\nExample: ignore add #general```')
    @commands.cooldown(1, 6, commands.BucketType.member)
    @an_admin()
    async def ignore_new(self, ctx: commands.Context, object: typing.Union[discord.TextChannel, discord.Member, discord.Role, str]):
        if isinstance(object, str) and object != "all":
            return await utils.send_error(ctx, f"Invalid **object type**")
        
        if isinstance(object, (discord.Role)) and object.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_error(ctx, f"You **cannot** ignore **{object.name}**")

        if isinstance(object, (discord.Member)) and object.top_role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_error(ctx, f"You **cannot** ignore **{object.name}**")

        if isinstance(object, discord.Role):
            type = "roles"
        elif isinstance(object, discord.TextChannel):
            type = "channels"
        elif isinstance(object, discord.Member):
            type = "members"
        elif isinstance(object, str):
            type = "channels"
        
        if isinstance(object, str):
            for i in ctx.guild.text_channels:
                await self.ignored_db.update_one(
                    {"guild_id": ctx.guild.id},
                    {"$push": {f"channels": i.id}},
                    upsert=True
                )
            self.update_ignored_cache.restart()
            return await utils.send_blurple(ctx, f"Now **ignoring** `{len(ctx.guild.text_channels)}` channels")
        else:
            await self.ignored_db.update_one(
                {"guild_id": ctx.guild.id},
                {"$push": {f"{type}": object.id}},
                upsert=True
            )

        self.update_ignored_cache.restart()
        return await utils.send_blurple(ctx, f"**{object.name}** is now **being ignored** by kyos.")
    
    @ignored_group.command(
        name='whitelist', 
        aliases=['exempt', 'wl', 'whl', 'white'], 
        description='Whitelist a command from the ignore system entirely', 
        usage='antinuke admin', 
        help='```Syntax: ignore whitelist (command)\nExample: ignore whitelist ban```', 
        brief='command'
    )
    @commands.cooldown(1, 6, commands.BucketType.member)
    @an_admin()
    async def ignore_whitelist(self, ctx: commands.Context, *, command: str) -> discord.Message:
        if ctx.guild.id not in self.bot.ignore_cache:
            return await utils.send_error(ctx, f"**Ignore system** hasn't been setup in this server.")
        
        cmd = self.bot.get_command(command)
        
        if cmd is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)

    
        guild_id = ctx.guild.id
        if guild_id in self.bot.ignore_cache and cmd.qualified_name in self.bot.ignore_cache[guild_id].get("whitelisted", []):
            await self.ignored_db.update_one(
                {"guild_id": ctx.guild.id},
                {"$pull": {"whitelisted": cmd.qualified_name}},
                upsert=True
            )
            self.update_ignored_cache.restart()
            return await utils.send_blurple(ctx, f"**{cmd.qualified_name}** is no-longer **whitelisted** from the ignore system")
        
        await self.ignored_db.update_one(
            {"guild_id": ctx.guild.id},
            {"$push": {"whitelisted": cmd.qualified_name}},
            upsert=True
        )

        self.update_ignored_cache.restart()

        return await utils.send_blurple(ctx, f"**{cmd.qualified_name}** is now being **whitelisted** from the ignore system")
    
    @ignored_group.command(name='whitelisted', aliases=['wled', 'exempted', 'wtl'],description='View all the ignore system whitelisted commands.', usage='antinuke admin', brief='none', help='```Syntax: ignore whitelisted```')
    @commands.cooldown(1, 6, commands.BucketType.member)
    @an_admin()
    async def ignore_wlited(self, ctx: Context) -> discord.Message:
        if ctx.guild.id not in self.bot.ignore_cache:
            return await utils.send_error(ctx, f"**Ignore system** hasn't been setup in this server.")
        
        listt = self.bot.ignore_cache[ctx.guild.id].get("whitelisted", [])
        rows = []
        for i, item in enumerate(listt, start=1):
            rows.append(f"**{item}**")
        embed  = discord.Embed(color=discord.Color.dark_gray(), title='Ignore Whitelisted')
        embed.timestamp = ctx.message.created_at
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.description = "\n".join(rows)
        return await ctx.paginate(embed)
            

    
    @ignored_group.command(name='view', aliases=['all', 'viewall', 'list', 'ls'], description='View the current ignored objects', usage='antinuke admin', brief='none', help='```Syntax: ignore list```')
    @commands.cooldown(1, 6, commands.BucketType.member)
    @an_admin()
    async def ignore_list(self, ctx: commands.Context):
        guild_id = ctx.guild.id
        if guild_id not in self.bot.ignore_cache:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **ignore objects** have been setup yet", color=discord.Color.dark_gray()))

        ignored_data = self.bot.ignore_cache[guild_id]
        roles = ignored_data.get('roles', [])
        channels = ignored_data.get('channels', [])
        members = ignored_data.get('members', [])

        role_names = [ctx.guild.get_role(role_id).mention for role_id in roles if ctx.guild.get_role(role_id) is not None]
        channel_names = [ctx.guild.get_channel(channel_id).jump_url for channel_id in channels if ctx.guild.get_channel(channel_id) is not None]
        member_names = [ctx.guild.get_member(member_id).mention for member_id in members if ctx.guild.get_member(member_id) is not None]

        message = "\n"

        if role_names:
            message += "**Roles:**\n" + "\n".join(role_names) + "\n"
        if channel_names:
            message += "**Channels:**\n" + "\n".join(channel_names) + "\n"
        if member_names:
            message += "**Members:**\n" + "\n".join(member_names) + "\n"
        
        if not (role_names or channel_names or member_names):
            message += "No objects are currently being ignored."
        embed = discord.Embed(title='Ignored Objects', url='https://discord.gg/h3sUxstPJW', description=message, color=discord.Color.dark_gray())
        embed.timestamp = ctx.message.created_at
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        return await ctx.send(embed=embed)
        
    @ignored_group.command(name='remove', aliases=['rm', 'delete', 'del'], description='Remove an ignored object', usage='administrator', brief='role, member or channel', help='```Syntax: ignore remove (object)\nExample: ignore remove #general```')
    @commands.cooldown(1, 6, commands.BucketType.member)
    @an_admin()
    async def ignore_remove(self, ctx: commands.Context, object: typing.Union[discord.TextChannel, discord.Member, discord.Role, str]):
        if isinstance(object, str) and object != "all":
            return await utils.send_error(ctx, f"Invalid **object type**")
        
        if isinstance(object, str) and object == 'all':
            await self.ignored_db.delete_many({"guild_id": ctx.guild.id})
            self.update_ignored_cache.restart()
            return await utils.send_blurple(ctx, f"**{object.name}** is now **being ignored** by kyos.")
        guild_id = ctx.guild.id

        if guild_id not in self.bot.ignore_cache:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **ignore objects** have been setup yet", color=discord.Color.dark_gray()))

        ignored_data = self.bot.ignore_cache[guild_id]

        if isinstance(object, discord.Role):
            type = "roles"
        elif isinstance(object, discord.TextChannel):
            type = "channels"
        elif isinstance(object, discord.Member):
            type = "members"
        if object.id not in ignored_data.get(type, []):
            return await utils.send_error(ctx, f"**{object.name}** is not currently being ignored.")

        await self.ignored_db.update_one(
            {"guild_id": guild_id},
            {"$pull": {f"{type}": object.id}}
        )
        self.update_ignored_cache.restart()

        return await utils.send_blurple(ctx, f"**{object.name}** is **no-longer** being ignored")

    @tasks.loop(seconds=5)
    async def clearRLimit(self):
        self.ratelimit.clear()
        
    @clearRLimit.before_loop
    async def before_clearRLimit(self):
        await self.bot.wait_until_ready()

    @commands.command(name='createembed', aliases=['ce', 'cembed', 'cem'], description='Create an embed', brief='embed code', help='```Syntax: ce (embed code)```')
    @commands.cooldown(3, 15, commands.BucketType.user)
    async def create_embed(self, ctx, *, embedcode):
        try:
            embedcode = self.embed_replacement(ctx.author, embedcode)
            await ctx.send(**await to_object(embedcode))
        except Exception as e:
            print(e)
            return await utils.send_error(ctx, f"An error occurred when parsing your embed, check out **[this page](https://docs.kyosbot.xyz/resources/embeds)** on how to create one.\n```{e}```")

    @commands.command(
        name="inviteinfo",
        usage='manage messages',
        help="```Syntax: inviteinfo (invite code)\nExample: inviteinfo kyos```",
        description='View the information of a Discord invite code',
        brief='invite code',
        aliases=["iinfo", "ii"],
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    @utils.server_premium()
    async def inviteinfo(self, ctx: commands.Context, invite: discord.Invite) -> discord.Message:

        embed = discord.Embed(title=f"Invite Info: {invite.code}")
        embed.set_thumbnail(url=invite.guild.icon)

        embed.add_field(
            name="Invite details",
            value=(
                f"**Name:** {invite.channel.name} (`{invite.channel.type}`)\n"
                f"**ID:** `{invite.channel.id}`\n"
                "**Invite Expiration:** "
                + (
                    discord.utils.format_dt(
                        invite.expires_at,
                        style="R",
                    )
                    if invite.expires_at
                    else "Never"
                )
                + "\n"
                "**Created:** "
                + discord.utils.format_dt(
                    invite.channel.created_at,
                    style="f",
                )
            ),
            inline=True,
        )
        embed.add_field(
            name="Server info",
            value=(
                f"**Name:** {invite.guild.name}\n"
                f"**ID:** `{invite.guild.id}`\n"
                "**Created:** "
                + discord.utils.format_dt(
                    invite.guild.created_at,
                    style="f",
                )
                + "\n"
                f"**Total Members:** {invite.approximate_member_count:,}\n"
                f"**Online Member:** {invite.approximate_presence_count:,}\n"
                f"**Verification Level:** {invite.guild.verification_level.name.title()}"
            ),
            inline=False,
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else '')

        view = discord.ui.View()
        for button in [
            discord.ui.Button(
                emoji=emoji,
                label=key,
                url=asset.url,
            )
            for emoji, key, asset in [
                ("📷", "Icon", invite.guild.icon),
                ("🖼️", "Banner", invite.guild.banner),
            ]
            if asset
        ]:
            view.add_item(button)

        return await ctx.send(embed=embed, view=view)

    @commands.command(
        name='warn',
        description='Warn a user',
        help='```Syntax: warn (user) (reason)\nExample: warn @kap.v2 spamming```',
        usage='manage_messages',
        brief='member, reason'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.guild_only()
    @commands.cooldown(2, 30, commands.BucketType.member)
    async def warn(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        if member == ctx.author:
            return await utils.send_error(ctx, f"You can't warn **yourself**")
        elif member.id == ctx.guild.owner_id:
            return await utils.send_error(ctx, f"You can't warn the **owner** of the server")
        elif member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
            return await utils.send_error(ctx, f"You\'re too low on the **role hierachy**")
        try:
            finderr = self.wmg_cache[ctx.guild.id]
        except KeyError:
            finderr = None
        errors = ""
        if finderr is None:
            warn_embed, view = mutils.create_warn_embed(ctx, member, reason)
            errors = await mutils.send_warn_message(member, warn_embed, view)
        else:
            custom_message = mutils.format_custom_message(finderr['warnmsg'], ctx, member, reason)
            errors = await mutils.send_warn_message(member, None, None, custom_message=custom_message)

        time = discord.utils.format_dt(datetime.datetime.now(), style='f')
        case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
        await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "warn", "reason": reason, "case_id": case_id})
        await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'warn', "time": discord.utils.format_dt(datetime.datetime.now()), "length": "N/A", "target": member.id})
        
        self.bot.dispatch('mod_log', 'Warn', member, ctx.author, case_id, ctx.guild, reason)
        return await utils.send_blurple(ctx, f"**{member.name}** has been **warned**" + errors)

    @tasks.loop(minutes=35)
    async def bandmCache(self):
        get_servers = self.bandm_db.find({})
        guild_ids = []
        banmsgs = []
        for i in await get_servers.to_list(length=999):
            get_guilds = i['guild_id']
            get_words = i['banmsg']
            guild_ids.append(get_guilds)
            banmsgs.append(get_words)
        self.bandm_cache = {guild_id: {'banmsg': banmsgs} for guild_id, banmsgs in zip(guild_ids, banmsgs)}
        
    @bandmCache.before_loop
    async def before_bandmCache(self):
        await self.bot.wait_until_ready()
    
    @tasks.loop(minutes=35)
    async def warnMsgL(self):
        get_servers = self.warnmsg_db.find({})
        guild_ids = []
        banmsgs = []
        for i in await get_servers.to_list(length=999):
            get_guilds = i['guild_id']
            get_words = i['warnmsg']
            guild_ids.append(get_guilds)
            banmsgs.append(get_words)
        self.wmg_cache = {guild_id: {'warnmsg': banmsgs} for guild_id, banmsgs in zip(guild_ids, banmsgs)}
        
    @warnMsgL.before_loop
    async def before_warnMsgL(self):
        await self.bot.wait_until_ready()
        
    @tasks.loop(minutes=35) 
    async def hbCache(self):
        get_servers = self.hardban_db.find({})
        temp_cache = defaultdict(list)  
        for entry in await get_servers.to_list(length=999):
            guild_id = entry['guild_id']
            banmsg = entry['target_id']
            temp_cache[guild_id].append(banmsg)  

        self.hbaned_cache = {guild_id: {'target_id': banmsgs} for guild_id, banmsgs in temp_cache.items()}
 
    @tasks.loop(minutes=35) 
    async def hardbanCache(self):
        get_servers = self.hardbanmsg.find({})
        guild_ids = []
        banmsgs = []
        for i in await get_servers.to_list(length=999):
            get_guilds = i['guild_id']
            get_words = i['banmsg']
            guild_ids.append(get_guilds)
            banmsgs.append(get_words)
        self.hardban_cache = {guild_id: {'banmsg': banmsgs} for guild_id, banmsgs in zip(guild_ids, banmsgs)}
        
    @hardbanCache.before_loop
    async def before_hardbanCache(self):
        await self.bot.wait_until_ready()
        
    @hbCache.before_loop
    async def before_hbCache(self):
        await self.bot.wait_until_ready()
        
    @bandmCache.before_loop
    async def before_hardbanCache(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=35)
    async def banmsgCache(self):
        get_servers = self.bans.find({})
        guild_ids = []
        banmsgs = []
        for i in await get_servers.to_list(length=999):
            get_guilds = i['guild_id']
            get_words = i['banmsg']
            guild_ids.append(get_guilds)
            banmsgs.append(get_words)
        self.banmsg_cache = {guild_id: {'banmsg': banmsgs} for guild_id, banmsgs in zip(guild_ids, banmsgs)}

    def embed_replacement(self, user: discord.Member, params: str = None):
        """Replace embed variables"""
        if params is None:
            return None
        if user is None:
            return None
        if "{user}" in params:
            params = params.replace("{user}", str(user))
        if "{user.mention}" in params:
            params = params.replace("{user.mention}", user.mention)
        if "{user.name}" in params:
            params = params.replace("{user.name}", user.name)
        if "{user.avatar}" in params:
            params = params.replace("{user.avatar}", str(user.display_avatar.url))
        if "{user.joined_at}" in params:
            params = params.replace(
                "{user.joined_at}", discord.utils.format_dt(user.joined_at, style="R")
            )
        if "{user.created_at}" in params:
            params = params.replace(
                "{user.created_at}", discord.utils.format_dt(user.created_at, style="R")
            )
        if "{user.discriminator}" in params:
            params = params.replace("{user.discriminator}", user.discriminator)
        if "{guild.name}" in params:
            params = params.replace("{guild.name}", user.guild.name)
        if "{guild.count}" in params:
            params = params.replace("{guild.count}", str(user.guild.member_count))
        if "{guild.count.format}" in params:
            params = params.replace(
                "{guild.count.format}", self.ordinal(len(user.guild.members))
            )
        if "{guild.id}" in params:
            params = params.replace("{guild.id}", user.guild.id)
        if "{guild.created_at}" in params:
            params = params.replace(
                "{guild.created_at}",
                discord.utils.format_dt(user.guild.created_at, style="R"),
            )
        if "{guild.boost_count}" in params:
            params = params.replace(
                "{guild.boost_count}", str(user.guild.premium_subscription_count)
            )
        if "{guild.booster_count}" in params:
            params = params.replace(
                "{guild.booster_count}", str(len(user.guild.premium_subscribers))
            )
        if "{guild.boost_count.format}" in params:
            params = params.replace(
                "{guild.boost_count.format}",
                self.ordinal(user.guild.premium_subscription_count),
            )
        if "{guild.booster_count.format}" in params:
            params = params.replace(
                "{guild.booster_count.format}",
                self.ordinal(len(user.guild.premium_subscribers)),
            )
        if "{guild.boost_tier}" in params:
            params = params.replace("{guild.boost_tier}", str(user.guild.premium_tier))
        if "{guild.vanity}" in params:
            params = params.replace(
                "{guild.vanity}", "/" + user.guild.vanity_url_code or "none"
            )
        if "{invisible}" in params:
            params = params.replace("{invisible}", "2f3136")
        if "{botcolor}" in params:
            params = params.replace("{botcolor}", "7b90d5")
        if "{guild.icon}" in params:
            if user.guild.icon:
                params = params.replace("{guild.icon}", user.guild.icon.url)
            else:
                params = params.replace("{guild.icon}", "https://none.none")

        return params
    
    @banmsgCache.before_loop
    async def before_banmsgCache(self):
        await self.bot.wait_until_ready()
        
    @tasks.loop(minutes=35)
    async def kicmsgCache(self):
        get_servers = self.kick_msg.find({})
        guild_ids = []
        kickmsgs = []
        for i in await get_servers.to_list(length=999):
            get_guilds = i['guild_id']
            get_words = i['kickmsg']
            guild_ids.append(get_guilds)
            kickmsgs.append(get_words)
        self.kickmsg_cache = {guild_id: {'kickmsg': kickmsgs} for guild_id, kickmsgs in zip(guild_ids, kickmsgs)}

    @kicmsgCache.before_loop
    async def before_kicmsgCache(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=35)
    async def kickdmCache(self):
        get_servers = self.kickdm_db.find({})
        guild_ids = []
        kickmsgs = []
        for i in await get_servers.to_list(length=999):
            get_guilds = i['guild_id']
            get_words = i['kickmsg']
            guild_ids.append(get_guilds)
            kickmsgs.append(get_words)
        self.kickdm_cache = {guild_id: {'kickmsg': kickmsgs} for guild_id, kickmsgs in zip(guild_ids, kickmsgs)}
    
    @kickdmCache.before_loop
    async def before_kickdmCache(self):
        await self.bot.wait_until_ready()
        
    @commands.command(
        name='bots',
        description='Clear bot messages',
        brief='amount',
        help=
        '```Syntax: bc <amount>\n'
        'Example: bc 5```',
        aliases=['botclear', 'bc']
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 14, commands.BucketType.user)
    async def purge_botmsgs(self, ctx, amount: int = None):
        if amount is None:
            await utils.send_command_help( ctx, command=ctx.command.name)
            return
        if amount > 50:
            return await utils.send_error(ctx, f"Threshold is **50** messages (`{amount}/50`)")
        await ctx.message.delete()
        await ctx.channel.purge(limit=amount, check=lambda msg: msg.author.bot)

    async def file(self, url: str, filename: str = 'kyos-web-screenshot.png'):
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                data = await resp.read()
                return discord.File(BytesIO(data), filename=filename)

    @commands.command(
        name='screenshot',
        aliases=['ss'],
        description='screenshot a website using Kyos',
        brief='screenshot (url)',
        help='```Syntax: screenshot (url)\nscreenshot https://kyosbot.xyz```'
    )
    @utils.premium_only()
    @commands.cooldown(2, 25, commands.BucketType.guild)
    async def screenshot(self, ctx: commands.Context, url: str):
        
        if not url.startswith("https://") and not url.startswith("http://"):
            return await utils.send_issue(ctx, f"Invalid **website** URL")
        
        msg = await utils.send_blurple(ctx, f"Screenshotting **{url}**...")
        async with ctx.typing():
            async with aiohttp.ClientSession() as session:
                async with session.get('https://api.microlink.io', params={'url': url, 'screenshot': 'True'}, proxy=PROXY) as resp:
                    data = await resp.json()
            
            if data.get('status') == 'fail':
                return await utils.send_error(ctx, 'Please provide a **valid** website')

            screenshot_url = data.get('data', {}).get('screenshot', {}).get('url')
            if not screenshot_url:
                return await utils.send_issue(ctx,f'Failed to retrieve screenshot of **(the site)[{url}]**')

            file = await self.file(screenshot_url)
            try:
                await msg.delete()
            except:pass
            return await ctx.reply(content=f"Screenshot of {url}", file =file)
        
    
    
    @commands.command(
        name='imageunmute',
        description='Image unmute a user from all channels.',
        brief='user',
        help=
        '```Syntax: imageunmute (user)\n'
        'Example: imageunmute @kapo_.```',
        aliases=['iunmute'],
        usage='manage_messages',
    )
    @utils.guild_perms(manage_messages=True)
    async def imageunmute(self, ctx, user: discord.Member):
        role = discord.utils.get(ctx.guild.roles, name="imuted")

        await ctx.typing()
        if role in user.roles:
            await user.remove_roles(role, reason=f"image unmute by: {ctx.author.display_name}")
            await ctx.send('👍')
        else:
            await utils.send_blurple(ctx, f'**{user}** hasn\'t been **image muted.**')

    def convert(self, time):
        pos = ["s", "m", "h", "d"]

        time_dict = {"s": 1, "m": 60, "h": 3600, "d": 3600 * 24}

        unit = time[-1]

        if unit not in pos:
            return -1
        try:
            val = int(time[:-1])
        except:
            return -2

        return val * time_dict[unit]

    @commands.command(
        name='reactionunmute',
        description='Reaction unmute a user from all channels.',
        brief='user',
        help=
        '```Syntax: reactionunmute (user)\n'
        'Example: reactionunmute @kapo_.```',
        aliases=['runmute'],
        usage='manage_messages',
    )
    @utils.guild_perms(manage_messages=True)
    async def reactionunmute(self, ctx, user: discord.Member):
        role = discord.utils.get(ctx.guild.roles, name="rmuted")

        await ctx.typing()
        if role in user.roles:
            await user.remove_roles(role, reason=f"reaction unmute by: {ctx.author.display_name}")
            await ctx.send('👍')
        else:
            await utils.send_blurple(ctx, f'**{user}** hasn\'t been **reaction muted.**')

    @commands.command(
        name='reactionmute',
        description='Reaction mute a user in all channels.',
        brief='user, time, reason',
        usage='manage_messages',
        help="```Syntax: rmute (user) (time) (reason)\nExample: rmute @kapo_. 5m stupid emoji```",
        aliases=['rmute']
    )
    @commands.cooldown(2, 7, commands.BucketType.member)
    @utils.guild_perms(manage_messages=True)
    async def reactionmute(self, ctx, user: discord.Member, time=None, *, reason='No reason provided'):
        role = discord.utils.get(ctx.guild.roles, name='rmuted')

        await ctx.typing()
        if role in user.roles:
            return await utils.send_error(ctx, f'**{user}** is already **reaction muted.**')
        if not role:
            role = await ctx.guild.create_role(name='rmuted')
            for channel in ctx.guild.channels:
                await channel.set_permissions(role, add_reactions=False)
                await asyncio.sleep(2)
        if ctx.author is ctx.guild.owner:
            pass
        if user is ctx.author:
            return await utils.send_error(ctx, f'You\'re unable to **{ctx.invoked_with}** yourself.')
        if user is ctx.guild.owner:
            return await utils.send_error(ctx, f'You\'re unable to {ctx.invoked_with} the **server owner**')
        if ctx.author.top_role.position <= user.top_role.position and ctx.author != ctx.guild.owner:
            return await utils.send_error(ctx, f'You\'re unable to **{ctx.invoked_with}** {user.mention} because they are **above** you in the role hierarchy')
        if time:
            if self.convert(time) > -1:
                    if reason:
                        tempmute = self.convert(time)
                        await user.add_roles(role, reason=f"reaction muted by: {ctx.author.display_name} // {reason}")
                        await ctx.reply('👍', mention_author=False)
                        await asyncio.sleep(tempmute)
                        await user.remove_roles(role)
                        return
                    elif not reason:
                        tempmute = self.convert(time)
                        await user.add_roles(role)
                        await ctx.reply('👍', mention_author=False, reason=f"reaction muted by: {ctx.author.display_name} // {reason}")
                        await asyncio.sleep(tempmute)
                        await user.remove_roles(role)
                        return
            elif self.convert(time) == -1:
                reason = time
                time = 'Indefinite'
                if reason:
                    await user.add_roles(role, reason=f"reaction muted by: {ctx.author.display_name} // {reason}")
                    return await ctx.reply('👍', mention_author=False)
                elif not reason:
                    await user.add_roles(role, reason=f"reaction muted by: {ctx.author.display_name} // {reason}")
                    return await ctx.reply('👍', mention_author=False)
        elif not time:
            await user.add_roles(role)
            return await ctx.reply('👍', mention_author=False)
    
    @commands.command(
        name='imagemute',
        description='Image mute a user in all channels.',
        brief='user, time, reason',
        usage='manage_messages',
        help=
        '```Syntax: (user) (time) (reason)\n'
        'Example: imute @kapo_. 5m stupid gif```',
        aliases=['imute']
    )
    @commands.cooldown(2, 7, commands.BucketType.member)
    @utils.guild_perms(manage_messages=True)
    async def imagemute(self, ctx, user: discord.Member, time=None, *, reason='No reason provided'):
        role = discord.utils.get(ctx.guild.roles, name='imuted')

        await ctx.typing()
        if role in user.roles:
            return await utils.send_error(ctx, f'**{user}** is already **image muted**')
        if not role:
            role = await ctx.guild.create_role(name='imuted')
            for channel in ctx.guild.channels:
                await channel.set_permissions(role, attach_files=False, embed_links=False)
                await asyncio.sleep(2)
        if ctx.author is ctx.guild.owner:
            pass
        if user is ctx.author:
            return await utils.send_error(ctx, f'You\'re unable to **{ctx.invoked_with}** yourself')
        if user is ctx.guild.owner:
            return await utils.send_error(ctx, f'You\'re unable to {ctx.invoked_with} the **server owner**')
        if ctx.author.top_role.position <= user.top_role.position and ctx.author != ctx.guild.owner:
            return await utils.send_error(ctx, f'You\'re unable to **{ctx.invoked_with}** {user.mention} because they are **above** you in the role hierarchy.')
        if time:
            if self.convert(time) > -1:
                    if reason:
                        tempmute = self.convert(time)
                        await user.add_roles(role, reason=f"image muted by: {ctx.author.display_name} // {reason}")
                        await ctx.send('👍')
                        await asyncio.sleep(tempmute)
                        await user.remove_roles(role)
                        return
                    elif not reason:
                        tempmute = self.convert(time)
                        await user.add_roles(role, reason=f"image muted by: {ctx.author.display_name} // {reason}")
                        await ctx.send('👍')
                        await asyncio.sleep(tempmute)
                        await user.remove_roles(role)
                        return
            elif self.convert(time) == -1:
                reason = time
                time = 'Indefinite'
                if reason:
                    await user.add_roles(role, reason=f"image muted by: {ctx.author.display_name} // {reason}")
                    return await ctx.send('👍')
                elif not reason:
                    await user.add_roles(role, reason=f"image muted by: {ctx.author.display_name} // {reason}")
                    return await ctx.send('👍')
        elif not time:
            await user.add_roles(role, reason=f"image muted by: {ctx.author.display_name} // {reason}")
            return await ctx.send('👍')
        
    @commands.command(name='modhistory', aliases=['moderatinghistory', 'mhistory', 'modevents'], description='View yours or another users moderation history', usage='manage_messages', brief='moderator', help='```Syntax: modhistory (member) (action)\nExample: modhistory @kap.v2 ban```')
    @commands.cooldown(2, 10, commands.BucketType.member)
    @utils.guild_perms(manage_messages=True)
    async def modhistory(self, ctx: Context, moderator: discord.Member, action: str = None):
        
        if moderator is None:
            moderator = ctx.author
        types = ['ban', 'jailed', 'kick', 'mute', 'unmute', 'timeout', 'untimeout', 'warn', 'hardban', 'unhardban', 'hardunban']
        if action and action not in types:
            return await utils.send_error(ctx, f"punishment **type** must be in: **{', '.join(types)}**")
        if action is None:
            check = self.modhistory_db.find({"guild_id": ctx.guild.id, "user_id": moderator.id})
        else:
            check = self.modhistory_db.find({"guild_id": ctx.guild.id, "user_id": moderator.id, "action": action})
        if check is None:
            return await utils.send_error(ctx, message=f"No **moderation history** found for user **{moderator.name}**")
        else:
            results = []
            if moderator:
                results = check

            if not results:
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No moderation history found for **{moderator.name}**", color=discord.Color.dark_gray()))

            content = discord.Embed(
                title=f"{moderator.name if moderator else ctx.guild.name}'s moderation history",
                color=discord.Color.blurple()
               )
            content.set_author(
                name=ctx.author.display_name,
                icon_url=ctx.author.avatar.url if ctx.author.avatar else None
            )
            rows = []
            for result in await results.to_list(length=500):
                date = result.get("time", "N/A")
                action = result.get("action", "Unknown")
                reason = result.get("reason", "N/A")
                length = result.get("length", "N/A")
                moder = result.get("user_id", "Unknown")
                target = result.get("target", "N/A")

                rows.append(
                    f"**Moderator <@{moder}> | `{moder}`**\n"
                    f"**Action:** {action}\n"
                    f"**Time:** {date}\n"
                    f"**Length:** {length}\n"
                    f"**Reason:** {reason}\n"
                    f"**Target:** <@{target}> | `{target}`\n"
                )

            if not rows:
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No moderation history found for **{moderator.name}**", color=discord.Color.dark_gray()))

            rows.reverse()
            content.timestamp = ctx.message.created_at

            content.description = "\n".join(rows)
            return await ctx.paginate(content, 20, 0, False)
  
    @commands.command(name='kick', aliases=['k', 'kck'], description='Kick a user from the server', help='```Syntax: kick (user) (reason)\nExample: kick @kap.v2 troll```', usage='kick_members', brief='member, reason')
    @commands.guild_only()
    @commands.cooldown(2, 12, commands.BucketType.user)
    @utils.guild_perms(kick_members=True)
    async def kick(self, ctx, member: discord.Member, *, reason: str = "No reason provided"):
        rr = 'antinuke: mass kick'
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data:
            check = fetch_data.get('kick')
            whitelisted = self.penalty.get(ctx.guild.id, {}).get('whitelisted', [])
            admins = self.penalty.get(ctx.guild.id, {}).get('admins', [])
            if check and check.get("status", False) == True and check.get("command", False) == True and ctx.author.id not in whitelisted and ctx.author.id not in admins and ctx.author.id != ctx.guild.owner_id:
                threshold = int(check.get("threshold", 3))  

                retry_after = ratelimiter(
                    bucket=f"antinuke:kick:{ctx.guild.id}",
                    key=ctx.author.id,
                    rate=threshold,
                    per=10,
                )
                penalty = check.get("punishment", 'ban')
                if retry_after:
                    if "ban" in penalty:
                        await ctx.author.ban(reason=rr)
                    elif "kick" in penalty:
                        await ctx.author.kick(reason=rr)
                    elif "stripstaff" in penalty:
                        roles = [role for role in ctx.author.roles if not role.is_assignable()]
                        await ctx.author.edit(roles=roles, reason=rr)
                    return
            pass
        pass

        if member == ctx.author:
            return await utils.send_error(ctx, f"you can't kick **yourself**")
        elif member == ctx.guild.owner:
            return await utils.send_error(ctx, f"you can't kick the **owner** of the server")
        elif member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
            return await utils.send_error(ctx, f"you\'re too low on the **role hierachy**")

        tryr = None

        if "--s" not in reason:
            try:
                tryr = self.kickdm_cache[ctx.guild.id]
            except KeyError:
                tryr = None
            kick_message_cusotm = tryr['kickmsg'] if tryr else None
            if kick_message_cusotm is None:
                warn_embed, view = mutils.create_kickmsg_embed(ctx, member, reason.replace("--s", ""))
                errors = await mutils.send_kick_message(member, warn_embed, view)
            else:
                custom_message = mutils.format_custom_message(kick_message_cusotm, ctx, member, reason.replace("--s", ""))
                if "--s" not in reason:
                    errors = await mutils.send_kick_message(member, None, None, custom_message=custom_message)   
        try:
            reason = reason.replace("--s", "")
            is_existing = await self.modstats.find_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id})
            if is_existing:
                await self.modstats.update_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id}, {"$inc": {"kicks": 1}}, upsert=True)
            else:
                await self.modstats.insert_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id, "kicks": 1, "bans": 0, "mutes": 0, "jails": 0})

            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "kick", "reason": reason, "case_id": case_id})
            await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'kick', "time": discord.utils.format_dt(datetime.datetime.now()), "length": "N/A", "target": member.id})
            await ctx.guild.kick(member, reason=f"kicked by: {ctx.author.display_name} // {reason}")
            self.bot.dispatch('mod_log', 'Kick',member, ctx.author, case_id, ctx.guild, reason)
            try:
                tryr = self.kickmsg_cache[ctx.guild.id]
            except KeyError:
                tryr = None

            ban_message_custom2 = tryr['kickmsg'] if tryr else None
            view = None

            if ban_message_custom2 is None:
                await ctx.send("👍")
            else:
                custom_message = mutils.format_custom_message(ban_message_custom2, ctx, member, reason)
                errors = await mutils.send_kick_message_response(ctx, member, None, view, custom_message=custom_message)  
        except Exception as e: return
            
    @commands.command(name='ban', description='Ban a user from the server.', aliases=['deport'],help='```Syntax: ban (member) (reason)\nExample: ban @kap.v2 trolling members```', usage='ban_members', brief='member, reason')
    @commands.guild_only()
    @utils.guild_perms(ban_members=True)
    @commands.cooldown(2, 20, commands.BucketType.user)
    async def ban(self, ctx: commands.Context, user: discord.User, *, reason: str = "No reason provided"):
        if not isinstance(ctx.channel, discord.TextChannel):
            return
        rr = 'antinuke: mass ban'
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data:
            whitelisted = self.penalty.get(ctx.guild.id, {}).get('whitelisted', [])
            admins = self.penalty.get(ctx.guild.id, {}).get('admins', [])
            check = fetch_data.get('ban')
            if check and check.get("status", False) == True and check.get("command", False) == True and ctx.author.id not in whitelisted and ctx.author.id not in admins and ctx.author.id != ctx.guild.owner_id:

                threshold = int(check.get("threshold", 3))
                retry_after = ratelimiter(
                    bucket=f"antinuke:ban:{ctx.guild.id}",
                    key=ctx.author.id,
                    rate=threshold,
                    per=10,
                )
                penalty = check.get("punishment", 'ban')
                if retry_after:
                    if "ban" in penalty:
                        await ctx.author.ban(reason="antinuke: mass ban")
                    elif "kick" in penalty:
                        await ctx.author.kick(reason="antinuke: mass ban")
                    elif "stripstaff" in penalty:
                        roles = [role for role in ctx.author.roles if not role.is_assignable()]
                        await ctx.author.edit(roles=roles, reason="antinuke: mass ban")
                    return
            pass
                
        if user == ctx.author:
            return await utils.send_issue(ctx, f"You cannot ban **yourself**")
        elif user == ctx.guild.owner:
            return await utils.send_issue(ctx, f"You cannot ban the **server owner**")
        elif user in ctx.guild.members:
            member = ctx.guild.get_member(user.id)
            if member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                return await utils.send_issue(ctx, f"Hierachy error - **{member.name}** is either above you or me")
        tryr = None

        if "--s" not in reason and isinstance(user, discord.Member):
            try:
                tryr = self.bandm_cache[ctx.guild.id]
            except KeyError:
                tryr = None
            ban_message_custom = tryr['banmsg'] if tryr else None
            if ban_message_custom is None:
                warn_embed, view = mutils.create_ban_embed(ctx, user, reason.replace("--s", ""))
                errors = await mutils.send_ban_message(user, warn_embed, view)
            else:
                custom_message = mutils.format_custom_message(ban_message_custom, ctx, user, reason.replace("--s", ""))
                if "--s" not in reason:
                    errors = await mutils.send_ban_message(user, None, None, custom_message=custom_message)             
        try:
            reason = reason.replace("--s", "")
            await self.modstats.update_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id}, {"$inc": {"bans": 1}}, upsert=True)
            await ctx.guild.ban(user, reason=f"banned by: {ctx.author.display_name} // " + reason, delete_message_days=0)
            await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'ban', "time": discord.utils.format_dt(datetime.datetime.now()), "length": "N/A", "target": user.id})
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": user.id, "mod": ctx.author.id, "action": "ban", "reason": reason, "case_id": case_id})
            self.bot.dispatch('mod_log', 'Ban',user, ctx.author, case_id, ctx.guild, reason)
            tryr2 = None
            try:
                tryr = self.banmsg_cache[ctx.guild.id]
            except KeyError:
                tryr = None

            ban_message_custom2 = tryr['banmsg'] if tryr else None
            view = None
            if ban_message_custom2 is None:
                await ctx.send("👍")
            else:
                custom_message = mutils.format_custom_message(ban_message_custom2, ctx, user, reason)
                errors = await mutils.send_ban_message_response(ctx, user, None, view, custom_message=custom_message)  
        except discord.HTTPException:
            return
        
    @tasks.loop(minutes=30) 
    async def cache_mute_role(self):
        for guild in self.bot.guilds:
            check = await self.mut_r.find_one({"guild_id": guild.id})
            if check:
                g = check['role']
                self.mute_cache[guild.id] = g
        
    @commands.command(name='modstats', description='Moderation statistics (only tracks mod action through Kyos commands)', usage='manage_messages', brief='moderator', help='```Syntax: modstats (member)\nExample: modstats @sigmamod```')
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 4, commands.BucketType.member)
    async def moderationstats(self, ctx, moderator: discord.Member = None):
        if moderator is None:
            moderator = ctx.author
            
        is_existing = await self.modstats.find_one({"guild_id": ctx.guild.id, "mod_id": moderator.id})
        if is_existing is None:
            return await utils.send_issue(ctx=ctx, message=f'No moderation statistics found for `{moderator.name}`')
        else:
            mod_stat = discord.Embed(
                title=f'Moderation Stats for {moderator.name}',
                description=f">>> **Kicks:** {is_existing.get("kicks", 0)}\n**Bans:** {is_existing.get("bans", 0)}\n**Mutes:** {is_existing.get("mutes", 0)}\n**Jails:** {is_existing.get("jails", 0)}",
                timestamp=ctx.message.created_at,
                color=discord.Color.dark_gray()      
            )
            mod_stat.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
            return await ctx.send(embed=mod_stat)
    
    
    @commands.group(name='invoke', description='Commands for setting kick, ban, or mute messages from the bot.', usage='manage_guild', brief='subcommand, argument', aliases=['msgconfig'],  help='```Syntax: invoke (subcommand) (arguments)```')
    @commands.guild_only()
    @utils.server_premium()
    async def invoke(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            return 
    
    
    @invoke.command(name='hardban', aliases=['hb', 'fullban'], descripton='Change the message the bot sends to the user upon getting hardbanned.', brief='message', usage='manage server', help='```Syntax: invoke hardban (message)```')    
    @commands.cooldown(2, 9, commands.BucketType.member)
    @commands.guild_only()
    @utils.guild_perms(manage_guild=True)
    async def invoke_hardban(self, ctx: commands.Context, *, message):
        check = await self.hardbanmsg.find_one({'guild_id': ctx.guild.id})
        if check:
            if message.lower() == "view":
                msss = check['banmsg']
                return await utils.send_blurple(ctx, f"Hardban **message** is **currently**:\n```{msss}```")
            if message.lower() in ['remove', 'del', 'delete']:
                await self.hardbanmsg.delete_many({"guild_id": ctx.guild.id})
                if ctx.guild.id in self.hardban_cache:
                    del self.hardban_cache[ctx.guild.id]
                return await utils.send_blurple(ctx, f"**Deleted** the custom **hardban** message")
        
        await self.hardbanmsg.update_one({ "guild_id": ctx.guild.id }, { "$set": { "banmsg": f"{message}"}}, upsert=True)
        self.hardban_cache[ctx.guild.id] = {'banmsg': message}
        return await utils.send_blurple(ctx, f"Hardban **message** has been updated to:\n```{message}```")
        
    @invoke.command(name='bandm', aliases=['bandmmsg'], description='Change the message the bot sends to the user upon getting banned.', usage='manage_guild', brief='message', help='```Syntax: invoke bandm (message)\nExample: invoke bandm youve been banned from {guild.name}!```')
    @commands.cooldown(2, 9, commands.BucketType.member)
    @commands.guild_only()
    @utils.guild_perms(manage_guild=True)
    async def bandm(self, ctx, *, message):
        check = await self.bandm_db.find_one({'guild_id': ctx.guild.id})
        if check:
            if message.lower() == "view":
                msss = check['banmsg']
                return await utils.send_blurple(ctx, f"Ban DM **message** is **currently**:\n```{msss}```")
            if message.lower() in ['remove', 'del', 'delete']:
                await self.bandm_db.delete_many({"guild_id": ctx.guild.id})
                if ctx.guild.id in self.bandm_cache:
                    del self.bandm_cache[ctx.guild.id]
                return await utils.send_blurple(ctx, f"**Deleted** the custom **bandm** message")
        
        
        
        await self.bandm_db.update_one({ "guild_id": ctx.guild.id }, { "$set": { "banmsg": f"{message}"}}, upsert=True)
        self.bandm_cache[ctx.guild.id] = {'banmsg': message}
        return await utils.send_blurple(ctx, f"Ban DM **message** has been updated to:\n```{message}```")
        
    @invoke.command(name='kickdm', aliases=['kickdmmessage', 'dmmessagekick'], description='Change the message the bot sends to the user upon getting kicked.', usage='manage_guild', brief='message', help='```Syntax: invoke kickdm (message)\nExample: invoke kickdm youve been kicked from {guild.name}!```')
    @commands.cooldown(2, 9, commands.BucketType.member)
    @commands.guild_only()
    @utils.guild_perms(manage_guild=True)
    async def kickdm(self, ctx, *, message):
        check = await self.kickdm_db.find_one({'guild_id': ctx.guild.id})
        if check:
            if message.lower() == "view":
                msss = check['kickmsg']
                return await utils.send_blurple(ctx, f"Kick DM **message** is **currently**:\n```{msss}```")
            if message.lower() in ['remove', 'del', 'delete']:
                await self.kickdm_db.delete_many({"guild_id": ctx.guild.id})
                if ctx.guild.id in self.kickdm_cache:
                    del self.kickdm_cache[ctx.guild.id]
                return await utils.send_blurple(ctx, f"**Deleted** the custom **kickdm** message")
        
        await self.kickdm_db.update_one({ "guild_id": ctx.guild.id }, { "$set": { "kickmsg": f"{message}"}}, upsert=True)
        self.kickdm_cache[ctx.guild.id] = {'kickmsg': message}
        return await utils.send_blurple(ctx, f"Kick DM **message** has been updated to:\n```{message}```")

        
    @invoke.command(
        name='kick',
        aliases = ['kickmsg'],
        description = 'Set the message that the bot will send upon kicking someone.',
        brief = 'message',
        usage = 'manage_guild',
        help = '```Syntax: invoke kickmessage (message)\nExample: invoke kickmessage 🥾```'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def kickmessage(self, ctx, *, message):
        check = await self.kick_msg.find_one({'guild_id': ctx.guild.id})
        if check:
            if message.lower() == "view":
                msss = check['kickmsg']
                return await utils.send_blurple(ctx, f"Kick **message** is **currently**:\n```{msss}```")
            if message.lower() in ['remove', 'del', 'delete']:
                await self.kick_msg.delete_many({"guild_id": ctx.guild.id})
                if ctx.guild.id in self.kickmsg_cache:
                    del self.kickmsg_cache[ctx.guild.id]
                return await utils.send_blurple(ctx, f"**Deleted** the custom **kick** message")
            
        await self.kick_msg.update_one({ "guild_id": ctx.guild.id }, { "$set": { "kickmsg": f"{message}"}}, upsert=True)
        self.kickmsg_cache[ctx.guild.id] = {'kickmsg': message}
        return await utils.send_blurple(ctx, f"Kick**message** has been updated to:\n```{message}```")

    @invoke.command(
        name='ban',
        aliases = ['banmsg'],
        description = 'Set the message that the bot will send upon banning someone.',
        brief = 'message',
        usage = 'manage_guild',
        help = '```Syntax: invoke banmessage (message)\nExample: invoke banmessage 🔨```'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    async def banmessage(self, ctx, *, message):
        check = await self.bans.find_one({'guild_id': ctx.guild.id})
        if check:
            if message.lower() == "view":
                msss = check['banmsg']
                return await utils.send_blurple(ctx, f"Ban **message** is **currently**:\n```{msss}```")
            if message.lower() in ['remove', 'del', 'delete']:
                await self.bans.delete_many({"guild_id": ctx.guild.id})
                if ctx.guild.id in self.banmsg_cache:
                    del self.banmsg_cache[ctx.guild.id]
                return await utils.send_blurple(ctx, f"**Deleted** the custom **ban** message")
        
        await self.bans.update_one({ "guild_id": ctx.guild.id }, { "$set": { "banmsg": f"{message}"}}, upsert=True)
        self.banmsg_cache[ctx.guild.id] = {'banmsg': message}
        return await utils.send_blurple(ctx, f"Ban **message** has been updated to:\n```{message}```")
        
    @invoke.command(
        name='warn',
        aliases = ['warnmsg'],
        description = 'Set the message that the bot will send upon warning someone.',
        brief = 'message',
        usage = 'manage_guild',
        help = '```Syntax: invoke warn (message)\nExample: invoke warn warned {user.name}```'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def warnmessage(self, ctx, *, message):
        check = await self.warnmsg_db.find_one({'guild_id': ctx.guild.id})
        if check:
            if message.lower() == "view":
                msss = check['warnmsg']
                return await utils.send_blurple(ctx, f"Warn **message** is **currently**:\n```{msss}```")
            if message.lower() in ['remove', 'del', 'delete']:
                await self.warnmsg_db.delete_many({"guild_id": ctx.guild.id})
                if ctx.guild.id in self.wmg_cache:
                    del self.wmg_cache[ctx.guild.id]
                return await utils.send_blurple(ctx, f"**Deleted** the custom **warn** message")
        
        await self.warnmsg_db.update_one({ "guild_id": ctx.guild.id }, { "$set": { "warnmsg": f"{message}"}}, upsert=True)
        self.wmg_cache[ctx.guild.id] = {'warnmsg': message}
        return await utils.send_blurple(ctx, f"Warn **message** has been updated to:\n```{message}```")
    
    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        cache_key = (member.guild.id, member.id)
        
        roles = [role.id for role in member.roles]
        self.role_restore[cache_key] = {
            "guild_id": member.guild.id,
            "user_id": member.id,
            "roles": roles
        }

    @commands.command(
        help="```Syntax: restore (member)\nExample: restore @kapo,,```", 
        brief="member", 
        description="Restore a members previous roles", 
        usage='administrator', 
        aliases=['restoreroles', 'rrestore']
    )
    @commands.cooldown(1, 10, commands.BucketType.guild)
    @utils.guild_perms(administrator=True)
    async def restore(self, ctx: commands.Context, *, member: discord.Member = None):
        if member is None:
            member = ctx.author

        async with ctx.message.channel.typing():
            cache_key = (ctx.guild.id, member.id)
            saved_roles = self.role_restore.get(cache_key)

            if saved_roles is None:
                return await utils.send_issue(ctx, f"No **roles** stored for **{member.name}**")

            to_dump = saved_roles.get("roles", [])
            
            roles = [ctx.guild.get_role(r) for r in to_dump if ctx.guild.get_role(r) is not None]
            succeed_roles = ', '.join([f"{r.name}" for r in roles if r.is_assignable()])
            await member.edit(roles=[r for r in roles if r.position < ctx.guild.get_member(self.bot.user.id).top_role.position and r != ctx.guild.premium_subscriber_role and r != '@everyone'])

            self.role_restore.pop(cache_key, None)

            await ctx.send(embed=discord.Embed(
                color=discord.Color.darker_grey(),
                description=f"{ctx.author.mention}: Added roles to **{member.name}**: {succeed_roles}"
            ))



    @commands.command(
        help="```Syntax: stripstaff (member)\nExample: stripstaff @notamodanymore```",
        description="Removes all moderation permissions from a user.",
        usage="administrator",
        brief='member',
        aliases=['remstaff', 'rstaff', 'nostaff'],
    )
    @commands.cooldown(2, 30, commands.BucketType.user)
    @utils.guild_perms(administrator=True)
    async def stripstaff(self, ctx: Context, member: discord.Member = None):
        if member is None:
            await utils.send_command_help(ctx=ctx, command=ctx.command.name)
            return

        if (
            member.top_role >= ctx.author.top_role
            and ctx.author.id != ctx.guild.owner_id
        ):
            nope = discord.Embed(
                color=discord.Color.yellow(),
                description=f"⚠️ You can't strip {member.mention}'s roles",
            )
            await ctx.send(embed=nope)
            return
        
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: **Gathering** staff roles to remove...", color=discord.Color.dark_gray()))
        dangerous_r = []
        member_roles = [role.id for role in member.roles]
        
        user_check_fp = await self.fp_db.find_one({"guild_id": ctx.guild.id, 'object': ctx.author.id})
 
        if user_check_fp:
            await self.fp_db.delete_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id})

        for role_id in member_roles:
            role_check_fp = await self.fp_db.find_one(
                {"guild_id": ctx.guild.id, "object": role_id}
            )
            if role_check_fp:
                try:
                    role_fp = ctx.guild.get_role(role_check_fp["object"])
                    if role_fp: 
                        dangerous_r.append(role_fp)
                except:continue

        
        async with ctx.channel.typing():
            for role in member.roles:
                if (
                    role.permissions.administrator
                    or role.permissions.ban_members
                    or role.permissions.mention_everyone
                    or role.permissions.moderate_members
                    or role.permissions.manage_channels
                    or role.permissions.manage_emojis_and_stickers
                    or role.permissions.manage_guild
                    or role.permissions.manage_messages
                    or role.permissions.manage_roles
                    or role.permissions.manage_webhooks
                    or role.permissions.deafen_members
                    or role.permissions.move_members
                    or role.permissions.mute_members
                    or role.permissions.moderate_members
                ):
                    try:
                        dangerous_r.append(role)
                    except:
                        continue
                    
            if len(dangerous_r) == 0:
                return await utils.send_error(ctx, f"**{member.name}** doesn't retain any **staff roles**")

            await member.edit(roles=[role for role in member.roles if role not in dangerous_r])
            embed = discord.Embed(
                color=discord.Color.dark_gray(),
                description=f"<:check:1340315223055269909> {ctx.author.mention}: **Stripped** staff roles from **{member.name}**: {', '.join(role.name for role in dangerous_r[:40])}",
            )
            await ctx.send(embed=embed)
            try:
                await msg.delete()
            except:
                pass

    @commands.group(invoke_without_command=True, name='hardban', aliases=['hb', 'fullban'], help='```Syntax: hardban (member) (reason)\nExample: hardban kap.v2 trolling members```', description='Hardban a user', usage='antinuke admin', brief='user')
    @an_admin()
    @utils.guild_perms(ban_members=True)
    @commands.cooldown(1, 3, commands.BucketType.guild)
    async def hardban(self, ctx: commands.Context, user: discord.User, *, reason: str = 'No reason given.'):
        if isinstance(user, discord.Member) and ctx.guild.me.top_role <= user.top_role:
            return await utils.send_error(ctx, f"My **top role** is not high enough to ban them.")

        if ctx.guild.id in self.hbaned_cache:
            if user.id in self.hbaned_cache[ctx.guild.id]['target_id']:
                return await utils.send_issue(ctx, f"**{user.name}** (`{user.id}`) is already hardbanned.  Maybe you meant to use `{ctx.prefix}hardunban`?")
            
        await self.hardban_db.insert_one({"guild_id": ctx.guild.id, "target_id": user.id, "time": discord.utils.format_dt(datetime.datetime.now(), style='f')})
        await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'hardban', "time": discord.utils.format_dt(datetime.datetime.now()), "length": "N/A", "target": user.id, "reason": reason})
        is_existing = await self.modstats.find_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id})
        if is_existing:
            await self.modstats.update_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id}, {"$inc": {"bans": 1}}, upsert=True)
        else:
            await self.modstats.insert_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id, "kicks": 0, "bans": 1, "mutes": 0, "jails": 0})
        case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
        await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": user.id, "mod": ctx.author.id, "action": "hardban", "reason": reason, "case_id": case_id})
        await ctx.guild.ban(
            user,
            delete_message_days=7,
            reason=f"hardban by {ctx.author} // {reason}"
        )
        self.bot.dispatch('mod_log', 'Hardban',user, ctx.author, case_id, ctx.guild, reason)
        try:
            tryr = self.hardban_cache[ctx.guild.id]
        except KeyError:
            tryr = None
            
        if ctx.guild.id in self.hbaned_cache:
            self.hbaned_cache[ctx.guild.id]['target_id'].append(user.id)
        else:
            self.hbaned_cache[ctx.guild.id] = {'target_id': [user.id]}

        ban_message_custom2 = tryr['banmsg'] if tryr else None
        view = None
        if ban_message_custom2 is None:
            await ctx.send("👍")
        else:
            custom_message = mutils.format_custom_message(ban_message_custom2, ctx, user, reason)
            await mutils.send_hardban_message(ctx, user, None, view, custom_message=custom_message)  
    

    @hardban.command(name='list', aliases=['viewall', 'view'], description='View the currently hardbanned users.', usage='antinuke admin', help='```Syntax: hardban list```', brief='none')
    @an_admin()
    @utils.guild_perms(ban_members=True)
    @commands.cooldown(1, 7, commands.BucketType.guild)
    async def hardban_list(self, ctx: Context):

        if ctx.guild.id not in self.hbaned_cache:
            return await utils.send_error(ctx, "There are no hardbanned users in this server.")
        
        ss = self.hbaned_cache[ctx.guild.id]['target_id']
        embed = discord.Embed(
            title="Hardban List",
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        embed.description = "\n".join([f"{self.bot.get_user(i) if self.bot.get_user(i) else 'Unknown' } (`{i}`)" for i in ss])
        return await ctx.paginate(embed)

    @commands.command(name='hardunban', aliases=['uhb', 'unfullban', 'unhardban'], help='```Syntax: unhardban (member) (reason)\nExample: unhardban kapo redeemed themself```', description='Unhardban a user from the server', usage='antinuke admin', brief='user')
    @an_admin()
    @utils.guild_perms(ban_members=True)
    @commands.cooldown(2, 7, commands.BucketType.user)
    async def unhardban(self, ctx: commands.Context, user: discord.User, *, reason: str = 'No reason given.'):
        if ctx.guild.id not in self.hbaned_cache:
            return await utils.send_error(ctx, f"There are no hardbanned users in this server.")
        if ctx.guild.id in self.hbaned_cache and user.id not in self.hbaned_cache[ctx.guild.id]['target_id']:
            return await utils.send_error(ctx, f"**{user.name}** is not **hardbanned**")
        
        await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "reason": reason, "action": 'hardunban', "time": discord.utils.format_dt(datetime.datetime.now()), "length": "N/A", "target": user.id})
        await self.hardban_db.delete_many({"guild_id": ctx.guild.id, "target_id": user.id})
        case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
        await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": user.id, "mod": ctx.author.id, "action": "unhardban", "reason": reason, "case_id": case_id})
        if ctx.guild.id in self.hbaned_cache:
            if user.id in self.hbaned_cache[ctx.guild.id]['target_id']:
                self.hbaned_cache[ctx.guild.id]['target_id'].remove(user.id)
        else:
            self.hbaned_cache[ctx.guild.id] = {'target_id': []}
        try:
            await ctx.guild.unban(user, reason=f"hardunban by {ctx.author.display_name} // {reason}")
        except:
            pass


        self.bot.dispatch('mod_log', 'Hardunban',user, ctx.author, case_id, ctx.guild, reason)
        return await ctx.send("👍")
        
    @commands.command(name='mute', descripton='Mute a member.', help='```Syntax: mute (member) (duration) (reason)\nExample: mute @kyos 5m breaking rules```', brief='member, duration, reason', usage='moderate_members')
    @commands.guild_only()
    @utils.guild_perms(moderate_members=True)
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def mute(self, ctx, member: discord.Member, duration: str = "2h", *, reason: str = None):
        try:
            seconds = humanfriendly.parse_timespan(duration)
        except:
            return await utils.send_error(ctx, message="Invalid duration. Please input `h = hours`, `m = minutes` or `d = days` in the duration command argument. Example: `5h`")
            
        if member == ctx.author:
            try:
                return await utils.send_error(ctx, message=f"You can't **mute** yourself.")
            except (discord.Forbidden, discord.HTTPException):
                return
        elif member == ctx.guild.owner:
            try:
                return await utils.send_error(ctx, message=f"You can't **mute** the owner of the server.")
            except (discord.Forbidden, discord.HTTPException):
                return
        elif member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
            try:
                return await ctx.send(embed=discord.Embed(description=f"<:cross:1340315221499187321> : **{member.name}'s** top role is higher or equal to yours, you can't do that."))
            except (discord.Forbidden, discord.HTTPException):
                return
            
        if reason is None:
            reason = "No reason given."
            
        check = await self.mut_r.find_one({"guild_id": ctx.guild.id})
        if check is None:
            return await utils.send_error(ctx, message=f"A **mute role** is not configured, run `{ctx.prefix}setupmute` to setup muting.")
        
        mute_role_id = check['role']
        muterole = ctx.guild.get_role(mute_role_id)
        
        try:
            is_existing = await self.modstats.find_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id})
            if is_existing:
                await self.modstats.update_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id}, {"$inc": {"mutes": 1}}, upsert=True)
            else:
                await self.modstats.insert_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id, "kicks": 0, "bans": 0, "mutes": 1, "jails": 0})
            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'mute', "time": discord.utils.format_dt(datetime.datetime.now()), "length": duration if duration else 'indefinite', "target": member.id})
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "mute", "reason": reason, "case_id": case_id})
            await member.add_roles(muterole, reason=f"Muted by {ctx.author.display_name} // " + reason)
            time = datetime.datetime.now()
            if duration is not None:
                await self.mutes.insert_one({
                "guild_id": ctx.guild.id,
                "user_id": member.id,
                "moderator_id": ctx.author.id,
                "start_time": time,
                "end_time": time + datetime.timedelta(seconds=seconds),
                "reason": reason
                })
            self.bot.dispatch('mod_log', f'Mute | Duration: {format_timespan(seconds) if duration else 'Indefinite'}',member, ctx.author, case_id, ctx.guild, reason)
            return await utils.send_blurple(ctx, message=f"**{member.name}** has been muted for **{format_timespan(seconds)}**")
        except (discord.Forbidden, discord.HTTPException):
            return
    
    @commands.group(invoke_without_command=True, name='unmute', descripton='Unmute a member.', help='```Syntax: unmute (member)\nExample: unmute @kapo```', brief='member', usage='moderate_members')
    @commands.guild_only()
    @utils.guild_perms(moderate_members=True)
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def unmute(self, ctx, member: discord.Member):
            
        if member == ctx.author:
            try:
                return await utils.send_error(ctx, message=f"You can't **unmute** yourself.")
            except (discord.Forbidden, discord.HTTPException):
                return
        elif member == ctx.guild.owner:
            try:
                return await utils.send_error(ctx, message=f"You can't **unmute** the owner of the server.")
            except (discord.Forbidden, discord.HTTPException):
                return
        elif member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
            try:
                return await ctx.send(embed=discord.Embed(description=f"<:cross:1340315221499187321> : **{member.name}'s** top role is higher or equal to yours, you can't do that."))
            except (discord.Forbidden, discord.HTTPException):
                return
            
        check = await self.mut_r.find_one({"guild_id": ctx.guild.id})
        if check is None:
            return await utils.send_error(ctx, message=f"A **mute role** is not configured, run `{ctx.prefix}setupmute` to setup muting.")
        
        mute_role_id = check['role']
        muterole = ctx.guild.get_role(mute_role_id)
        if muterole not in member.roles:
            return await utils.send_error(ctx, message=f"**{member.name}** is not muted.")
        
        try:
            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'unmute', "time": discord.utils.format_dt(datetime.datetime.now()), "length": 'N/A', "target": member.id})
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "unmute", "reason": "No reason.", "case_id": case_id})
            await member.remove_roles(muterole, reason=f"Unmuted by {ctx.author.display_name}")
            
            checg = await self.mutes.find_one({"guild_id": ctx.guild.id, "user_id": member.id})
            if checg is not None:
                await self.mutes.delete_many({"guild_id": ctx.guild.id, "user_id": member.id})
            return await utils.send_blurple(ctx, message=f"**{member.name}** has been unmuted.")
        except (discord.Forbidden, discord.HTTPException):
            return
    
    @unmute.command(name='all', description='Unmute every muted user', help='```Syntax: unmute all```', usage='administrator', brief='none', aliases=['everyone'])
    @commands.guild_only()
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 10000, commands.BucketType.guild)
    async def unmuteall(self, ctx: Context) -> discord.Message:
        check = self.mute_cache.get(guild.id)
        
        if check is None:
            return await utils.send_error(ctx, message=f"A **mute role** is not configured, run `{ctx.prefix}setupmute` to setup muting.")
        
        muterole = ctx.guild.get_role(check)
        if len(muterole.members) == 0:
            return await utils.send_error(ctx, f"Nobody is **currently** muted")
        
        if muterole.position >= ctx.guild.me.top_role.position:
            return await utils.send_error(ctx, f"The **mute role** is above me, I can't **add/remove** it **from/to** members")
        
        await utils.send_blurple(ctx, f"**Unmuting** `{len(muterole.members)}` member(s)...")
        await asyncio.gather(*(member.remove_roles(muterole) for member in muterole.members))
            
    
    @tasks.loop(minutes=1)
    async def check_mute_loop(self):
        now = datetime.datetime.now()
        expired_mutes = self.mutes.find({})
        try:
            for mute in await expired_mutes.to_list(length=999):
                if mute['end_time'] <= now:
                    guild = self.bot.get_guild(mute["guild_id"])
                    if guild:
                        member = guild.get_member(mute["user_id"])
                        if member:
                            __ = self.mute_cache.get(guild.id)
                            muterole = guild.get_role(__)
                            if muterole:
                                await member.remove_roles(muterole, reason="mute expired")
                                try:
                                    await member.edit(mute=False, suppress=False)
                                except:pass
                                await self.mutes.delete_one({"guild_id": guild.id, "user_id": member.id})
        except Exception: 
            return
    
    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        if not guild.me.guild_permissions.ban_members:
            return
        
        ss = self.hbaned_cache.get(guild.id)
        if ss and user.id in ss.get("target_id"):
            await ensure_future(guild.ban(discord.Object(user.id), reason="hardbanned user, must be manually unbanned"))

        
        
            
    @commands.group(invoke_without_command=True, name='timeout', descripton='Timeout a user.', help='```Syntax: (member) (duration) (reason)\nExample: timeout @kapo 5m breaking rules```', brief='member, duration, reason', usage='moderate_members')
    @commands.guild_only()
    @utils.guild_perms(moderate_members=True)
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def timeout(self, ctx, member: discord.Member, duration: str = "5m", *, reason: str = "No reason provided"):
        
        if member.guild_permissions.administrator:
            return await utils.send_error(ctx, f"**{member.name}** cannot be timed-out, they have the **administrator** permission.")
        if member == ctx.author:
            try:
                return await utils.send_error(ctx, message=f"You can't **timeout** yourself.")
            except (discord.Forbidden, discord.HTTPException):
                return
        elif member == ctx.guild.owner:
            try:
                return await utils.send_error(ctx, message=f"You can't **timeout** the owner of the server.")
            except (discord.Forbidden, discord.HTTPException):
                return
        elif member.top_role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            try:
                return await ctx.send(embed=discord.Embed(description=f"<:cross:1340315221499187321> : **{member.name}'s** top role is higher or equal to yours, you can't do that."))
            except (discord.Forbidden, discord.HTTPException):
                return
            
        try:
            seconds = humanfriendly.parse_timespan(duration)
        except:
            return await utils.send_error(ctx, message="Invalid duration. Please input `h = hours`, `m = minutes` or `d = days` in the duration command argument. Example: `5h`")
        
        try:
            is_existing = await self.modstats.find_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id})
            if is_existing:
                await self.modstats.update_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id}, {"$inc": {"mutes": 1}}, upsert=True)
            else:
                await self.modstats.insert_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id, "kicks": 0, "bans": 0, "mutes": 1, "jails": 0})
            await member.timeout(timedelta(seconds=seconds),  reason=f"timed out by: {ctx.author.display_name} // " + reason)
            await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'timeout', "time": discord.utils.format_dt(datetime.datetime.now()), "length": duration if duration else 'N/A', "target": member.id})
            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            self.bot.dispatch('mod_log', f'Timeout | Duration: {format_timespan(seconds)}',member, ctx.author, case_id, ctx.guild, reason)
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "timeout", "reason": reason, "case_id": case_id})
            return await utils.send_blurple(ctx, message=f"**{member.name}** has been timed out for **{format_timespan(seconds)}**")
        except (discord.Forbidden, discord.HTTPException):
            return
    
    @timeout.command(name='list', aliases=['view', 'viewall', 'out'], description='View the currently timed-out members', usage='moderate_members', brief='none', help='```Syntax: timeout list```')
    @commands.guild_only()
    @utils.guild_perms(moderate_members=True)
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def timeoutlist(self, ctx: Context) -> discord.Message:
        lis = [member.mention for member in ctx.guild.members if member.is_timed_out()]
        if len(lis) == 0:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **timed-out** members found", color=discord.Color.dark_gray()))
        
        lis = "\n".join(m for m in lis)
        embed = discord.Embed(title='Timeout List', description=lis, color=discord.Color.dark_gray())
        return await ctx.paginate(embed)    
    
    
    @commands.command(name='softban', aliases=['sfban', 'lightban'], help='```Example: softban @troll spamming```', usage='ban_members', brief='member, reason')
    @commands.guild_only()
    @utils.guild_perms(ban_members=True)
    @commands.cooldown(3, 10, commands.BucketType.member)
    async def softban(self, ctx, member: discord.User, *, reason: str = "No reason given."):
        rr = 'antinuke: mass ban'
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is not None:
            check = fetch_data.get('ban')
            if check and check.get("status", False) == True and check.get("command", False) == True:
                threshold = int(check.get("threshold", 3))  

                retry_after = ratelimiter(
                    bucket=f"antinuke:ban:{ctx.guild.id}",
                    key=ctx.author.id,
                    rate=threshold,
                    per=10,
                )
                penalty = check.get("punishment", 'ban')
                if retry_after:
                    if "ban" in penalty:
                        await ctx.author.ban(reason=rr)
                    elif "kick" in penalty:
                        await ctx.author.kick(reason=rr)
                    elif "stripstaff" in penalty:
                        roles = [role for role in ctx.author.roles if not role.is_assignable()]
                        await ctx.author.edit(roles=roles, reason=rr)
                    logChannel = await self.channelFind.find_one({"guild_id": ctx.guild.id})
                    if logChannel:
                        channels = logChannel['channel']
                        channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                        if channel:
                            await channel.send(embed=await AntinukeSuccessEmbed(
                                member=ctx.author, 
                                action="Mass ban", 
                                punishment=str(penalty), 
                                thumbnail=ctx.guild.icon if ctx.guild.icon else None, 
                                limit=str(threshold)
                            ))
                    return
                
        if member in ctx.guild.members:
            mem = ctx.guild.get_member(member.id)
            if mem.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                return await utils.send_error(ctx, message=f"**{member.name}'s** top role is equal or above yours.")
        
        if member == ctx.author:
            return await utils.send_error(ctx, message=f"You can't **softban** yourself.")
            
        try:
            is_existing = await self.modstats.find_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id})
            if is_existing:
                await self.modstats.update_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id}, {"$inc": {"bans": 1}}, upsert=True)
            else:
                await self.modstats.insert_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id, "kicks": 0, "bans": 1, "mutes": 0, "jails": 0})
            await ctx.guild.ban(member, delete_message_days=7, reason=f"Done by {ctx.author.display_name} //" + reason)
            await ctx.guild.unban(member, reason=f"mod: {ctx.author.display_name} // " + reason)
            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            self.bot.dispatch('mod_log', f'Softban',member, ctx.author, case_id, ctx.guild, reason)
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "softban", "reason": reason, "case_id": case_id})
            
            await ctx.send("👍")
        except Exception as e:
            return await utils.send_error(ctx, message=f"Unknown exception in command **softban:**\n```{e}```")
            
            
    @commands.command(name='untimeout', description='Untimeout a user.', help='```Syntax: untimeout (member)\nExample: untimeout @kapo```', aliases=['untime'],usage='moderate_members', brief='member')
    @commands.guild_only()
    @utils.guild_perms(moderate_members=True)
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def mod_cmd_unmute(self, ctx, member: discord.Member):
        if member == ctx.author:
            try:
                return await utils.send_error(ctx, message=f"You can't unmute yourself.")
            except (discord.Forbidden, discord.HTTPException):
                return
        elif member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
            try:
                return await utils.send_error(ctx, message=f"**{member.name}'s** top role is higher or equal to yours.")
            except (discord.Forbidden, discord.HTTPException):
                return
            
        if not member.is_timed_out():
            try:
                return await utils.send_error(ctx, message=f"**{member.name}** is not **timed-out**.")
            except (discord.Forbidden, discord.HTTPException):
                return
            
        try:
            time = timedelta(seconds=0)
            await member.timeout(time, reason=f"Done by {ctx.author.display_name}")
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            self.bot.dispatch('mod_log', f'Untimeout',member, ctx.author, case_id, ctx.guild, 'No reason provided')
            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            await self.modhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "action": 'untimeout', "time": discord.utils.format_dt(datetime.datetime.now()), "length": "N/A", "target": member.id})
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "untimeout", "reason": "N/A", "case_id": case_id})
            return await utils.send_blurple(ctx, message=f"**{member.name}** is **no longer** timed-out.")
        except (discord.Forbidden, discord.HTTPException):
            return
        
    @commands.command(name='setupmute', aliases=['smute'], description='Sets up the mute role.', usage='manage_guild', brief='None', help='```Syntax: setupmute```')
    @utils.guild_perms(administrator=True)
    @commands.bot_has_permissions(administrator=True)
    @commands.cooldown(1, 240, commands.BucketType.guild)
    async def setupmute(self, ctx):
        rr = None
        rr = discord.utils.get(ctx.guild.roles, name='Muted')
        if rr is not None:
            return await utils.send_error(ctx, message=f"A **mute role** is already setup.")
        try:
            msg = await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: **Setting up please wait...** <a:kyos_loading:1221900467135582331>"))
            muterole = await ctx.guild.create_role(name='Muted', color=discord.Color.red(), mentionable=False, reason=f'mute setup by {ctx.author.display_name}')
            jail_deny_voice2 = discord.PermissionOverwrite(connect=False)
            jail_deny_text2 = discord.PermissionOverwrite(send_messages=False)
            for channel in ctx.guild.channels:
                if isinstance(channel, discord.TextChannel):
                    await channel.set_permissions(muterole, overwrite=jail_deny_text2)
                    await asyncio.sleep(3)
                elif isinstance(channel, discord.VoiceChannel):
                    await channel.set_permissions(muterole, overwrite=jail_deny_voice2)
                    await asyncio.sleep(3)
            check = await self.mut_r.find_one({"guild_id": ctx.guild.id})
            if check is not None:
                await self.mut_r.update_one({"guild_id": ctx.guild.id}, {"$set": {"role": muterole.id}})
            else:
                await self.mut_r.insert_one({"guild_id": ctx.guild.id, "role": muterole.id})
            await msg.edit(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Mute system successfully setup", color=discord.Color.dark_gray()))
        except:
            return utils.send_issue(ctx, f"Please check my **permissions!**")
    
    
    
    @commands.command(name='slowmode', aliases=['sm', 'slow'], brief='duration, channel', description="Set the slowmode for a channel.", help="```Syntax: slowmode (duration) (channel)Example: slowmode 30s #chat```", usage='manage_channels')
    @commands.guild_only()
    @utils.guild_perms(manage_channels=True)
    @utils.guild_perms(manage_channels=True)
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def mod_cmd_slow(self, ctx, duration: str, channel: discord.TextChannel = None):
        if channel is None:
            channel = ctx.channel
        if not isinstance(ctx.channel, discord.TextChannel):
            return await utils.send_error(ctx, f"Channel must be a **text channel**")
        
        if duration == 'off':
            await channel.edit(slowmode_delay=None, reason=f"mod responsible: {ctx.author.display_name}")
            return await utils.send_blurple(ctx, f"Disabled **message delay** in {channel.jump_url}")
        
        try:
            seconds = humanfriendly.parse_timespan(duration)
        except:
            return await utils.send_error(ctx, message="Invalid duration. Please input `h = hours`, `m = minutes` or `d = days` in the duration command argument. Example: `5h`")
        
        if seconds > 21600:
            return await utils.send_error(ctx, f"Duration cannot **exceed** `6 hours`")

        try:
            await channel.edit(slowmode_delay=seconds, reason=f"mod responsible: {ctx.author.display_name}")
            return await utils.send_blurple(ctx, message=f"Set the **message delay** to `{duration}` in {channel.jump_url}")
        except (discord.HTTPException, discord.Forbidden):
            return
    
    def is_whitelisted_or_admin(self, ctx, guild_id):
        if guild_id not in self.penalty:
            return True

        whitelisted = self.penalty[guild_id].get('whitelisted', [])
        admins = self.penalty[guild_id].get('admins', [])
        if ctx.author.id in whitelisted or ctx.author.id in admins:
            return True
        return False

    @commands.group(
        invoke_without_command=True,
        usage="manage_roles",
        aliases=['r'],
        brief="member, role",
        description="Add or remove role(s) from a member",
        help="```Syntax: role (member) (role(s))\nExample: role @kyos administrator```"
    )
    @utils.guild_perms(manage_roles=True)
    @commands.cooldown(2, 11, commands.BucketType.member)
    async def role(self, ctx, member: discord.Member, *, roles: str):
        roles_list = roles.split(", ")
        roles = [await NewRoleConverter().convert(ctx, r) for r in roles_list]

        if any(r is None for r in roles):
            return

        if len(roles) == 0:
            await utils.send_command_help(ctx, ctx.command.name)
            return

        if len(roles) > 7:
            await utils.send_error(ctx, f"You can only input 7 roles, `{len(roles)}/7`")
            return

        for rr in roles:
            if (
                await utils.an_dangerous_role(rr)
                and ctx.author.id != ctx.guild.owner_id
                and not self.is_whitelisted_or_admin(ctx, ctx.guild.id)
            ):
                fetch_data = self.cache.get(ctx.guild.id)
                if fetch_data:
                    check = fetch_data.get("permissions", {})
                    if check.get("command") and check.get("status"):
                        return await utils.send_error(
                            ctx,
                            "You aren't allowed to **grant roles** with **dangerous permissions** due to this server's antinuke settings."
                        )

        current_roles = set(member.roles)
        target_roles = set(roles)

        roles_to_add = target_roles - current_roles
        roles_to_remove = current_roles & target_roles

        if not roles_to_add and not roles_to_remove:
            return await utils.send_error(ctx, "You **cannot** manage those roles.")

        meh = list(roles_to_add - roles_to_remove)
        roles_final = list(current_roles - roles_to_remove) + meh
        await member.edit(
            roles=roles_final,
            reason=f"roles modified by: {ctx.author.display_name}"
        )

        added_roles = [r.mention for r in roles_to_add]
        removed_roles = [r.mention for r in roles_to_remove]

        if added_roles and removed_roles:
            action_msg = f"<:check:1340315223055269909> {ctx.author.mention}: Edited **{member.name}'s** roles"
            role_mentions = ", ".join([f"**+{r}**" for r in added_roles] + [f"**-{r}**" for r in removed_roles])
        elif added_roles:
            action_msg = f"<:plus_kyos:1220200599669313537> {ctx.author.mention}: Added {', '.join(added_roles)} to **{member.name}**"
            role_mentions = ""
        elif removed_roles:
            action_msg = f"<:minus_kyos:1220200598310223943> {ctx.author.mention}: Removed {', '.join(removed_roles)} from **{member.name}**"
            role_mentions = ""
        else:
            return await utils.send_error(ctx, "No role changes were made.")

        await ctx.send(
            embed=discord.Embed(
                description=f"{action_msg}{(': ' + role_mentions) if role_mentions else ''}",
                color=discord.Color.dark_gray()
            )
        )



    @role.command(name='restore', aliases=['rest', 'rst', 'rstr'], description='Restore a members previous roles', help='```Syntax: role restore (member)\nExample: role restore @kap.v2```', usage='administrator', brief='member')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    @utils.guild_perms(administrator=True)
    async def r_restore(self, ctx: commands.Context, member: discord.Member):
        return await ctx.invoke(self.bot.get_command('restore'), member=member)
        
    @role.command(
        aliases = ['cr'],
        usage = 'manage_roles',
        description='Create a role.',
        brief= 'role',
        help = '```Syntax: role create (role)\nExample: role create idfk```'
    )
    @utils.guild_perms(manage_roles=True)
    async def create(self, ctx: Context, *, name):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is not None:
            check = fetch_data.get('rolecreation')
            if check and check.get("status", False) == True:
                reason = "antinuke: mass role creation"

                whitelisted = self.penalty[ctx.guild.id]['whitelisted']
                admins = self.penalty[ctx.guild.id]['admins']

                if ctx.author.id in whitelisted or ctx.author.id in admins or ctx.author.id == ctx.guild.owner_id:
                    pass

                threshold = int(check.get("threshold", 3))
                retry_after = ratelimiter(
                    bucket=f"antinuke:rolecreation:{ctx.guild.id}",
                    key=ctx.author.id,
                    rate=threshold,
                    per=15,
                )
                penalty = check.get("punishment", 'ban')

                if retry_after:
                    try:

                        if "ban" in penalty:
                            await ctx.author.ban(reason=reason)
                        elif "kick" in penalty:
                            await ctx.author.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            roles = [r for r in ctx.author.roles if not r.is_assignable()]
                            await ctx.author.edit(roles=roles, reason=reason)

                    except Exception as e:
                        print(e)
                        return
                else:
                    pass
        await ctx.guild.create_role(name=name)
        await ctx.neutral(f"Created the role **{name}**")
        return

    @role.command(
        aliases = ['del'],
        usage = 'manage_roles',
        description = 'Delete a role.',
        brief = 'role',
        help = '```Syntax: role delete (role)\nExample: role delete idfk```'
    )
    @utils.guild_perms(manage_roles=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def delete(self, ctx: commands.Context, *, role: typing.Union[ discord.Role, str]):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is not None:
            check = fetch_data.get('roledeletion')
            if check and check.get("status", False) == True:
                reason = "antinuke: mass role deletion"

                whitelisted = self.penalty[ctx.guild.id]['whitelisted']
                admins = self.penalty[ctx.guild.id]['admins']

                if ctx.author.id in whitelisted or ctx.author.id in admins:
                    return

                threshold = int(check.get("threshold", 3))
                retry_after = ratelimiter(
                    bucket=f"antinuke:roledeletion:{ctx.guild.id}",
                    key=ctx.author.id,
                    rate=threshold,
                    per=15,
                )
                penalty = check.get("punishment", 'ban')

                if retry_after:
                    try:

                        if "ban" in penalty:
                            await ctx.author.ban(reason=reason)
                        elif "kick" in penalty:
                            await ctx.author.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            roles = [r for r in ctx.author.roles if not r.is_assignable()]
                            await ctx.author.edit(roles=roles, reason=reason)

                        logChannel = await self.channelFind.find_one({"guild_id": ctx.guild.id})
                        if logChannel:
                            channels = logChannel['channel']
                            channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                            if channel:
                                await channel.send(embed=await AntinukeSuccessEmbed(
                                    member=ctx.author,
                                    action="Mass role deletion",
                                    punishment=str(penalty),
                                    thumbnail=ctx.guild.icon,
                                    limit=str(threshold)
                                ))
                    except Exception as e:
                        return
                else:
                    pass
        if isinstance(role, discord.Role):
            r=role
            if r.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                return await utils.send_issue(ctx, f"You cannot **delete** a role that is higher than your top role.")
            if r.position >= ctx.guild.me.top_role.position:
                return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher than me.**")
            if ctx.author.id == ctx.guild.owner_id:
                pass
            if not role.is_assignable():
                return await utils.send_error(ctx, f"I can't delete a **managed** role.")
            else:
                await r.delete(reason=f'Deleted by {ctx.author}')
                return await utils.send_blurple(ctx, f"Deleted the role: **{role}**")
        if isinstance(role, str):
            r=role.lower()
            roles=[role.name.lower() for role in ctx.guild.roles if role.is_assignable() and r in role.name.lower()]
            closest=difflib.get_close_matches(role.lower(), roles,n=1, cutoff=0)
            if closest:
                for role in ctx.guild.roles:
                    if role.name.lower() == closest[0].lower():
                        rr=role
                if rr.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                    return await utils.send_issue(ctx, f"You cannot **delete** a role that is higher than your top role!")
                if rr.position >= ctx.guild.me.top_role.position:
                    return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
                if ctx.author.id == ctx.guild.owner_id:
                    pass
                if not role.is_assignable():
                    return await utils.send_error(ctx, f"I can't delete a **managed** role.")
                else:
                    await rr.delete(reason=f'Deleted by {ctx.author}')
                    return await utils.send_blurple(ctx, f"Deleted the role: **{role}**")
        else:
            return await utils.send_issue(ctx, f"I could not find the role: **{role}**")

    @role.command(
        aliases = ['hois', 'hoisted'],
        usage = 'manage_roles',
        description = 'Hoist a role.',
        brief = 'role',
        help = '```Syntax: role hoist (role)\nExample: role hoist managers```'
    )
    @utils.guild_perms(manage_roles=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def hoist(self, ctx, *, role: typing.Union[ discord.Role, str]):
        if isinstance(role, discord.Role):
            r=role
            if r.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                return await utils.send_issue(ctx, f"You cannot edit a role that is higher than your top role!")
            if r.position >= ctx.guild.me.top_role.position:
                return await utils.send_issue(ctx, f"I don't have access to that role since it is higher than me!")
            if ctx.author.id == ctx.guild.owner_id:
                pass
            if not role.is_assignable():
                return await utils.send_error(ctx, f"I can't hoist a **managed** role.")
            else:
                if r.hoist is True:
                    await r.edit(hoist=False, reason=f'Set to unhoisted by {ctx.author}')
                    return await utils.send_blurple(ctx, f"Unhoisted the role: **{role}**")
                else:
                    await r.edit(hoist=True, reason=f'Set to hoisted by {ctx.author}')
                    return await utils.send_blurple(ctx, f"Hoisted the role: **{role}**") 
        if isinstance(role, str):
            r=role.lower()
            roles=[role.name.lower() for role in ctx.guild.roles if role.is_assignable() and r in role.name.lower()]
            closest=difflib.get_close_matches(role.lower(), roles,n=1, cutoff=0)
            if closest:
                for role in ctx.guild.roles:
                    if role.name.lower() == closest[0].lower():
                        rr=role
                if rr.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                    return await utils.send_issue(ctx, f"You cannot edit a role that is higher than your top role!")
                if rr.position >= ctx.guild.me.top_role.position:
                    return await utils.send_issue(ctx, f"I don't have access to that role since it is higher than me!")
                if ctx.author.id == ctx.guild.owner_id:
                    pass
                if not role.is_assignable():
                    return await utils.send_error(ctx, f"I can't hoist a **managed** role.")
                else:
                    if rr.hoist is True:
                        await rr.edit(hoist=False, reason=f'Set to unhoisted by {ctx.author}')
                        return await utils.send_blurple(ctx, f"Unhoisted the role: **{role}**")
                    else:
                        await rr.edit(hoist=True, reason=f'Set to hoisted by {ctx.author}')
                        return await utils.send_blurple(ctx, f"Hoisted the role: **{role}**")         
        else:
            return await utils.send_issue(ctx, f"I could not find the role: **{role}**")

    @commands.command(
        name='roleplay',
        aliases=['rp', 'rply'],
        description='Perform a roleplay action',
        usage='none',
        help='```Syntax: roleplay (action) (user)\nExample: roleplay hug @kapo```'
    )
    @commands.cooldown(1, 3, commands.BucketType.guild)
    async def roleplay(self, ctx, action: typing.Literal['hug', 'cuddle', 'tickle', 'kiss', 'feed', 'pat', 'slap', 'punch'], user: typing.Optional[discord.Member] = None):
        
        try: 
            verb = {
                'hug': 'hugs',
                'cuddle': 'cuddles',
                'tickle': 'tickles',
                'kiss': 'kisses',
                'feed': 'feeds',
                'pat': 'pats',
                'slap': 'slaps',
                'punch': 'punches'
            }.get(action, 'interacts with')
            
            target = user.mention if user else 'someone'
        
            async with aiohttp.ClientSession() as session:
                async with session.get(f'https://nekos.best/api/v2/{action}',  proxy=PROXY) as resp:
                    data = await resp.json()
                    img_url = data['results'][0]['url']

            embed = discord.Embed(color=discord.Color.yellow())
            embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.display_avatar.url)
            embed.set_image(url=img_url)
            embed.description = f'{ctx.author.mention} {verb} {target}'
            
            return await ctx.reply(embed=embed)
        except commands.BadLiteralArgument:
            return utils.send_error(ctx, "Invalid action. Please use one of the following actions: `hug,` cuddle,` `tickle,` `kiss,` `feed,` `pat,` `slap,` or `punch`.")
    
    @commands.hybrid_command(aliases=['lyr'], description='Retreive the lyrics for the given song.', help='```Syntax: lyrics (song name)\nExample: lyrics apocalypse```', usage='none', brief='song name')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def lyrics(self, ctx, *, song: str):
        if len(song) > 50:
            return await utils.send_error(ctx, f"**Song length** too big! (`{len(song)}/50`)")
        msg = await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: **Searching** for `{song}...`"))

        urll = f"https://lrclib.net/api/search?q={song.replace(" ", "+")}"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(urll, proxy=PROXY) as resp:
                    data = await resp.json()
        except Exception:
            await msg.delete()
            return await snd_error(ctx, "**API** connection error - most likely down or your query wasn't matched.")
                
        embed = discord.Embed(color=discord.Color.darker_gray(), title='Lyrics', url=f"https://last.fm/music/{data[0]["artistName"].replace(" ", "+")}")
        embed.set_author(name=data[0]["name"], icon_url=self.bot.user.avatar)
        embed.description = data[0]["plainLyrics"]
        embed.set_footer(text=f"Album: {data[0]["albumName"] if data[0]["albumName"] else 'N/A'}")
        await msg.delete()
        view = discord.ui.View()
        item2 = discord.ui.Button(style=discord.ButtonStyle.url, label="Artist", url=f"https://last.fm/music/{data[0]["artistName"].replace(" ", "+")}")
        view.add_item(item2)
        await ctx.reply(embed=embed, view=view)
    
    @commands.command(name='urbandictionary', aliases=['ud', 'urban', 'lookupword'], description='Search urban dictionary for a word', usage='none', brief='word', help='```Syntax: urban (word)\nExample: urban tool```')
    @max_concurrency(1, commands.BucketType.guild, wait=False)
    async def urbandic(self, ctx: Context, *, word: str) -> discord.Message:
        if len(word) > 50:
            return await utils.send_issue(ctx, f"**Word content** too long (`{len(word)}/50`)")
        urll = f"https://api.urbandictionary.com/v0/define?term={word.replace(' ', '+')}"
        msg = await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: **Searching** for term `{word}...`"))
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(urll, proxy=None) as resp:
                    data = await resp.json()
        except Exception:
            await msg.delete()
            return await snd_error(ctx, "**API** connection error - most likely down or your query wasn't matched.")
        
        if not data.get('list'):
            await msg.delete()
            return await snd_error(ctx, "**No results found** for your query.")

        await msg.delete()
        return await ctx.paginate(
            [
                discord.Embed(
                    url=item['permalink'],
                    title=item['word'],
                    description=item['definition'],
                )
                .add_field(
                    name="Example",
                    value=item['example'],
                    inline=False,
                )
                .add_field(
                    name="Votes",
                    value=f"👍 `{item['thumbs_up']:,} / {item['thumbs_down']:,}` 👎",
                    inline=False,
                )
                .set_footer(
                    icon_url=self.bot.user.avatar,
                )
                for item in data.get("list")
            ],
            of_text="Urban Dictionary Results",
        )
    
    @role.command(
        aliases = ['colour'],
        usage = 'manage_roles',
        description = 'Change the color of a role',
        brief = 'role, color',
        help = '```Syntax: role color (role) <color>\nExample: role color Member #ff0000```'
    )
    @utils.guild_perms(manage_roles=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def color(self, ctx, role: typing.Union[ discord.Role, str], color: typing.Union[int, str]):
        if isinstance(role, discord.Role):
            r=role
            if r.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                return await utils.send_issue(ctx, f"You cannot edit a role that is **higher** than your top role.")
            if r.position >= ctx.guild.me.top_role.position:
                return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
            if ctx.author.id == ctx.guild.owner_id:
                pass
            if not role.is_assignable():
                return await utils.send_error(ctx, f"I can't hoist a **managed** role.")
            else:
                color = color.strip('#') 
                if not '#' in color:
                    color = color.replace(color, f'#{color}')
                    match = re.search(r'^#(?:[0-9a-fA-F]{1,2}){3}$', color)
                    if match:
                        color = color.strip('#')
                        await r.edit(color=int(color, 16))
                        return await utils.send_blurple(ctx, f"Changed the role: **{role}'s** color to: **{color}**")
                    else:
                        return await utils.send_error(ctx, f"The color: ``{color}`` is not supported.")

        if isinstance(role, str):
            r=role.lower()
            roles=[role.name.lower() for role in ctx.guild.roles if role.is_assignable() and r in role.name.lower()]
            closest=difflib.get_close_matches(role.lower(), roles,n=1, cutoff=0)
            if closest:
                for role in ctx.guild.roles:
                    if role.name.lower() == closest[0].lower():
                        rr=role
                if rr.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                    return await utils.send_issue(ctx, f"You cannot edit a role that is **higher** than your top role.")
                if rr.position >= ctx.guild.me.top_role.position:
                    return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
                if ctx.author.id == ctx.guild.owner_id:
                    pass
                if not role.is_assignable():
                    return await utils.send_error(ctx, f"I can't hoist a **managed** role.")
                else:
                    if '#' in color:
                        match = re.search(r'^#(?:[0-9a-fA-F]{1,2}){3}$', color)
                        if match:
                            color = color.strip('#')
                            await rr.edit(color=int(color))
                            return await utils.send_blurple(ctx, f"Changed the role: **{role}'s** color to: **{color}**")
                        else:
                            return await utils.send_error(ctx, f"The color: **{color}** is unsupported.")
                    if not '#' in color:
                        color = color.replace(color, f'#{color}')
                        match = re.search(r'^#(?:[0-9a-fA-F]{1,2}){3}$', color)
                        if match:
                            color = color.strip('#')
                            await rr.edit(color=int(color, 16))
                            return await utils.send_blurple(ctx, f"Changed the role: **{role}'s** color to: **{color}**")
                        else:
                            return await utils.send_error(ctx, f"The color: **{color}** is unsupported.")       
        else:
            return await utils.send_issue(ctx, f"I could not find the role: **{role}**")




    @commands.command(
        name="gifmake",
        aliases=['makegif', 'mgf'],
        description="Convert an image to GIF",
        usage='premium',
        brief='image'
    )
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def gifImage(self, ctx: Context):
        if len(ctx.message.attachments) == 0:
            return await utils.send_issue(ctx, "Please attach an **image file** to convert.")

        file = ctx.message.attachments[0]

        if not file.content_type or not file.content_type.startswith("image/"):
            return await utils.send_issue(ctx, "That is **not an image file.**")

        ext = file.content_type.split("/")[1]

        if ext in ("gif", "apng"):
            return await utils.send_issue(ctx, "This image is **already a GIF/APNG**, nothing to convert.")


        if file.size >= 20_000_000:  # 20MB
            return await utils.send_issue(ctx, "Filesize **too large**. Must be under **20MB**.")

        os.makedirs("tmp", exist_ok=True)

        letters = string.ascii_lowercase
        filename = ''.join(random.choice(letters) for _ in range(8))

        original_path = f"tmp/{filename}.{ext}"
        gif_path = f"tmp/{filename}_processed.gif"


        await file.save(original_path)


        try:
            with Image.open(original_path) as im:
                im.save(gif_path)
        except Exception:
            return await utils.send_issue(ctx, "Failed to **process the image**. Try a different file.")


        try:
            await ctx.send(file=discord.File(gif_path, filename=f"kyos-{filename}.gif"))
        except Exception:
            pass  # silently ignore if Discord rejects upload


        with contextlib.suppress(Exception):
            os.remove(original_path)
        with contextlib.suppress(Exception):
            os.remove(gif_path)

        
    @role.group(
        invoke_without_command=True, 
        aliases = ['everyone', 'every1', 'alll'],
        usage = 'manage_roles',
        description = 'Add a role to everyone.',
        brief = 'role',
        help = '```Syntax: role all (role)\nExample: role all Members```'
    )
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def all(self, ctx: Context, *, role: discord.Role):
        if role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_issue(ctx, f"You cannot grant a role that is **higher** than your top role.")
        if role.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
            
        if await utils.an_dangerous_role(role):
            return await utils.send_error(ctx, f"**Dangerous roles** may not be removed within **mass role** tasks ({role.mention})")
        time = datetime.timedelta(seconds=len([i for i in ctx.guild.members if not i.get_role(role.id)]))
        totalTime = humanize.naturaldelta(time * 2)
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Adding {role.mention} to `{len([i for i in ctx.guild.members if not i.get_role(role.id)])}` **members** - this could take up to **{totalTime}**...", color=discord.Color.dark_gray()))
        members_to_add = [member for member in ctx.guild.members if role not in member.roles]
        await gather(*(
            member.add_roles(role, reason=f'mass role by: {ctx.author.display_name}')
            for member in ctx.guild.members
            if role not in member.roles
        ))
        try:
            await msg.delete()
        except (Exception):
            pass
        await ctx.send(embed=discord.Embed(description=f"<:plus_kyos:1220200599669313537> {ctx.author.mention}: Added {role.mention} to `{len(members_to_add)}` **members**", color=discord.Color.blue()))
    
    @all.command(name='remove', description='Remove a role from everyone.', brief='role', help='```Syntax: role all remove (role)\nExample: role all remove Members```', usage='manage_roles', aliases=['rem', 'remv', 'rmv'])
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def remall(self, ctx: Context, *, role: discord.Role):
        if role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_issue(ctx, f"You cannot remove a role that is **higher** than your top role.")
        if role.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
            
        if await utils.an_dangerous_role(role):
            return await utils.send_error(ctx, f"**Dangerous roles** may not be removed within **mass role** tasks ({role.mention})")
        time = datetime.timedelta(seconds=len([i for i in ctx.guild.members if i.get_role(role.id)]))
        totalTime = humanize.naturaldelta(time * 2)
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Removing {role.mention} from `{len([i for i in ctx.guild.members if i.get_role(role.id)])}` **members** - this could take up to **{totalTime}**...", color=discord.Color.dark_gray()))
        members_to_add = [member for member in ctx.guild.members if role in member.roles]
        await gather(*(
            member.remove_roles(role, reason=f'mass role remove by: {ctx.author.display_name}')
            for member in ctx.guild.members
            if role in member.roles
        ))
        try:
            await msg.delete()
        except (Exception):
            pass
        await ctx.send(embed=discord.Embed(description=f"<:minus_kyos:1220200598310223943> {ctx.author.mention}: Removed {role.mention} from `{len(members_to_add)}` **members**", color=discord.Color.blue()))

    
    @role.command(
        aliases = ['pfp', 'image'],
        usage = 'manage_roles',
        description = 'Change the icon of a specified role',
        brief = 'role, url',
        help = '```Syntax: role icon (role) (url)\nExample: role icon https://kyosbot.xyz/icon.png```'
    )
    @utils.guild_perms(manage_roles=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def icon(self, ctx, role: discord.Role, url: str=None):
        try:
            if role.position >= ctx.author.top_role.position:
                return await utils.send_error(ctx, mesage=f"**{role.name}** is higher or equal to your top role, you can't edit it.")
            if not ctx.guild.premium_tier >= 2:
                return await utils.send_issue(ctx, 'Your server has to be boost level `2` to use this command.')
            if ctx.message.attachments:
                url = ctx.message.attachments[0].url
            if url is discord.Emoji:
                url = url.url
            if url.startswith('<:'):
                emoji = re.findall('<(?P<animated>a?):(?P<name>[a-zA-Z0-9_]{2,32}):(?P<id>[0-9]{18,22})>', url)
                a = [x[2] for x in emoji]
                await ctx.send(a)
                get = self.bot.get_emoji(int(a[0]))
                url = get.url
            if role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
                return await utils.send_issue(ctx, f"You cannot edit a role that is higher than your top role.")
            if role.position >= ctx.guild.me.top_role.position:
                return await utils.send_issue(ctx, f"I can't edit a role that is higher than me.")
            if ctx.author == ctx.guild.owner:
                pass
            if isinstance(url, discord.PartialEmoji):
                by = await url.read()
                await role.edit(display_icon=by, reason=f"Changed by: {ctx.author}")
                return await utils.send_blurple(ctx, f"Successfully changed role icon for **{role.name}** to {url}")
            else:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url) as response:
                        await role.edit(display_icon= await response.read(), reason=f"Changed by: {ctx.author}")
                        await utils.send_blurple(ctx, f"Successfully changed role icon for **{role.name}** to {url}")
        except Exception as e:
            pass ; return await utils.send_issue(ctx, f"Invalid icon. ``Please try {ctx.prefix}help ricon``")

    @role.group(
        invoke_without_command=True,
        usage = 'manage_roles',
        description = 'Give a role to all humans in your server',
        brief = 'role',
        help = '```Syntax: role humans (role)\nExample: role humans Members```'
    )
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def humans(self, ctx, *, role: discord.Role):
        if role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_issue(ctx, f"You cannot grant a role that is **higher** than your top role.")
        if role.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
            
        if await utils.an_dangerous_role(role):
            return await utils.send_error(ctx, f"**Dangerous roles** may not be granted within **mass role** tasks ({role.mention})")
        time = datetime.timedelta(seconds=len([i for i in ctx.guild.members if not i.get_role(role.id) and not i.bot]))
        totalTime = humanize.naturaldelta(time * 2)
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Adding {role.mention} to `{len([i for i in ctx.guild.members if not i.get_role(role.id) and not i.bot])}` **humans** - this could take up to **{totalTime}**...", color=discord.Color.dark_gray()))
        members_to_add = [member for member in ctx.guild.members if role not in member.roles and not member.bot]
        await gather(*(
            member.add_roles(role, reason=f'mass role by: {ctx.author.display_name}')
            for member in ctx.guild.members
            if role not in member.roles and not member.bot
        ))
        try:
            await msg.delete()
        except (Exception):
            pass
        await ctx.send(embed=discord.Embed(description=f"<:plus_kyos:1220200599669313537> {ctx.author.mention}: Added {role.mention} to `{len(members_to_add)}` **humans**", color=discord.Color.blue()))

    @role.group(
        usage = 'manage_roles',
        description = 'Give a role to all bots in your server',
        brief = 'role',
        help = '```Syntax: role bots (role)\nExample: role bots Bots```'
    )
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def bots(self, ctx, *, role: discord.Role):
        if role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_issue(ctx, f"You cannot grant a role that is **higher** than your top role.")
        if role.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
            
        if await utils.an_dangerous_role(role):
            return await utils.send_error(ctx, f"**Dangerous roles** may not be granted within **mass role** tasks ({role.mention})")
        time = datetime.timedelta(seconds=len([i for i in ctx.guild.members if not i.get_role(role.id) and i.bot]))
        totalTime = humanize.naturaldelta(time * 2)
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Adding {role.mention} to `{len([i for i in ctx.guild.members if not i.get_role(role.id) and i.bot])}` **bots** - this could take up to **{totalTime}**...", color=discord.Color.dark_gray()))
        members_to_add = [member for member in ctx.guild.members if role not in member.roles and member.bot]
        await gather(*(
            member.add_roles(role, reason=f'mass role by: {ctx.author.display_name}')
            for member in ctx.guild.members
            if role not in member.roles and member.bot
        ))
        try:
            await msg.delete()
        except (Exception):
            pass
        await ctx.send(embed=discord.Embed(description=f"<:plus_kyos:1220200599669313537> {ctx.author.mention}: Added {role.mention} to `{len(members_to_add)}` **bots**", color=discord.Color.blue()))

    @bots.command(
        usage = 'manage_roles',
        description = 'Remove a role from all bots in your server',
        brief = 'role',
        help = '```Syntax: role bots remove (role)\nExample: role bots remove Bots```'
    )
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def remove(self, ctx, *, role: discord.Role):
        if role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_issue(ctx, f"You cannot remove a role that is **higher** than your top role.")
        if role.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
            
        if await utils.an_dangerous_role(role):
            return await utils.send_error(ctx, f"**Dangerous roles** may not be removed within **mass role** tasks ({role.mention})")
        time = datetime.timedelta(seconds=len([i for i in ctx.guild.members if i.get_role(role.id) and i.bot]))
        totalTime = humanize.naturaldelta(time * 2)
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Removing {role.mention} from `{len([i for i in ctx.guild.members if i.get_role(role.id) and i.bot])}` **bots** - this could take up to **{totalTime}**...", color=discord.Color.dark_gray()))
        members_to_add = [member for member in ctx.guild.members if role in member.roles and member.bot]
        await gather(*(
            member.remove_roles(role, reason=f'mass role removal by: {ctx.author.display_name}')
            for member in ctx.guild.members
            if role in member.roles and member.bot
        ))
        try:
            await msg.delete()
        except (Exception):
            pass
        await ctx.send(embed=discord.Embed(description=f"<:plus_kyos:1220200599669313537> {ctx.author.mention}: Removed {role.mention} from `{len(members_to_add)}` **bots**", color=discord.Color.blue()))



    @humans.command(
        usage = 'manage_roles',
        description = 'Remove a role from all humans in your server',
        brief = 'role',
        help = '```Syntax: role humans remove (role)\nExample: role humans remove Members```'
    )
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def remove(self, ctx, *, role: discord.Role):
        if role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_issue(ctx, f"You cannot remove a role that is **higher** than your top role.")
        if role.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, f"I don't have access to that role since it is **higher** than me.")
            
        if await utils.an_dangerous_role(role):
            return await utils.send_error(ctx, f"**Dangerous roles** may not be removed within **mass role** tasks ({role.mention})")
        time = datetime.timedelta(seconds=len([i for i in ctx.guild.members if i.get_role(role.id) and not i.bot]))
        totalTime = humanize.naturaldelta(time * 2)
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Removing {role.mention} from `{len([i for i in ctx.guild.members if i.get_role(role.id) and not i.bot])}` **humans** - this could take up to **{totalTime}**...", color=discord.Color.dark_gray()))
        members_to_add = [member for member in ctx.guild.members if role in member.roles and not member.bot]
        await gather(*(
            member.remove_roles(role, reason=f'mass role removal by: {ctx.author.display_name}')
            for member in ctx.guild.members
            if role in member.roles and not member.bot
        ))
        try:
            await msg.delete()
        except (Exception):
            pass
        await ctx.send(embed=discord.Embed(description=f"<:plus_kyos:1220200599669313537> {ctx.author.mention}: Removed {role.mention} from `{len(members_to_add)}` **humans**", color=discord.Color.blue()))
    
    
    
    @commands.command(
        aliases = ['inr', 'ir', 'inrol'],
        description = 'View the members and amount within the given role.',
        brief = 'role',
        help = "```Syntax: inrole (role)\nExample: inrole @Users```"
    )
    @commands.cooldown(2, 11, commands.BucketType.member)
    async def inrole(self, ctx: Context, *, r: typing.Union[ discord.Role, str ]=None):
        role = None
        if r == None:
            await utils.send_issue(ctx, message='Invalid role.')
        if isinstance(r, discord.Role):
            role=r
            content = discord.Embed(title=f"Members in role: {role.name}")
            content.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
            rows = []
            for member in role.members:
                rows.append(f"**{member.name}** (**you**)" if member.id == ctx.author.id else f"**{member.name}**")
            content.description= "\n".join(rows)
            content.color = discord.Color.dark_gray()
            await ctx.paginate(content)
        if isinstance(r, str):
            lis=[]
            for rr in ctx.guild.roles:
                if r in str(rr.name) or r.lower() in str(rr.name).lower():
                    role=rr
                    content = discord.Embed(title=f"Members in role: {role.name}")
                    content.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
                    rows = []
                    for member in role.members:
                        rows.append(f"**{member.name}** (**you**)" if member.id == ctx.author.id else f"**{member.name}**")
                    content.color = discord.Color.dark_gray()
                    content.description = "\n".join(rows)
                    await ctx.paginate(content)
        if role is None or not role:
            return await utils.send_error(ctx, f"I was **unable** to find a role with the name: **{r}**")
    

    @commands.command(name='unlockdownchannel', aliases=['unlock', 'unlockdown'], usage='manage_channels', help='```Syntax: unlock <channel>\nExample: unlock #general```', brief='channel')
    @commands.guild_only()
    @utils.guild_perms(manage_channels = True)
    async def unlockdownchannel(self, ctx):
        return await ctx.invoke(self.bot.get_command('lockdown unlock'))
            
    @commands.group(invoke_without_subcommand=True, name='lockdown', aliases=['lock', 'ld', 'lockd'], description='Lockdown setup commands', usage = 'manage channels, manage roles', brief='subcommand' )
    @commands.cooldown(1, 5,commands.BucketType.member)
    @utils.guild_perms(manage_channels=True)
    async def lockdown(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await ctx.invoke(self.bot.get_command('lockdown lock'))
    
    @lockdown.command(name='role', description='Set the lockdown role', usage = 'manage channels, manage roles', brief='role')
    @utils.guild_perms(manage_roles=True, manage_channels=True)
    @commands.cooldown(1, 6, commands.BucketType.member)
    async def lockdownrole(self, ctx: commands.Context, role: discord.Role, flags: LockdownFlags):
        await self.lockdown_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"role": role.id, "hide": False if not flags.hidden else True}}, upsert=True)
        return await utils.send_blurple(
            ctx,
            f"**Lockdown role** is now **{role.name}.** Channel {'**will not**' if not flags.hidden else '**will**'} be hidden."
        )
        
    @lockdown.command(name='ignore', aliases=['bypass', 'ign'], description='Exempt a channel from **lockdown all**', usage = 'manage channels, manage server', brief='channel')
    @utils.guild_perms(manage_channels=True, manage_guild=True)
    @commands.cooldown(2, 6, commands.BucketType.member)
    async def lockdownignore(self, ctx: commands.Context, channel: discord.TextChannel):
        checker = await self.lockdown_db.find_one({"guild_id": ctx.guild.id})
        if checker is None:
            return await utils.send_error(ctx, f"**Lockdown** has not been configured. Visit our **[documentation](https://docs.kyosbot.xyz)** to setup.")
        
        if len(checker.get("ignore", [])) >= 10:
            return await utils.send_error(ctx, f"A **maximum** of **10** ignored channels can be made.")
        if channel.id not in checker.get("ignore", []):
            await self.lockdown_db.update_one({"guild_id": ctx.guild.id}, {"$push": {"ignore": channel.id}}, upsert=True)
            return await utils.send_blurple(ctx, f"Now **exempting** {channel.mention} from **lockdown all**")
        await self.lockdown_db.update_one({"guild_id": ctx.guild.id}, {"$pull": {"ignore": channel.id}}, upsert=True)
        return await utils.send_blurple(ctx, f"**No longer** exempting {channel.mention} from **lockdown all**")
        
    @lockdown.command(name='ignored', description='View the current lock ignored channels', usage = 'manage channels, manage server', brief='channel')
    @utils.guild_perms(manage_channels=True, manage_guild=True)
    @commands.cooldown(2, 6, commands.BucketType.member)
    async def lockdownignored(self, ctx: commands.Context):
        checker = await self.lockdown_db.find_one({"guild_id": ctx.guild.id})
        if checker is None or len(checker.get("ignore", [])) == 0:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **lockdown ignored** channels have been setup", color=discord.Color.dark_gray()))
        
        rows = []
        for index, i in enumerate(checker.get("ignore", []), start=1):
            rows.append(f"`{index}.` <#{i}>")
        
        embed = discord.Embed(title='Lockdown Ignored', description=f'\n'.join(rows), color=discord.Color.dark_gray())
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        return await ctx.send(embed=embed)
    
    @lockdown.command(name='all', aliases=['every', 'lockall'], description='Lock all channels in the server', usage = 'manage channels, manage server', brief='none')
    @utils.guild_perms(manage_channels=True, manage_guild=True)
    @commands.cooldown(1, 40,  commands.BucketType.user)
    @utils.guild_perms(manage_channels=True)
    async def lockdownall(self, ctx: commands.Context):
        checker = await self.lockdown_db.find_one({"guild_id": ctx.guild.id})
        if checker is None:
            lk_role = ctx.guild.default_role
        else:
            try:
                lk_role = ctx.guild.get_role(checker.get("role"))
            except:
                return await utils.send_error(ctx, f"**Lockdown role** is invalid, run **{ctx.prefix}lockdown reset**")
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Locking **all channels...**", color=discord.Color.dark_gray()))
        await ctx.typing()
        for channel in ctx.guild.text_channels:
            if channel.id not in checker.get("ignore", []):
                overwrite = discord.PermissionOverwrite()
                overwrite.send_messages = False
                overwrite.view_channel = True if checker.get("hide") == False else False
                await channel.set_permissions(lk_role, overwrite=overwrite)
                await asyncio.sleep(2)
        
        await msg.delete()
        await utils.send_blurple(ctx, f"Successfully locked **all channels**")
        
    @lockdown.command(name='uall', aliases=['unlockall'], description='Unlock all channels in the server', usage = 'manage channels, manage server', brief='none')
    @utils.guild_perms(manage_channels=True, manage_guild=True)
    @commands.cooldown(1, 40,  commands.BucketType.user)
    @utils.guild_perms(manage_channels=True)
    async def lockdownuall(self, ctx: commands.Context):
        checker = await self.lockdown_db.find_one({"guild_id": ctx.guild.id})
        if checker is None:
            lk_role = ctx.guild.default_role
        else:
            try:
                lk_role = ctx.guild.get_role(checker.get("role"))
            except:
                return await utils.send_error(ctx, f"**Lockdown role** is invalid, run **{ctx.prefix}lockdown reset**")
        msg = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Unlocking **all channels...**", color=discord.Color.dark_gray()))
        await ctx.typing()
        for channel in ctx.guild.text_channels:
            if channel.id not in checker.get("ignore", []):
                overwrite = discord.PermissionOverwrite()
                overwrite.send_messages = True
                overwrite.view_channel = True
                await channel.set_permissions(lk_role, overwrite=overwrite)
                await asyncio.sleep(2)
        
        await msg.delete()
        await utils.send_blurple(ctx, f"Successfully unlocked **all channels**")
        
    
        
    @lockdown.command(name='lock', aliases=['lck', 'lc', 'lk', 'close'], description='Lockdown the current channel', usage = 'manage channels', brief='none')
    @utils.guild_perms(manage_channels=True)
    @commands.cooldown(2, 7, commands.BucketType.user)
    @utils.guild_perms(manage_channels=True)
    async def lockdownlock(self, ctx: commands.Context):
        channel = ctx.channel
        checker = await self.lockdown_db.find_one({"guild_id": ctx.guild.id})
        
        if checker is None:
            overwrite = discord.PermissionOverwrite()
            overwrite.send_messages = False
            await channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
            return await ctx.message.add_reaction("🔒")
        else:
            try:
                lk_role = ctx.guild.get_role(checker['role'])
            except:
                return await utils.send_error(ctx, f"**Lockdown role** is invalid, run **{ctx.prefix}lockdown reset**")
            overwrite = discord.PermissionOverwrite()
            overwrite.send_messages = False
            overwrite.view_channel = True if checker.get("hide") == False else False
            await channel.set_permissions(lk_role, overwrite=overwrite)
            return await ctx.message.add_reaction("🔒")
        
    @lockdown.command(name='unlock', aliases=['ulck', 'ulc', 'ulk', 'open'], description='Unlockdown the current channel', usage = 'manage channels', brief='none')
    @utils.guild_perms(manage_channels=True)
    @commands.cooldown(2, 7, commands.BucketType.user)
    @utils.guild_perms(manage_channels=True)
    async def lockdownunlock(self, ctx: commands.Context):
        channel = ctx.channel
        checker = await self.lockdown_db.find_one({"guild_id": ctx.guild.id})
        
        if checker is None:
            overwrite = discord.PermissionOverwrite()
            overwrite.send_messages = True
            await channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
            return await ctx.message.add_reaction("🔓")
        else:
            try:
                lk_role = ctx.guild.get_role(checker['role'])
            except:
                return await utils.send_error(ctx, f"**Lockdown role** is invalid, run **{ctx.prefix}lockdown reset**")
            overwrite = discord.PermissionOverwrite()
            overwrite.send_messages = True
            overwrite.view_channel = True
            await channel.set_permissions(lk_role, overwrite=overwrite)
            return await ctx.message.add_reaction("🔓")

    @lockdown.command(name='configuration', aliases=['cfg', 'config', 'settings'], description='View the current lockdown configuration', usage = 'manage channels, manage roles', brief='none' )
    @commands.cooldown(1, 5,commands.BucketType.member)
    @utils.guild_perms(manage_roles=True, manage_channels=True)
    async def lockdowncfg(self, ctx: commands.Context):
        checker = await self.lockdown_db.find_one({"guild_id": ctx.guild.id})
        if checker is None:
            return await utils.send_error(ctx, f"**Lockdown** has not been configured. Visit our **[documentation](https://docs.kyosbot.xyz)** to setup.")
        
        cfg_embed = discord.Embed(title='Lockdown Configuration', description=f">>> **Enabled:** <:check:1340315223055269909> \n**Hidden:** {'Yes' if checker.get("hide") == True else 'No'}\n**Role:** {f'<@&{checker.get("role")}>'}", color=discord.Color.dark_gray())
        cfg_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        cfg_embed.timestamp = ctx.message.created_at
        await ctx.send(embed=cfg_embed)
        
    @lockdown.command(name='reset', aliases=['off', 'disable', 'of'], description='Reset the logging configuration', usage = 'manage channels, manage roles', brief='none')
    @commands.cooldown(1, 15,commands.BucketType.member)
    @utils.guild_perms(manage_roles=True, manage_channels=True)
    async def lockdownoff(self, ctx: commands.Context):
        await self.lockdown_db.delete_many({"guild_id": ctx.guild.id})
        return await utils.send_blurple(ctx, f"**Lockdown** has been **reset.**")
    
    @commands.hybrid_command(
        name='membercount',
        aliases=['mc'],
        usage='none',
        brief='none',
        help='```Syntax: membercount```',
        description="View the server's member count statistics."
    )
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def membercount(self, ctx: commands.Context):

        total = len(ctx.guild.members)
        humans = len([m for m in ctx.guild.members if not m.bot])
        bots = len([m for m in ctx.guild.members if m.bot])
        members = sorted(
            [
                m
                for m in ctx.guild.members
                if (
                    datetime.datetime.now() - m.joined_at.replace(tzinfo=None)
                ).total_seconds()
                < 3600 * 24
            ],
            key=lambda m: m.joined_at,
            reverse=True,
        )
        list = [
            f"**{m}** ({discord.utils.format_dt(m.joined_at, style='R')})"
            for m in members
        ]

        embed = discord.Embed(color=discord.Color.dark_gray(), timestamp=datetime.datetime.now())
        embed.set_author(name=f"{ctx.guild.name}'s member count", icon_url=ctx.guild.icon)

        embed.add_field(name=f'Members', value=f'>>> **Total:** {total:,}', inline=True)
        embed.add_field(name=f'Users', value=f'>>> **Total:** {humans:,}\n **{humans/total*100:.2f}%** of total', inline=True)
        embed.add_field(name=f'Bots', value=f'>>> **Total:** {bots:,}\n **{bots/total*100:.2f}%** of total', inline=True)
        embed.set_footer(text=f"{len(list)} new members in the past 24h")
        embed.timestamp = ctx.message.created_at

        return await ctx.reply(embed=embed)
    
    @commands.command(
        name='vanity',
        description='Check if a vanity invite is available.',
        help="```Example: vanity kyos```",
        brief='vanity code'
    )
    @commands.cooldown(1, 15, commands.BucketType.user)
    async def vanity(self, ctx: commands.Context, vanityy: str):

        await ctx.typing()
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f'https://discord.com/api/v10/invites/{vanityy}',
                proxy=None
            ) as x:
                if x.status == 200:
                    return await ctx.send(embed=discord.Embed(description=f'<:kyos_warning:1242604690852679741> {ctx.author.mention}: **[.gg/{vanityy}](https://discord.gg/{vanityy})** is taken!', color=discord.Color.yellow()), view=discord.ui.View().add_item(
                    discord.ui.Button(style=discord.ButtonStyle.link, label='click to join', url=f"https://discord.gg/{vanityy}")
                ))
                elif x.status == 404:
                    return await utils.send_blurple(ctx, f' **[.gg/{vanityy}](https://discord.gg/{vanityy})** is available')
                
    @commands.command(
        name='roles',
        description="Show all the roles in the server",
        aliases=['rols', 'rls'],
        help='```Syntax: roles```',
        usage='none'
    )
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def roles(self, ctx: Context):

        if not ctx.guild.roles:
            return await utils.send_error(f"There aren't any **roles** in this server")
        
        rows = []
        embed = discord.Embed(color=discord.Color.dark_gray(), title=f'Role List')
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        for role in reversed(ctx.guild.roles[1:]):
            rows.append(f'{role.mention} `{len(role.members):,}` members\n')


        embed.description = ''.join(rows)
        await ctx.paginate(embed)
            
    @commands.command(
        name='invites',
        aliases=['invs'],
        description="Show a list of the server's invites",
        usage='manage_messages'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    async def invites(self, ctx: Context):

        if not await ctx.guild.invites():
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **invites** have been created", color=discord.Color.dark_gray()))
        
        rows = []
        embed = discord.Embed(color=discord.Color.dark_gray(), title=f'Invites')
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        for invite in await ctx.guild.invites():
            rows.append(f'[{invite.code}]({invite.url}) (creator **{invite.inviter}**, {invite.uses} uses, expires {discord.utils.format_dt(invite.expires_at, style='R') if invite.expires_at else 'Never'})')


        embed.description = '\n '.join(rows)
        await ctx.paginate(embed)
    
    @commands.command(
        name="drag",
        description='Drag members to another voice channel',
        usage="administrator",
        brief='members, voice channel',
        help='```Syntax: drag (members) (channel)\nExample: drag @kapo #private```',
    )
    @commands.cooldown(1, 8, commands.BucketType.guild)
    @commands.bot_has_permissions(manage_channels=True)
    @utils.guild_perms(administrator=True)

    async def drag(
        self,
        ctx: Context,
        members: Greedy[discord.Member],
        *,
        channel: discord.VoiceChannel = None
    ):

        
        if not members:
            return await utils.send_command_help2(ctx=ctx, command=ctx.command.qualified_name)
            
        if ctx.author.voice is None:
            return await utils.send_error(ctx, "You must be connected to a voice channel.")
            
        if channel is None and ctx.author.voice:
            channel = ctx.author.voice.channel
        await gather(*(
            member.move_to(channel)
            for member in members
            if member.voice
        ))

        try:
            await ctx.message.add_reaction("✅")
        except:
            return

    @commands.command(
        name="moveall",
        aliases=['ma'],
        brief='voice channel',
        description='Move all the members in your voice channel to a new one',
        usage="administrator",
        help="```Syntax: moveall (channel)\nExample: moveall #private```"
    )
    @max_concurrency(1, commands.BucketType.guild, wait=False)
    @commands.bot_has_permissions(manage_channels=True)
    @utils.guild_perms(administrator=True)
    async def moveall(self, ctx: Context, channel: discord.VoiceChannel):
        
        if ctx.author.voice is None:
            return await utils.send_error(ctx, "You must be connected to a voice channel.")
            
        current_channel = ctx.author.voice.channel
        if len(current_channel.members) < 2:
            return await utils.send_error(ctx, "There aren't any other members in this voice channel.")
       
            
        await gather(*(
            member.move_to(
                channel
            )
            for member in current_channel.members
        ))
                
        try:
            await ctx.message.add_reaction("✅")
        except:
            return
    
    @commands.command(
        name='firstmessage',
        aliases=['firstmsg'],
        description='Get a link to the first message in this channel.',
        help='```Syntax: firstmessage```', 
        usage='none'
    )
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def firstmessage(self, ctx: commands.Context):

        async for message in ctx.channel.history(limit=1, oldest_first=True):
            return await ctx.reply(embed=discord.Embed(color=discord.Color.dark_gray(), description=f"**[Click here]({message.jump_url})** to jump to the first message by **{message.author.name}**"),
                view=discord.ui.View().add_item(
                    discord.ui.Button(style=discord.ButtonStyle.link, label='Or here', url=message.jump_url)
                )
            )


    @commands.command(
        name='steal',
        aliases=['stealemoji', 'stealemote', 'emojiadd', 'add'],
        description='Steal the provided emoji',
        brief='emoji, name',
        help='```Syntax: steal (emoji) (name)```',
        usage='manage emojis'
    )
    @commands.has_permissions(manage_emojis=True)
    @commands.bot_has_permissions(manage_emojis=True)
    @commands.cooldown(2, 9, commands.BucketType.guild)
    async def steal(self, ctx: Context, emoji: typing.Union[discord.PartialEmoji, discord.Emoji], name: typing.Optional[str] = None):

        try:
            created_emoji = await ctx.guild.create_custom_emoji(
                name=name or emoji.name,
                image=await emoji.read(),
                reason=f'emoji steal used by {ctx.author}'
            )
        except:
            return await utils.send_issue(ctx, f'**Cannot** add more emojis to **{ctx.guild.name}**')

        return await utils.send_blurple(ctx, f'**Stole** {created_emoji} successfully')

    @commands.command(
        name='serverinfo',
        description='View information about a server',
        brief='guild',
        usage='none',
        help='```Syntax: serverinfo (guild)```', 
        aliases=['guildinfo', 'sinfo', 'ginfo', 'si', 'gi']
    )
    @commands.cooldown(2, 10, commands.BucketType.member)
    async def serverinfo(self, ctx, *, guild: discord.Guild = None):

        await ctx.typing()
        guild = ctx.guild if guild is None else guild
        channel_count = len(guild.text_channels) + len(guild.voice_channels)
        invite = 'N/A'
        if guild.vanity_url is not None:
            invite = f'[{guild.vanity_url_code}]({guild.vanity_url})'
        e = discord.Embed(
            color=discord.Color.dark_gray(),
            title=f'{guild.name}',
            description=f'Created {discord.utils.format_dt(guild.created_at, style="F")} ({discord.utils.format_dt(guild.created_at, style="R")})'
        )
        e.add_field(name='<:member_dark_blue:1403969626664206427> Members', value=f'**Total:** {guild.member_count}\n'
                                          f'**Humans:** {len(list(filter(lambda m: not m.bot, guild.members)))}\n'
                                          f'**Bots:** {len(list(filter(lambda m: m.bot, guild.members)))}')
        e.add_field(name='<:d_server:1343998345794027601> Channels', value=f'**Total:** {channel_count}\n'
                                            f'**Text:** {len(guild.text_channels)}\n'
                                            f'**Voice:** {len(guild.voice_channels)}')
        e.add_field(name='<:white:1404350343541821502> Other', value=f'**Categories:** {len(guild.categories)}\n'
                                        f'**Roles:** {len(guild.roles)}\n'
                                        f'**Emotes:** {len(guild.emojis)}')
        e.add_field(name='<:Booster:1403970790151426159> Boost', value=f'**Level:** {guild.premium_tier}/3\n'
                                        f'**Boosts:** {guild.premium_subscription_count}')
        e.add_field(name='<:global_:1219873633112031262> Information', value=f'**Verification:** {guild.verification_level}\n'
                                              f'**Vanity:** {invite}')
        e.set_footer(text=f'Owner: {guild.owner} | Shard {ctx.guild.shard_id}/{self.bot.shard_count}')
        e.set_thumbnail(url=guild.icon.url)
        e.set_author(name=f'{ctx.author.display_name}', icon_url=ctx.author.display_avatar)
        await ctx.reply(embed=e, mention_author=False)

    @commands.command(
        name='disablemodule', 
        aliases=['dmodule', 'dmd', 'dmdl'], 
        description='Disable all the commands inside a module', 
        usage='administrator', 
        brief='module name', 
        help='```Syntax: disablemodule (module)\nExample: disablemodule lastfm```'
    )
    @commands.guild_only()
    @commands.cooldown(1, 4, commands.BucketType.guild)
    @utils.guild_perms(administrator=True)
    async def disablemodule(self, ctx: commands.Context, module: str):
        restricted_modules = ['owner', 'antinuke', 'premium']
        
        if module.lower() in restricted_modules:
            return await utils.send_error(ctx, f"The module `{module}` cannot be **disabled**.")
        
        cog = self.bot.get_cog(module)
        if cog is None:
            return await utils.send_error(ctx, f"The module `{module}` does not exist or is not loaded.")
        
        commands_to_disable = [command.name for command in cog.get_commands()]
        
        if not commands_to_disable:
            return await utils.send_error(ctx, f"The module `{module}` does not contain any commands.")
        
        for command_name in commands_to_disable:
            await self.status.update_one(
                {"guild_id": ctx.guild.id}, 
                {"$push": {"disabled": command_name}}, 
                upsert=True
            )
        
        self.cmd_statuses.restart()
        await utils.send_blurple(ctx, f"**Disabled** the `{module}` **module** and `{len(commands_to_disable)}` commands in it")
        
    @commands.command(
        name='enablemodule', 
        aliases=['emodule', 'emd', 'emdl'], 
        description='Enable all the commands inside a module', 
        usage='administrator', 
        brief='module name', 
        help='```Syntax: enablemodule (module)\nExample: enablemodule lastfm```'
    )
    @commands.guild_only()
    @commands.cooldown(1, 4, commands.BucketType.guild)
    @utils.guild_perms(administrator=True)
    async def enablemodule(self, ctx: commands.Context, module: str):
        restricted_modules = ['owner', 'antinuke', 'premium']
        
        if module.lower() in restricted_modules:
            return await utils.send_error(ctx, f"The module `{module}` cannot be **enabled**.")
        
        cog = self.bot.get_cog(module)
        if cog is None:
            return await utils.send_error(ctx, f"The module `{module}` does not exist")
        
        commands_to_disable = [command.name for command in cog.get_commands()]
        
        if not commands_to_disable:
            return await utils.send_error(ctx, f"The module `{module}` does not contain any commands.")
        
        for command_name in commands_to_disable:
            await self.status.update_one(
                {"guild_id": ctx.guild.id}, 
                {"$pull": {"disabled": command_name}}, 
                upsert=True
            )
        
        self.cmd_statuses.restart()
        await utils.send_blurple(ctx, f"**Enabled** the `{module}` **module** and `{len(commands_to_disable)}` commands in it")

        
    



    @commands.hybrid_command(name='echo', aliases=['say'], description='Echo something for kyos to say!', usage='administrator', help='```Syntax: echo (message)\nExample: echo hello guys!```', brief='message')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 3, commands.BucketType.member)
    async def echo_msg(self, ctx: commands.Context, *, message: str = 'hello guys'):
        await ctx.send(":thumbsup:", ephemeral=True)
        await ctx.channel.send(content=message[:200]) if isinstance(ctx.channel, discord.TextChannel) else None

        
    @commands.group(
        invoke_without_subcommand=True,
        aliases=['dcmd', 'disable'],
        description="Disable a command in your server",
        usage='administrator',
        help='```Syntax: disablecommand (command) (channel)\nExample: disablecommand  avatar #general```',
        brief='command, channel'
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(3, 10, commands.BucketType.guild)
    async def disablecommand(self, ctx, command: str, channel: discord.TextChannel = None):
        if command in ['ls', 'l', 'list']:
            return await ctx.invoke(self.bot.get_command('disablecommand list'))
        restricted = ['disable', 'disablecommand', 'dcmd', 'ecmd', 'enablecommand', 'enable']
        if command in restricted:
            return await utils.send_error(ctx, f"The command `{command}` cannot be **disabled**")

        cmd = resolve_command(self.bot, command)
        if not cmd:
            return await utils.send_error(ctx, f"The command `{command}` does not exist, make sure you aren't using an alias")

        find = await self.status.find_one({'guild_id': ctx.guild.id})
        if not find:
            find = {"disabled": {}}

        disabled_cmds = find.get("disabled", {})
        current = disabled_cmds.get(cmd.qualified_name)

        if not channel:
            if current == "all":
                return await utils.send_error(ctx, f"Command `{cmd.qualified_name}` is already disabled **in all channels**")
            disabled_cmds[cmd.qualified_name] = "all"
            await self.status.update_one({"guild_id": ctx.guild.id}, {"$set": {"disabled": disabled_cmds}}, upsert=True)
            self.cmd_statuses.restart()
            return await utils.send_blurple(ctx, f"**Disabled** command `{cmd.qualified_name}` in all channels")
        
        if current == "all":
            return await utils.send_error(ctx, f"Command `{cmd.qualified_name}` is already disabled **in all channels**")

        if isinstance(current, list):
            if str(channel.id) in current:
                return await utils.send_error(ctx, f"Command `{command}` is already disabled in {channel.mention}")
            current.append(str(channel.id))
        else:
            current = [str(channel.id)]

        disabled_cmds[cmd.qualified_name] = current
        await self.status.update_one({"guild_id": ctx.guild.id}, {"$set": {"disabled": disabled_cmds}}, upsert=True)
        self.cmd_statuses.restart()
        return await utils.send_blurple(ctx, f"**Disabled** command `{command}` in channel {channel.mention}")

    @disablecommand.command(
        name='list',
        aliases=['l', 'ls'],
        description="List all the disabled commands in your server.",
        usage='administrator',
        help='```Syntax: disablecommand list```',
        brief='none'
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 5, commands.BucketType.guild)
    async def disablecommand_list(self, ctx):
        fetchdata = self.bot.command_status.get(ctx.guild.id)

        if not fetchdata or not fetchdata.get("disabled"):
            return await utils.send_error(ctx, "No **disabled** commands found")

        disabled_commands = fetchdata["disabled"]
        if not disabled_commands:
            return await utils.send_error(ctx, "No **disabled** commands found")

        lines = []
        for cmd_name, value in disabled_commands.items():
            if value == "all":
                lines.append(f"`{cmd_name}` - **All Channels**")
            elif isinstance(value, list):
                for channel_id in value:
                    channel = ctx.guild.get_channel(int(channel_id))
                    mention = channel.mention if channel else f"<#{channel_id}> *(not found)*"
                    lines.append(f"`{cmd_name}` - {mention}")

        if not lines:
            return await utils.send_error(ctx, "No **disabled** commands found")

        embed = discord.Embed(
            title="Disabled Commands",
            description="\n".join(lines),
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at

        await ctx.paginate(embed)

    @commands.command(
        aliases=['enable', 'ecmd'],
        description="Enable a disabled command in your server.",
        usage='administrator',
        help='```Syntax: enablecommand (command) (channel)\nExample: enablecommandavatar #general```',
        brief='command, channel'
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 20, commands.BucketType.guild)
    async def enablecommand(self, ctx, command: str, channel: discord.TextChannel = None):
        restricted = ['disable', 'disablecommand', 'dcmd', 'ecmd', 'enablecommand', 'enable']
        if command in restricted:
            return await utils.send_error(ctx, f"Command `{command}` cannot be **enabled**")

        cmd = resolve_command(self.bot, command)
        if not cmd:
            return await utils.send_error(ctx, f"The command `{command}` does not exist, make sure you aren't using an alias")

        find = await self.status.find_one({'guild_id': ctx.guild.id})
        if not find or cmd.qualified_name not in find.get('disabled', {}):
            return await utils.send_error(ctx, f"Command `{command}` is not disabled")

        disabled_cmds = find.get("disabled", {})
        current = disabled_cmds[cmd.qualified_name]

        if not channel:
            disabled_cmds.pop(cmd.qualified_name, None)
            await self.status.update_one({"guild_id": ctx.guild.id}, {"$set": {"disabled": disabled_cmds}}, upsert=True)
            self.cmd_statuses.restart()
            return await utils.send_blurple(ctx, f"**Enabled** command `{command}` in all channels")

        if current == "all":
            return await utils.send_error(ctx, f"The command `{command}` is globally disabled. Enable it everywhere first.")

        if isinstance(current, list):
            if str(channel.id) not in current:
                return await utils.send_error(ctx, f"Command `{command}` is not disabled in {channel.mention}")
            current.remove(str(channel.id))
            if current:
                disabled_cmds[cmd.qualified_name] = current
            else:
                disabled_cmds.pop(cmd.qualified_name)
            await self.status.update_one({"guild_id": ctx.guild.id}, {"$set": {"disabled": disabled_cmds}}, upsert=True)
            self.cmd_statuses.restart()
        return await utils.send_blurple(ctx, f"**Enabled** command `{command}` in channel {channel.mention}")

    
    @commands.command(name='unban', description='Unban a user from the server', brief='user, reason', usage='ban_members', help='```Syntax: unban (user) (reason)\nExample: unban @kap.v2 redeemed themself```')
    @commands.guild_only()
    @utils.guild_perms(ban_members=True)
    @commands.cooldown(2, 8 ,commands.BucketType.member)
    async def unban(self, ctx, user: typing.Union[discord.User, int, str], *, reason: str = "No reason given"):
        hard_ban_find = await self.hardban_db.find_one({"guild_id": ctx.guild.id, "target_id": user.id})
        if hard_ban_find is not None:
            return await utils.send_error(ctx, f"User is **hardbanned**, to unban **{user.name}** get an **antinuke admin** to run **{ctx.prefix}hardunban {user.id}**")
        
        if isinstance(user, int):
            user_str = f"<@{user}>"
            user = discord.Object(id=user)
        else:
            user_str = user
        
        if isinstance(user, str):
            bans = await ctx.guild.bans()
            banned_user = discord.utils.find(lambda b: b.user.name == user, bans)
            if banned_user is None:
                return await utils.send_error(ctx, f"Couldn't find a ban for **{user}**")
            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": banned_user.user.id, "time": time, "mod": ctx.author.id, "action": "unban", "reason": reason, "case_id": case_id})
            await ctx.guild.unban(banned_user.user, reason=reason)
            self.bot.dispatch('mod_log', 'Unban', banned_user.user, ctx.author, case_id, ctx.guild, reason)
            await ctx.send(":thumbsup:")
        else:
            try:
                time = discord.utils.format_dt(datetime.datetime.now(), style='f')
                case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
                await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": user.id, "time": time, "mod": ctx.author.id, "action": "unban", "reason": reason, "case_id": case_id})
                await ctx.guild.unban(user, reason=reason)
                self.bot.dispatch('mod_log', 'Unban',user, ctx.author, case_id, ctx.guild, reason)
                await ctx.send(":thumbsup:")
            except (discord.NotFound, discord.Forbidden):
                return await utils.send_error(ctx, f"Couldn't find a ban for **{user}**")

    @commands.group(
        name="purge",
        description='Clean up messages inside a channel.',
        aliases=[
            "c",
            "clear"
        ],
        usage='manage_messages',
        brief='amount',
        invoke_without_command=True,
        help='```Syntax: purge (amount)\nExample: purge 5```'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge(
        self, 
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:
        if amount > 90:
            return await utils.send_error(ctx, f"Purge limit is **90** (`{amount}/90`)")
        if ctx.invoked_subcommand is None:
            await ctx.message.delete()
            await ctx.channel.purge(
                limit=amount,
                bulk=True,
                reason=ctx.author.display_name
            )

    @purge.command(
        name="user",
        aliases=['member', 'memb'],
        description='Clean up messages from a specific user.',
        help='```Syntax: purge member (member) (amount)```',
        usage='manage_messages',
        brief='member, amount'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_user(
        self,
        ctx: commands.Context,
        member: discord.Member,
        amount: int = 15
    ) -> discord.Message:

        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.author == member
        )
        await ctx.message.delete()
    
    @purge.command(
        name="bot",
        aliases=['bots', 'bt', 'bts'],
        description='Clean up messages from bots only.',
        usage='manage_messages',
        brief='amount',
        help='```Syntax: purge bots (amount)\nExample: purge bots 50```'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_bot(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:

        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.author.bot
        )
        await ctx.message.delete()

    
    @purge.command(
        description='Clean up links.',
        usage='manage_messages',
        brief='amount',
        name="links",
        aliases=['embeds'],
        help='```Syntax: purge links (amount)\nExample: purge links 50```'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_embeds(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:
        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.embeds or 'http://' in m.content or 'https://' in m.content
        )
        await ctx.message.delete()
    
    @purge.command(
        name="attachments",
        aliases=[
            'files',
            'images'
        ],
        usage='manage_messages',
        brief='amount',
        description='Clean up attachments.',
        help='```Syntax: purge attachments (amount)\nExample: purge attachments 50```'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_attachments(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:
        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.attachments
        )
        await ctx.message.delete()

    @purge.command(
        name="humans",
        aliases=['members'],
        brief='amount',
        usage='manage_messages',
        help='```Syntax: purge humans (amount)\nExample: purge humans 50```',
        description='Clean up messages sent by humans.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_humans(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:

        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: not m.author.bot
        )
        await ctx.message.delete()
    
    @purge.command(
        name="invites",
        aliases=[
            'inv',
            'invite'
        ],
        brief='amount',
        usage='manage_messages',
        description='Clean up invites.',
        help='```Syntax: purge invites (amount)\nExample: purge invites 50```'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_invites(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:
        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: '.gg/' in m.content or '/invite/' in m.content
        )
        await ctx.message.delete()
    
    @purge.command(
        name="reactions",
        aliases=[
            'reacts',
            'emoji'
        ],
        brief='amount',
        usage='manage_messages',
        help='```Syntax: purge reactions (amount)\nExample: purge reactions 50```',
        description='Clean up reactions.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_reactions(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:
        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        await ctx.message.delete()
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.emojis
        )

    
    @purge.command(
        name="stickers",
        aliases=['sticker'],
        brief='amount',
        usage='manage_messages',
        help='```Syntax: purge stickers (amount)\nExample: purge stickers 50```',
        description='Clean up stickers.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_stickers(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:
        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.stickers
        )
        await ctx.message.delete()
    
    @purge.command(
        name="mentions",
        aliases=['mention'],
        brief='amount',
        usage='manage_messages',
        help='```Syntax: purge mentions (amount)\nExample: purge mentions 50```',
        description='Clean up mentions.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_mentions(
        self,
        ctx: commands.Context,
        amount: int = 15
    ) -> discord.Message:
        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        await ctx.message.delete()
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.mentions
        )



    
    @purge.command(
        name="after",
        aliases=['since'],
        brief='message',
        usage='manage_messages',
        help='```Syntax: purge after (message)```',
        description='Clean up after a specific message.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_after(
        self,
        ctx: commands.Context,
        message: discord.Message
    ) -> discord.Message:

        if message.channel != ctx.channel:
            return await utils.send_error(ctx, "The **message channel** must be in this channel.")
        

        await ctx.channel.purge(
            limit=300,
            after=message,
            before=ctx.message,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.mentions
        )

    
    @purge.command(
        name="between",
        aliases=['range'],
        brief='message, message',
        usage='manage_messages',
        help='```Syntax: purge between (message) (message)```',
        description='Clean up between messages.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_between(
        self,
        ctx: commands.Context,
        start: discord.Message,
        end: discord.Message
    ) -> discord.Message:

        if start.channel != ctx.channel or end.channel != ctx.channel:
            return await utils.send_error(ctx, "The **message channel** must be in this channel.")
        await ctx.message.delete()
        await ctx.channel.purge(
            limit=300,
            after=end,
            before=start,
            bulk=True,
            reason=ctx.author.display_name
        )

        
    @purge.command(
        name="upto",
        aliases=['upt', 'ut'],
        brief='message',
        usage='manage_messages',
        help='```Syntax: purge upto (message)```',
        description='Purge up to a specific message.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_between(
        self,
        ctx: commands.Context,
        message: discord.Message
    ) -> discord.Message:

        if message.channel != ctx.channel:
            return await utils.send_error(ctx, "The **message channel** must be in this channel.")
   
        await ctx.channel.purge(
            limit=300,
            after=message,
            before=ctx.message,
            bulk=True,
            reason=ctx.author.display_name
        )
        await ctx.message.delete()
    
    @purge.command(
        name="startswith",
        aliases=['start'],
        brief='string, amount',
        usage='manage_messages',
        help='```Syntax: purge startswith (string) (amount)```',
        description='Clean up messages that start with a specific string.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_startswith(
        self,
        ctx: commands.Context,
        string: str,
        amount: int = 15
    ) -> discord.Message:

        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        await ctx.message.delete()
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.content and m.content.lower().startswith(string.lower())
        )


    
    @purge.command(
        name="endswith",
        aliases=['end'],
        brief='string, amount',
        usage='manage_messages',
        help='```Syntax: purge endswith (string) (amount)```',
        description='Clean up messages that end with a specific string.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_endswith(
        self,
        ctx: commands.Context,
        string: str,
        amount: int = 15
    ) -> discord.Message:

        if amount > 1000:
            return await utils.send_error(ctx, f"You can only delete 1000 messages at a time.")
        await ctx.message.delete()
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.content and m.content.lower().endswith(string.lower())
        )

    

    @purge.command(
        name="contains",
        aliases=['contain'],
        brief='string, amount',
        usage='manage_messages',
        help='```Syntax: purge contains (string) (amount)```',
        description='Clean up messages that contain a specific string.'
    )
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def purge_contains(
        self,
        ctx: commands.Context,
        string: str,
        amount: int = 15
    ) -> discord.Message:

        if amount > 100:
            return await utils.send_error(ctx, f"You can only delete 100 messages at a time.")
        await ctx.message.delete()
        await ctx.channel.purge(
            limit=amount,
            bulk=True,
            reason=ctx.author.display_name,
            check=lambda m: m.content and string.lower() in m.content.lower()
        )

    @commands.command(
        name='enlarge',
        aliases=['ejumbo', 'ebig', 'jumbo', 'e'],
        description='Enlarge an emoji.',
        brief='emoji',
        help='```Syntax: enlarge (emoji)\nExample: enlarge :fire:```'
    )
    @commands.cooldown(1, 14, commands.BucketType.user)
    @utils.guild_perms(manage_messages=True)
    async def enlarge(self, ctx: commands.Context, emoji: typing.Union[discord.Emoji, discord.PartialEmoji, str]):
        
        if isinstance(emoji, (discord.Emoji, discord.PartialEmoji)):
            return await ctx.reply(file=await emoji.to_file())

        async with ctx.typing():
            try:
                return await ctx.reply(
                    file=await utils.file(url=
                        f"https://em-content.zobj.net/thumbs/240/twitter/322/{'-'.join(unicodedata.name(emoji).lower().split())}_{ord(emoji):x}.png", filename=
                        f"{unicodedata.name(emoji)}.png"
                    )
                )
            except Exception as e:
                return await utils.send_error(ctx, 'Please provide a **valid** emoji')

async def setup(bot):
    await bot.add_cog(moderation(bot))