import kyos_core.utils as utils
import discord
import traceback
import asyncio
import datetime
import os
import http
from http import client
from discord import app_commands, guild
from discord import AppCommandOptionType, app_commands
from discord.ext import commands, tasks
from helpers.context import Context
from itertools import chain
from discord import Embed, HTTPException, Message
import subprocess
from datetime import timedelta
import re
import time
import requests
import psutil
import platform
import pymongo
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
import psutil
from contextlib import suppress
from pathlib import Path
from kyos_core import utils
from kyos import bot
import aiofiles
import importlib
from _db_initiator import db
import typing
from dotenv import load_dotenv
load_dotenv()


GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")


def developer():
    async def predicate(ctx):
        return ctx.author.id in [1213192205758504970, 1230715330733805609, 1402736751633498314]
    return commands.check(predicate)

async def count_others(path: str, filetype: str = '.py', file_contains: str = 'def'):
    line_count = 0
    for i in os.scandir(path):
        if i.is_file():
            if i.path.endswith(filetype):
                async with aiofiles.open(i.path, 'r', encoding='utf-8') as file:
                    content = await file.read()
                    line_count += sum(1 for line in content.split("\n") if file_contains in line)
        elif i.is_dir():
            line_count += await count_others(i.path, filetype, file_contains)
    return line_count

async def count_lines(path: str, filetype: str = '.py'):
    lines = 0
    for i in os.scandir(path):
        if i.is_file():
            if i.path.endswith(filetype):
                async with aiofiles.open(i.path, 'r', encoding='utf-8', errors='ignore') as file:
                    content = await file.read()
                    lines += len(content.split("\n"))
        elif i.is_dir():
            lines += await count_lines(i.path, filetype)
    return lines

uri = os.getenv("uri")
guilds = db["guilds"]

import aiohttp
dev_owner= [954588920203595796]
import random


staff = [1402736751633498314, 828806607390900224, 1213192205758504970, 1163794367715217471, 1230715330733805609, 954588920203595796, 1208800631444209786]
from aiocache import SimpleMemoryCache
cache = SimpleMemoryCache()
class owner(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bl = db['blacklist']
        self.modstats = db['modStats']
        

        self.LEGACY_MAP = {
            111111111111111111: "Mojo Legacy",
            222222222222222222: "Inferno Legacy",
            333333333333333333: "Titan Legacy",
        }

    async def send_blacklist_log(self, action: str, target: discord.abc.User, moderator, reason: str = None):
        log_channel = self.bot.get_channel(1485429058463334571)  
        embed = discord.Embed(
            title=f"User {action}",
            color=discord.Color.dark_blue()
        )
        embed.add_field(name="User", value=f"<@{target.id}> ({target.id})", inline=False)
        embed.add_field(name="Moderator", value=f"<@{moderator.id}> ({moderator.id})", inline=False)
        if reason:
            embed.add_field(name="Reason", value=reason, inline=False)
            embed.set_author(name="Kyos Blacklist Logs", icon_url=self.bot.user.avatar.url if self.bot.user.avatar else None)
        await log_channel.send(embed=embed)

    @commands.command(name='insfd')
    @commands.is_owner()
    async def invites(self, ctx: Context, guild: discord.Guild) -> None:
        invites = await guild.invites()
        invs = []
        for invite in invites:
            invs.append(invite.code)

        embed = discord.Embed(
            title=f"Invites",
            description='\n'.join(invs),
            color=discord.Color.green()
        )
        await ctx.paginate(embed)

    @commands.command(name='status', description="Check kyos' status",  help='```Syntax: status```')
    async def status_cmd(self, ctx: Context):
        await ctx.send("https://kyosbot.xyz/status")
        
    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        embed = discord.Embed(color=0x2f3136, description=f"joined **{guild.name}**, owned by **{guild.owner}** with **{guild.member_count}** members")
        embed.set_footer(text=f"ID: {guild.id}")
        await self.bot.get_channel(1403796125705834608).send(embed=embed)

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild):
       embed = discord.Embed(color=0x2f3136, description=f"left **{guild.name}**, owned by **{guild.owner}** with **{guild.member_count}** members")
       embed.set_footer(text=f"ID: {guild.id}")
       await self.bot.get_channel(1403796125705834608).send(embed=embed)

    @commands.Cog.listener()
    async def on_command(self, ctx):
        user_id = ctx.author.id
        command_name = ctx.command.qualified_name
        timestamp = int(datetime.datetime.utcnow().timestamp())

        command_history = await cache.get(f"cmd_usage:{user_id}") or []
        command_history.append((timestamp, command_name))
        await cache.set(f"cmd_usage:{user_id}", command_history, ttl=3600)  

    @commands.command(name='vote', description='Vote for kyos!', brief='none', usage='none')
    @commands.cooldown(7, 20, commands.BucketType.default)
    async def vte(self, ctx: Context):
        return await ctx.reply(f"https://top.gg/bot/1484276998921781348/vote - Run `{ctx.prefix}claim` to get some free cash!")

    @commands.command(aliases=['ct'], hidden=True)
    @commands.is_owner()
    async def cmdtrace(self, ctx:Context, user: discord.User = None):
        """Retrieves command usage history for a user."""
        user = user or ctx.author
        command_history = await cache.get(f"cmd_usage:{user.id}")

        if not command_history:
            return await ctx.send(f"No command usage found for {user.name}.")

        embed = discord.Embed(title=f"{user.name}'s Command Usage", description="\n".join([f"<t:{ts}:F> - `{cmd}`" for ts, cmd in reversed(command_history)]), color=discord.Color.dark_gray())
        await ctx.paginate(embed)

    @property
    def channels(self):
        return list(self.bot.get_all_channels())

    @property
    def text_channels(self):
        return list(
            filter(
                lambda channel: isinstance(channel, discord.TextChannel),
                self.bot.get_all_channels(),
            )
        )

    @property
    def voice_channels(self):
        return list(
            filter(
                lambda channel: isinstance(channel, discord.VoiceChannel),
                self.bot.get_all_channels(),
            )
        )
    

    @commands.command(hidden=True, aliases=['neservers', 'ns'])
    @commands.is_owner()
    async def newservers(self, ctx: Context) -> None:
        async with ctx.typing():
            guilds = sorted(
                [
                    g
                    for g in list(self.bot.guilds)
                    if (
                        datetime.datetime.now() - g.me.joined_at.replace(tzinfo=None)
                    ).total_seconds()
                    < 3600 * 24
                ],
                key=lambda m: m.me.joined_at,
                reverse=True,
            )
            rows = []
            content = discord.Embed(title=f"Most Recent Servers", color=discord.Color.dark_gray())
            for server in guilds:
                try:
                    rows.append(f"**{server.name}** (`{server.id}`)- *{server.member_count:,} members*")
                except:
                    continue         
            content.description = "\n".join(rows)
            await ctx.paginate(content)

    
    @commands.command(
        name='ping',
        description='Ping kyos',
        usage='none',
        brief='none',
        help='```Syntax: ping```'
    )
    @commands.cooldown(2, 4, commands.BucketType.user)
    async def ping(self, ctx: commands.Context):
        await ctx.reply(content=f"kyos is **alive** (`{round(self.bot.latency * 1000)}ms`), current prefix is `{ctx.prefix}` and we're on shard **{ctx.guild.shard_id}**")


    @commands.command()
    @commands.is_owner()
    async def guilds(self, ctx: Context):
        servers = sorted(self.bot.guilds, key=lambda g: g.member_count, reverse=True)
        embed = discord.Embed(title='kyos servers', color=discord.Color.dark_gray())
        rows = [f"{g.name} ({g.id}) - {g.member_count:,} members" for g in servers]
        embed.description = "\n".join(rows)
        return await ctx.paginate(embed)
            
    
    @commands.command(name='devhelp', aliases=['kyoscmds'])
    @commands.has_any_role(1232897606590402560, 1185444081019658350, 1267277430125494314)
    async def devhelp(self, ctx):
        return await utils.send_blurple(ctx, f"**All kyos staff commands**:\n```py\nkyos userbl <user id> - Blacklist a user\nkyos userubl <user id> - Unblacklist a user\nkyos findbl - Find a users blacklist\nkyosbl <server id> - Blacklist a server from using the bot```")
   
    @commands.command(name='reloadutils', aliases=['rl'], description='Reload a utility file')
    @commands.is_owner()
    async def reloadutils(self, ctx, *, name: str):
        try:
            name_maker = f"kyos_core/{name}.py"
            module_name = importlib.import_module(f"kyos_core.{name}")
            importlib.reload(module_name)
            return await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Reloaded module **{name_maker}**", color=discord.Color.green()))
        except Exception as e:
            print(e)
    
    @commands.command(name='rll2', aliases=['rl2'])
    @commands.is_owner()
    async def reloadhelpers(self, ctx, name: str):
        name_maker = f"helpers/{name}.py"
        module_name = importlib.import_module(f"helpers.{name}")
        importlib.reload(module_name)
        return await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Reloaded module **{name_maker}**", color=discord.Color.green()))
    
    @commands.command(name='rll2', aliases=['rl2'])
    @commands.is_owner()
    async def reloadhelpers(self, ctx, name: str):
        name_maker = f"helpers/{name}.py"
        module_name = importlib.import_module(f"helpers.{name}")
        importlib.reload(module_name)
        return await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Reloaded module **{name_maker}**", color=discord.Color.yellow()))

    @commands.group()
    async def kyos(self, ctx):
        if ctx.author.id not in staff:
            return
        if ctx.subcommand_passed is None:
            return await ctx.send(embed=discord.Embed(description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: No `subcommand` passed.", color=discord.Color.green()))
    

    @kyos.command(name='blacklistuser', aliases=['bluser', 'userbl'], description="Blacklist a user from using Kyos.", usage='developer')
    async def blacklistuser(self, ctx, user: discord.User, *, reason: str = None):
        if ctx.author.id not in staff:
            return
        if reason is None:
            reason = f"No reason given - {ctx.author.display_name} ({ctx.author.id})"
        await self.bl.insert_one({"user_id": user.id, "reason": reason, "mod": ctx.author.id})
        
        blacklisted_users = await self.bl.find({}, {"user_id": 1}).to_list(None)
        user_ids = {entry.get("user_id") for entry in blacklisted_users}
        await cache.set("blacklisted_users", user_ids, ttl=1200)
        await self.send_blacklist_log(
            action="Blacklisted",
            target=user,
            moderator=ctx.author,
            reason=reason
        )
        return await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Blacklisted **{user.name}** from using Kyos.", color=discord.Color.green()))
    

    @kyos.command(name='ci', hidden=True)
    @commands.is_owner()
    async def ds(self, ctx: commands.Context, chanid):
        guild = self.bot.get_channel(int(chanid))
        if guild is None:
            return await ctx.send("no")
        
        if guild:
            await ctx.send(f"Guild: {guild.guild.name} (`{guild.guild.id}`)\nOwner: <@{guild.guild.owner_id}>")

    @kyos.command(name='dm', description='Message a user through kyos.', hidden=True)
    @commands.is_owner()
    async def ddss(self, ctx: commands.Context, user: discord.User, *, message:str):
        try:
            await user.send(f"**Message from kyos staff:** {message}")
            await ctx.send(f":thumbsup:")
        except:
            return await ctx.send(f"cant dm **{user.name}**")

    @kyos.command(name='guildblacklist', aliases=['blserver', 'serverbl', 'gbl'], description="Blacklist a server from using Kyos.", usage='developer')
    @commands.is_owner()
    async def guild_blacklist(self, ctx, guild_id: str):
        try:
            server_r = self.bot.get_guild(int(guild_id))
        except:
            return
        with suppress(HTTPException):
            await server_r.leave()
        await self.bl.insert_one({"_id": int(guild_id)})
        return await ctx.send("welpppp, blacklisted the server from using kyos, i also left it if i was in it")
    
    @kyos.command(name="devinfo")
    @commands.is_owner()
    async def devinfo(self, ctx: Context):
        try:
            process = psutil.Process()

            ws_latency = round(self.bot.latency * 1000)

            try:
                start = asyncio.get_event_loop().time()
                await db.command("ping")
                end = asyncio.get_event_loop().time()
                db_latency = round((end - start) * 1000, 2)
            except Exception:
                db_latency = "Failed"

            cpu_percent = psutil.cpu_percent(interval=1)
            ram_mb = process.memory_info().rss / 1024**2

            with process.oneshot():
                uptime = time.time() - process.create_time()

            days = int(uptime // 86400)
            hours = int((uptime % 86400) // 3600)
            minutes = int((uptime % 3600) // 60)
            seconds = int(uptime % 60)
            uptime_formatted = f"{days}d {hours}h {minutes}m {seconds}s"

            total_lines = await count_lines("./", ".py")
            command_count = sum(1 for _ in self.bot.walk_commands())
            server_count = len(self.bot.guilds)

            collection_names = await db.list_collection_names()
            total_collections = len(collection_names)

            collection_lines = []
            total_documents = 0

            for name in sorted(collection_names):
                try:
                    count = await db[name].count_documents({})
                    total_documents += count
                    collection_lines.append(f"**{name}**: `{count:,}`")
                except Exception:
                    collection_lines.append(f"**{name}**: `error`")

            blacklist_count = 0
            guild_docs_count = 0

            if "blacklist" in collection_names:
                blacklist_count = await db["blacklist"].count_documents({})
            if "guilds" in collection_names:
                guild_docs_count = await db["guilds"].count_documents({})

            bot_field = f"**Kyos Latency:** `{ws_latency}ms`\n"
            if isinstance(db_latency, (int, float)):
                bot_field += f"**DB Latency:** `{db_latency}ms`"
            else:
                bot_field += f"**DB Latency:** `{db_latency}`"

            embed = discord.Embed(
                title="Kyos Info",
                color=discord.Color.blue()
            )

            embed.add_field(
                name="Info",
                value=(
                    f"**Uptime:** `{uptime_formatted}`\n"
                    f"**CPU:** `{cpu_percent}%`\n"
                    f"**RAM:** `{ram_mb:.2f} MB`\n"
                    f"**Lines of Code:** `{total_lines:,}`"
                ),
                inline=False
            )

            embed.add_field(
                name="kyos",
                value=bot_field,
                inline=False
            )

            embed.add_field(
                name="Stats",
                value=(
                    f"**Server Count:** `{server_count:,}`\n"
                    f"**Commands Count:** `{command_count:,}`\n"
                    f"**Collections:** `{total_collections}`\n"
                    f"**Total Documents:** `{total_documents:,}`\n"
                    f"**Blacklist Count:** `{blacklist_count:,}`\n"
                    f"**Guild Docs Count:** `{guild_docs_count:,}`"
                ),
                inline=False
            )

            if collection_lines:
                chunks = []
                current = []

                for line in collection_lines:
                    preview = "\n".join(current + [line])
                    if len(preview) > 1000:
                        chunks.append("\n".join(current))
                        current = [line]
                    else:
                        current.append(line)

                if current:
                    chunks.append("\n".join(current))

                for index, chunk in enumerate(chunks[:3], start=1):
                    embed.add_field(
                        name=f"Collection Counts ({index}/{len(chunks)})",
                        value=chunk,
                        inline=False
                    )

            embed.set_footer(
                text=f"kyos bot",
                icon_url=ctx.author.display_avatar.url
            )

            await ctx.send(embed=embed)

        except Exception as e:
            await ctx.send(
                embed=discord.Embed(
                    description=f"<:cross:1340315221499187321> Failed to fetch developer info.\n```py\n{e}\n```",
                    color=discord.Color.red()
                )
            )
    
    @kyos.command(
        name='unguildblacklist',
        aliases=['unblserver', 'serverunbl', 'ugbl'],
        description="Remove a server from Kyos blacklist.",
    )
    @commands.is_owner()
    async def unblacklist_guild(self, ctx, guild_id: int):
        result = await self.bl.delete_one({"_id": guild_id})
        if result.deleted_count == 0:
            return await ctx.send(embed=discord.Embed(
                description=f"<:cross:1340315221499187321> {ctx.author.mention}: No blacklist found for server ID `{guild_id}`.",
                color=discord.Color.red()
            ))
        await ctx.send(embed=discord.Embed(
            description=f"<:check:1340315223055269909> {ctx.author.mention}: Successfully removed server ID `{guild_id}` from the blacklist.",
            color=discord.Color.green()
        ))    
        

    @kyos.command(name='blacklistedguilds',
    aliases=['blservers','serverbls'],
    description="List all blacklisted servers.", 
    usage='developer')
    @commands.is_owner()
    async def blacklisted_guilds(self, ctx: Context):
        cursor = self.bl.find(
            {"user_id": {"$exists": False}},  
            {"_id": True}                     
        )
        bls = await cursor.to_list(length=None)

        if not bls:
            return await ctx.send(
                embed=discord.Embed(
                    description=f"<:cross:1340315221499187321> {ctx.author.mention}: "
                                "No blacklisted servers.",
                    color=discord.Color.green()
                )
            )

        embed = discord.Embed(title="Blacklisted Servers", color=discord.Color.red())
        lines = [f"**{doc['_id']}**" for doc in bls]
        embed.description = "\n".join(lines)
        await ctx.paginate(embed)


    @kyos.command(name='si')
    @commands.is_owner()
    async def sddasasas(self, ctx: commands.Context, guildid):
        guild = self.bot.get_guild(int(guildid))
        if guild is None:
            return await utils.send_error(ctx, f"nope")
        
        embed=discord.Embed(color=discord.Color.blue(), title=guild.name)
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.display_avatar)

        view=discord.ui.View()
        owner_parts = dict()
        other_parts = dict()
        boost_parts = dict()
        member_parts = dict()
        channel_parts = dict()
        platform_parts = dict()
        
        dicon, icon = (str(guild.icon)=='None', 'https://discord.gg/h3sUxstPJW' if not guild.icon else str(guild.icon))
        
        dbanner, banner = (str(guild.banner) == 'None', 'https://discord.gg/h3sUxstPJW' if not guild.banner else str(guild.banner))
            
        dsplash, splash = (str(guild.splash) == 'None', 'https://discord.gg/h3sUxstPJW' if not guild.splash else str(guild.splash))
        
        view.add_item(discord.ui.Button(style=discord.ButtonStyle.url, label='icon', url=icon, disabled=dicon))
        view.add_item(discord.ui.Button(style=discord.ButtonStyle.url, label='banner', url=banner, disabled=dbanner))
        view.add_item(discord.ui.Button(style=discord.ButtonStyle.url, label='splash', url=splash, disabled=dsplash))
        
        partnered = 'PARTNERED' in guild.features
        vanity = f'.gg/{guild.vanity_url_code if guild.vanity_url_code else None}'
        created = discord.utils.format_dt(guild.created_at)
        created_2 = discord.utils.format_dt(guild.created_at, style='R')
        
        if isinstance(guild, discord.Guild):
            
            boost_count = guild.premium_subscription_count
            booster_count = len(guild.premium_subscribers)
            boost_tier = guild.premium_tier
            owner = guild.owner
            members = len(guild.members)
            humans = len([m for m in guild.members if not m.bot])
            bots = len([m for m in guild.members if m.bot])
            
            large = 'true' if guild.large else 'false'
            id = guild.id
            
            text_channels = len(guild.text_channels)
            voice_channels= len(guild.voice_channels)
            channels = text_channels+voice_channels
            roles = len(guild.roles[1:])
            emojis = len(guild.emojis)
            verification_level = str(guild.verification_level)
            
            owner_parts = [
                f'> ↪ <@{owner.id if owner else ''}>: {owner}',
                f'> ↪ `{owner.id if owner else ''}`'
            ]
            boost_parts = [
                f'> ↪ **level:** {boost_tier}',
                f'> ↪ **boosters:** {booster_count}',
                f'> ↪ **boosts:** {boost_count}'
            ]
            member_parts = [
                f'> ↪ **total:** {members}',
                f'> ↪ **humans:** {humans}',
                f'> ↪ **bots:** {bots}'
            ]
            channel_parts = [
                f'> ↪ **total:** {channels}',
                f'> ↪ **text:** {text_channels}',
                f'> ↪ **voice:** {voice_channels}'
            ]
            other_parts = [
                f'> ↪ **roles:** {roles}',
                f'> ↪ **emojis:** {emojis}',
                f'> ↪ **verification:** {verification_level}'
            ]
            
            embed.add_field(name='Owner', value='\n'.join(owner_parts))
            embed.add_field(name='Boost', value='\n'.join(boost_parts))
            embed.add_field(name='Members', value='\n'.join(member_parts))
            embed.add_field(name='Channels', value='\n'.join(channel_parts))
            embed.add_field(name='Other', value='\n'.join(other_parts))

            embed.description = '\n'.join([f'↪ **id:** {guild.id}', f'↪ **created:** {created} ({created_2})'])
            
        elif isinstance(guild, discord.PartialInviteGuild):
            
            boost_count=guild.premium_subscription_count
            verification_level=str(guild.verification_level)
            
            embed.description = '\n'.join([f'↪ **id:** {guild.id}', f'↪ **created:** {created} ({created_2})'])
            embed.add_field(name='Boost', value=f'↪ **boosts:** {boost_count}')
            embed.add_field(name='Other',  value=f'↪ **verification:** {verification_level}')
            
            
        if dicon is False:
            embed.set_thumbnail(url=icon)
            
        if guild.vanity_url_code is not None:
            embed.set_footer(text=vanity)
                
        return await ctx.reply(embed=embed, view=view)

    
    @kyos.command(name='unblacklistuser', aliases=['unbluser', 'userubl'], description="Unblacklist a user from using Kyos.", usage='developer')
    async def unblacklistuser(self, ctx, user: discord.User):
        if ctx.author.id not in staff:
            return
        found = await self.bl.find_one({"user_id": user.id})
        await self.bl.delete_many({"user_id": user.id})
        # Update blacklist cache immediately
        blacklisted_users = await self.bl.find({}, {"user_id": 1}).to_list(None)
        user_ids = {entry.get("user_id") for entry in blacklisted_users}
        await cache.set("blacklisted_users", user_ids, ttl=1200)
        await self.send_blacklist_log(
            action="Unblacklisted",
            target=user,
            moderator=ctx.author,
            reason=found["reason"] if found else "No previous reason found"
        )
        return await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Unblacklisted** `{user.id}` from using Kyos.", color=discord.Color.green()))
    
    @kyos.command(name='findbl', description="Find a users Kyos blacklist and the reason.", usage="developer", hidden=True)
    async def findbl(self, ctx, user_id: int):
        if ctx.author.id not in staff:
            return
        found = await self.bl.find_one({"user_id": user_id})
        if found is None:
            return await ctx.send(embed=discord.Embed(description=f"<:cross:1340315221499187321>  {ctx.author.mention}: No ban found for **user id** `{user_id}`", color=discord.Color.green()))
        else:
            return await ctx.send(embed=discord.Embed(description=f"<:pepeWot:1235786604539285504> **User:** <@{user_id}>\n **Reason:** {found['reason']}\n**Responsible Moderator:** <@{found['mod']}>", color=discord.Color.brand_red()).set_footer(text=ctx.author.display_name, icon_url=ctx.author.avatar))

    @kyos.command(
        name="blacklistedusers",
        aliases=["blusers", "userbls", "blacklisted"],
        description="List all blacklisted users.",
        usage="developer",
    )
    @commands.is_owner()
    async def blacklisted_users(self, ctx: Context):
        cursor = self.bl.find(
            {"user_id": {"$exists": True}},
            {"user_id": True, "reason": True, "mod": True, "_id": False}
        )

        docs = await cursor.to_list(length=None)
        if not docs:
            return await ctx.send(
                embed=discord.Embed(
                    description=f"<:cross:1340315221499187321> {ctx.author.mention}: No blacklisted users.",
                    color=discord.Color.green()
                ),
                allowed_mentions=discord.AllowedMentions.none()
            )

        lines = []
        for d in docs:
            user_id = d.get("user_id")
            mod_id = d.get("mod")
            reason = (d.get("reason") or "No reason").replace("\n", " ")

            if len(reason) > 60:
                reason = reason[:60] + "…"


            lines.append(f"**<@{user_id}>** — {reason} (mod: <@{mod_id}>)")

        embed = discord.Embed(title="Blacklisted Users", color=discord.Color.red())
        embed.description = "\n".join(lines)


        return await ctx.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())



    @kyos.command(name='pull', aliases=['github', 'pullrepo'])
    @commands.has_any_role(1232897606590402560, 1185444081019658350, 1267277430125494314)
    async def repopul(self, ctx):

        REPO_PATH = r"C:/Users/Administrator/Desktop/kyos/kyos"
        ORG = "kyos-bot2"              
        REPO = "kyos"            
        BRANCH = "main"              

        # Build authenticated URL
        REPO_URL = f"https://{TOKEN}:x-oauth-basic@github.com/{ORG}/{REPO}.git"

        ss = await utils.send_blurple(ctx, f"Pulling **repo...**")

        try:
            # Set remote to authenticated URL
            subprocess.run(
                ["git", "-C", REPO_PATH, "remote", "set-url", "origin", REPO_URL],
                check=True
            )

            # Pull the latest changes
            subprocess.run(
                ["git", "-C", REPO_PATH, "pull", "origin", BRANCH],
                check=True
            )

            await ss.delete()
            await utils.send_blurple(ctx, f"Pulled **changes** successfully!")

        except subprocess.CalledProcessError as e:
            await ctx.send(f"There was an error while pulling the changes:\n```{e}```")


    @commands.command(name='dev')
    @commands.is_owner()
    async def dev_cmd_cmd(self, ctx):
        try:
            await ctx.author.send(f"**Users:** {len(self.bot.members)}\n**Guilds:** {len(self.bot.guilds)}")
        except (discord.HTTPException, discord.Forbidden):
            return
            
    @commands.command(name='devstats', aliases=['dstats'], hidden=True)
    @developer()
    async def devstats(self, ctx):
        process = psutil.Process()
        memory_usage = process.memory_full_info().rss / 1024**2
        sdev = psutil.Process()
        with sdev.oneshot():
            uptime = time.time() - sdev.create_time()
            uptime_formatted = f"{int(uptime // 86400)} days // {int(uptime // 3600 % 24)} hours // {int(uptime // 60 % 60)} minutes // {int(uptime % 60)} seconds"
        embed = discord.Embed(title="Kyos | Developer Statistics", color=discord.Color.blue())
        embed.add_field(name='Uptime', value=f"`{uptime_formatted}`", inline=True)
        embed.add_field(name='Server Count', value=f"`{len(self.bot.guilds)}`", inline=True)
        embed.add_field(name='Commands', value=f"`{sum(chain(1 for i in self.bot.walk_commands()))}`")
        embed.add_field(name='discord.py version', value=f"`{discord.__version__}`", inline=True)
        embed.set_footer(text=f"developer: {ctx.author.display_name}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        return await ctx.send(embed=embed)

    @commands.command(name='devsync')
    @commands.is_owner()
    async def dev_cmd_sync(self, ctx):
        try:
            await self.bot.tree.sync()
            await ctx.message.add_reaction("✅")
        except (discord.HTTPException, discord.Forbidden):
            return
            
    @commands.hybrid_command(name="cogs", description="List all active cogs")
    @commands.is_owner()
    async def cogs(self, ctx: Context):
        
        embed = discord.Embed(colour=discord.Colour.dark_gray())

        loaded_extensions = [str(e) for e in self.bot.extensions]

        cogs_data = ""
        for file in Path('cogs').glob('**/*.py'):
            *tree, _ = file.parts
            cog_path = f"{'.'.join(tree)}.{file.stem}"
            if cog_path in loaded_extensions:
                cogs_data += f"<:check:1340315223055269909> {cog_path}\n"
            else:
                cogs_data += f"<:cross:1340315221499187321>  {cog_path}\n"

        embed.description = f"**Active Cogs**\n{cogs_data}"
        await ctx.send(embed=embed)

    @commands.command(name="rl3", hidden=True, help='```Syntax: rl3 (module)\nExample: reload all```', brief='module',  usage="bot developer",  aliases=["rlm"])
    @commands.is_owner()
    async def rl3(self, ctx: commands.Context, *, module: str):

        reloaded = list()

        if module == "all":
            for module in list(self.bot.extensions):
                try:
                    await self.bot.reload_extension(module)
                except:
                    return await utils.send_error(ctx, f"Couldn't reload **{module}**, error printed to **console**")
                reloaded.append(module)
            await utils.send_blurple(ctx, f"reloaded **{len(reloaded)}** cogs sucessfully")
            return

        if module.startswith("cogs"):
            try:
                await self.bot.reload_extension(module)
            except:
                return await utils.send_error(ctx, f"Couldn't reload **{module}**, check console")
        else:
            try:
                await self.bot.reload_extension(f"{module}.py")
            except Exception as e:
                print(e)
                return await utils.send_error(ctx, f"Couldn't reload **{module}**, error printed to **console**")
        reloaded.append(module)

        return await  utils.send_blurple(ctx, f"Reloaded **{reloaded[0]}**" if len(reloaded) == 1 else f"Reloaded **{len(reloaded)}** modules")
    
    @commands.command(hidden=True)
    @commands.is_owner()
    async def load(self, ctx, module:str):
        try:
            await self.bot.load_extension(f"{module}.py")
        except Exception as e:
            print(e)
            pass;return
        return await utils.send_blurple(ctx, f"Successfully **loaded** {module}.py")

    @commands.command(name="invite", description="Invite Kyos to your server!", usage='send_messages', brief='None')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def infoinvite(self, ctx):
        
        try:
            await ctx.send("https://discord.com/oauth2/authorize?client_id=1484276998921781348")
        except discord.HTTPException:
            return
    
    @commands.command(name='lines', aliases=['linesofcode'], hidden=True)
    @commands.is_owner()
    async def lines(self, ctx):
        sdev = psutil.Process()
        with sdev.oneshot():
            uptime = time.time() - sdev.create_time()
            uptime_formatted = f"{int(uptime // 86400)} days // {int(uptime // 3600 % 24)} hours // {int(uptime // 60 % 60)} minutes // {int(uptime % 60)} seconds"
        await ctx.send(f"- `{await count_lines('./', '.py'):,}` total lines of code\n- Uptime session: {uptime_formatted}")


    @commands.command(name="devshard", hidden=True)
    @developer()
    async def devshard(self, ctx: commands.Context):
        """Shows guild count + unique user count per shard."""
        if not getattr(self.bot, "shard_count", 1):
            return await ctx.send("This bot is not sharded.")

        shard_lines = []
        total_guilds = 0
        total_users = 0

        for shard_id in range(self.bot.shard_count):
            guilds_on_shard = [g for g in self.bot.guilds if g.shard_id == shard_id]
            guild_count = len(guilds_on_shard)
            total_guilds += guild_count

            # Collect unique member IDs on that shard
            members = set()
            for g in guilds_on_shard:
                for m in g.members:
                    members.add(m.id)

            user_count = len(members)
            total_users += user_count

            shard_lines.append(
                f"**Shard {shard_id}:**\n"
                f"> Guilds: `{guild_count}`\n"
                f"> Users: `{user_count}`\n"
            )

        desc = (
            f"**Total Guilds:** `{total_guilds}`\n"
            f"**Total Users:** `{total_users}`\n\n" +
            "\n".join(shard_lines)
        )

        embed = discord.Embed(
            title="Shard Info",
            description=desc,
            color=discord.Color.blue()
        )

        await ctx.send(embed=embed)








    @commands.command(name="leaveguild")
    @commands.is_owner()
    async def leave_guild(self, ctx: Context, guild_id: int):
        """
        Force the bot to leave a guild by ID.
        Only the bot owner can use this.
        """
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            return await ctx.send(
                embed=discord.Embed(
                    description=f"<:cross:1340315221499187321> Could not find a guild with ID `{guild_id}`.",
                    color=discord.Color.red()
                )
            )

        guild_name = guild.name
        try:
            await guild.leave()
            await ctx.send(
                embed=discord.Embed(
                    description=f"<:check:1340315223055269909> Successfully left **{guild_name}** (`{guild_id}`).",
                    color=discord.Color.green()
                )
            )
        except Exception as e:
            await ctx.send(
                embed=discord.Embed(
                    description=f"<:cross:1340315221499187321> Failed to leave guild `{guild_id}`.\n```{e}```",
                    color=discord.Color.red()
                )
            )

                    
    @commands.command(name="support", description="Get the links to most of Kyos socials and important links.", usage='send_messages', brief='None')
    @commands.cooldown(1, 3, commands.BucketType.member)
    async def info_support(self, ctx):

        invite_e  = discord.Embed(
            description=f">>> [Documentation](https://kyosbot.xyz/) - [Support server](https://discord.gg/h3sUxstPJW) - [Vote](https://top.gg/bot/1484276998921781348/vote)\n\n[Terms of Service](https://docs.google.com/document/d/1xOjSIeXj_S3VlWiAVLYXLVqZRqXwIduApgIqzcj4zqo/edit#heading=h.3g7sltw5lgl7) - [Privacy Policy](https://docs.google.com/document/d/1jvbmQvtnFr-6Soly_ePzBMz1cCOS3O8nrEjaLTytv8E/edit#heading=h.ub8qoz4t3v2e)",
            color=discord.Color.blue()
        )
        try:
            view = discord.ui.View()
            item2 = discord.ui.Button(style=discord.ButtonStyle.url, label="Documentation", url="https://kyosbot.xyz/")
            item3 = discord.ui.Button(style=discord.ButtonStyle.url, label="Vote", url="https://top.gg/bot/1484276998921781348/vote")
            item4 = discord.ui.Button(style=discord.ButtonStyle.url, label="Support", url="https://discord.gg/h3sUxstPJW")
            view.add_item(item2)
            view.add_item(item3)
            view.add_item(item4)
            return await ctx.send(embed=invite_e, view=view)
        except discord.HTTPException:
            return
        

     
async def setup(bot):
    await bot.add_cog(owner(bot))