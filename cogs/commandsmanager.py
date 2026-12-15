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
from helpers.context import Context
from kyos_core import confirm as cop_is_gae
import re
import pymongo
from pymongo.mongo_client import MongoClient
import kyos_core.confirm as confirm
from discord.ext import commands
from pymongo.server_api import ServerApi
from kyos import bot
import pytz
import aiohttp
from funcs import mod_log_chan
from helpers.ctxpaginator import Paginator
from _db_initiator import db
import kyos_core.utils as utils
import kyos_core.utils as utils
from itertools import chain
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

uri = os.getenv("uri")
class commandsmanager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.aliases = db['cmdaliases']
        self.restrictcommand = db['commandRestrict']
        self.update_alias_cache.start()
        self.alias_cache = self.bot.alias_cache
        self.restrict_cache = self.bot.restrict_cmds
        self.update_restrict_cache.start()
        
    async def update_cache(self, guild_id: int):
        aliases = await self.aliases.find({"guild_id": guild_id}).to_list(None)
        self.alias_cache[guild_id] = aliases
        
    @tasks.loop(minutes=15)
    async def update_alias_cache(self):
        """Updates the alias cache every 15 minutes."""
        alias_data = await self.aliases.find({}).to_list(length=999)

        updated_cache = {}
        for entry in alias_data:
            guild_id = entry["guild_id"]
            alias = entry["alias"]
            command = entry["command"]
            arguments = entry.get("arguments", [])

            if guild_id not in updated_cache:
                updated_cache[guild_id] = []

            if not any(item["alias"] == alias and item["command"] == command for item in updated_cache[guild_id]):
                updated_cache[guild_id].append({"alias": alias, "command": command, "arguments": arguments})

        self.alias_cache = updated_cache

        
    @tasks.loop(minutes=15)
    async def update_restrict_cache(self):
        restrictions = await self.restrictcommand.find({}).to_list(length=999)
        
        updated_cache = {}
        for entry in restrictions:
            guild_id = entry["guild_id"]
            command_name = entry["command_name"]
            role_id = entry.get("role_id")
            channel_id = entry.get("channel")

            if guild_id not in updated_cache:
                updated_cache[guild_id] = {}

            updated_cache[guild_id][command_name] = {
                "role_id": role_id,
                "channel_id": channel_id,
            }

        self.restrict_cache = updated_cache


    


    @update_alias_cache.before_loop
    async def before_aliasCaching(self):
        await self.bot.wait_until_ready()
        
    @update_restrict_cache.before_loop
    async def before_restrictCaching(self):
        await self.bot.wait_until_ready()


        
    @commands.group(
        name='restrictcommand',
        aliases=['restrictcmd', 'rcmd', 'restrcmd', 'rc'],
        usage='administrator',
        description='Restrict a command to a certain channel or role',
        brief='channel or role, command',
        invoke_without_command=True,
        help='```Syntax: restrictcommand (object) (command)\nExample: restrictcommand @level20 avatar```'
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 10, commands.BucketType.guild)
    async def restrict_command(self, ctx, restriction: typing.Union[discord.Role, discord.TextChannel], *, command_name: str):
        restricted = ['disable', 'disablecommand', 'dcmd', 'ecmd', 'enablecommand', 'enable', 'restrictcommand', 'unrestrictcommand', 'antinuke admin', 'antinuke', 'nuke']
        if command_name in restricted:
            return await utils.send_error(ctx, f"You **can't** restrict that command.")

        command_final = self.bot.get_command(command_name)
        if not command_final:
            return await utils.send_error(ctx, f"The command `{command_name}` does not exist.")

        if ctx.guild.id in self.restrict_cache and command_final.name in self.restrict_cache[ctx.guild.id]:
            existing_restriction = self.restrict_cache[ctx.guild.id][command_final.name]
            if restriction.id in (existing_restriction.get('role_id'), existing_restriction.get('channel_id')):
                return await utils.send_error(ctx, f"**{command_final.name}** is already restricted to {restriction.mention}")

            await self.restrictcommand.update_one(
                {'guild_id': ctx.guild.id, 'command_name': command_final.name},
                {'$set': {'role_id' if isinstance(restriction, discord.Role) else 'channel': restriction.id}}
            )
        else:
            await self.restrictcommand.insert_one({
                'guild_id': ctx.guild.id,
                'command_name': command_final.name,
                'role_id' if isinstance(restriction, discord.Role) else 'channel': restriction.id
            })

        self.update_restrict_cache.restart()
        return await utils.send_blurple(ctx, f"Now restricting **{command_final.name}** to {restriction.mention}")

    @restrict_command.command(
        name='list',
        aliases=['view', 'all'],
        usage='administrator',
        description='View restricted commands',
        brief='command',
        help='```Syntax: restrictcommand list\nExample: restrictcommand list```'
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 10, commands.BucketType.guild)
    async def rc_list(self, ctx: Context):
        if ctx.guild.id not in self.restrict_cache or not self.restrict_cache[ctx.guild.id]:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **restricted commands** have been setup", color=discord.Color.dark_gray()))

        content = discord.Embed(title="Restricted Commands", color=discord.Color.dark_gray())
        content.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        rows = []

        for command_name, restriction in self.restrict_cache[ctx.guild.id].items():
            role_id = restriction.get("role_id")
            channel_id = restriction.get("channel_id")

            if role_id:
                restriction_type = f"<@&{role_id}>"
            elif channel_id:
                restriction_type = f"<#{channel_id}>"
            else:
                restriction_type = "N/A"

            rows.append(f"**{command_name}** to {restriction_type}")

        if not rows:
            return await utils.send_error(ctx, "No **restricted** commands found")

        content.description = "\n".join(rows)
        content.timestamp = ctx.message.created_at

        return await ctx.paginate(content)


    @commands.command(
        name='unrestrictcommand',
        aliases=['unrestrictcmd', 'unrcmd', 'unrestrcmd', 'urc'],
        usage='administrator',
        description='Unrestrict a command.',
        brief='channel or role, command',
        help='```Syntax: unrestrictcommand (object) (command)\nExample: unrestrictcommand @level20 avatar```'
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 10, commands.BucketType.guild)
    async def unrestrict_command(self, ctx, restriction: typing.Union[discord.Role, discord.TextChannel], *, command_name: str):
        
        if command_name == "all":
            await self.restrictcommand.delete_many({"guild_id": ctx.guild.id})
            self.update_restrict_cache.restart()
            return await utils.send_blurple(ctx, f"Cleared **all** restricted commands")
        
        if ctx.guild.id not in self.restrict_cache or command_name not in self.restrict_cache[ctx.guild.id]:
            return await utils.send_error(ctx, f"The command `{command_name}` is not restricted.")

        restricted = ['disable', 'disablecommand', 'dcmd', 'ecmd', 'enablecommand', 'enable', 'restrictcommand', 'unrestrictcommand', 'antinuke admin', 'antinuke', 'nuke']
        if command_name in restricted:
            return await utils.send_error(ctx, f"You **can't** unrestrict that command")

        command_final = self.bot.get_command(command_name)
        if not command_final:
            return await utils.send_error(ctx, f"The command `{command_name}` does not exist.")

        await self.restrictcommand.delete_one({'guild_id': ctx.guild.id, 'command_name': command_final.name})
        self.update_restrict_cache.restart()
        return await utils.send_blurple(ctx, f"**No longer** restricting **{command_final.name}**")

        
    @commands.group(name='alias', aliases=['als', 'aliasesmng'], description='Manage command aliases', brief='subcommand', usage='manage_server', help='```Syntax: alias (subcommand)\nExample: alias add shh timeout {0} 10m```')
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def alias(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.name)

    @alias.command(name='add', description='Add a new alias', aliases=['new'], usage='manage_server', brief='alias, command', help='```Syntax: alias add (alias) (command)\nExample: alias add shh timeout {0} 10m```')
    @commands.cooldown(2, 7, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def alias_add(self, ctx: commands.Context, alias: str, command: str, *, args: str = ""):
        counter_rt = await self.aliases.count_documents({"guild_id": ctx.guild.id})
        if counter_rt >= 5 and ctx.guild.id != 1182163748153196635:
            return await utils.send_error(ctx, "You can only setup **5 aliases**")

        exists = list(chain.from_iterable([c.aliases for c in self.bot.walk_commands()]))
        if alias in exists:
            return await utils.send_error(ctx, f"**{alias}** is already an **existing** alias")

        if not self.bot.get_command(command):
            return await utils.send_error(ctx, f"No **command** found with the name `{command}`")

        checker_existing = await self.aliases.find_one({"guild_id": ctx.guild.id, "alias": alias})
        if checker_existing:
            return await utils.send_error(ctx, f"An alias already exists with the name `{alias}`")

        alias_data = {"guild_id": ctx.guild.id, "alias": alias, "command": command, "arguments": args.split()}
        await self.aliases.insert_one(alias_data)
        await self.update_cache(ctx.guild.id) 

        return await utils.send_blurple(ctx, f"Added alias **{alias}** for **{command} {' '.join(args.split())}**")

    @alias.command(name='remove', description='Remove an alias', aliases=['delete'], usage='manage_server', brief='alias', help='```Syntax: alias remove (alias)\nExample: alias remove shh```')
    @commands.cooldown(2, 10, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def alias_remove(self, ctx, alias: str):
        if alias == 'all':
            await self.aliases.delete_many({"guild_id": ctx.guild.id})
            await self.update_cache(ctx.guild.id)
            return await utils.send_blurple(ctx, f"Deleted **all** aliases")
        checker_existing = await self.aliases.find_one({"guild_id": ctx.guild.id, "alias": alias})
        if not checker_existing:
            return await utils.send_error(ctx, f"No **existing** alias with the name **{alias}**")

        await self.aliases.delete_one({"guild_id": ctx.guild.id, "alias": alias})
        await self.update_cache(ctx.guild.id)

        return await utils.send_blurple(ctx, f"Removed alias **{alias}**")

    @alias.command(name='list', description='View your current aliases', usage='manage_server', aliases=['view', 'all'], help='```Syntax: alias list```')
    @commands.cooldown(2, 10, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def alias_list(self, ctx: commands.Context):
        if ctx.guild.id not in self.alias_cache:
            return await utils.send_error(ctx, f"No **command aliases** found")

        rows = [f"**{result['alias']}** executes `{result['command']} {' '.join(result.get('arguments', []))}`" for result in self.alias_cache[ctx.guild.id]]
        content = discord.Embed(title='Command Aliases', description="\n".join(rows) if rows else "No aliases found...")
        content.set_footer(text=f'{len(rows)} entries')
        content.set_author(name=ctx.author.display_name, icon_url=ctx.author.display_avatar.url)
        content.color = discord.Color.dark_gray()
        content.timestamp = ctx.message.created_at

        return await ctx.paginate(content)
    
async def setup(bot):
    await bot.add_cog(commandsmanager(bot))