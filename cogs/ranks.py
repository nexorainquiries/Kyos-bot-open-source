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
import kyos_core.utils as utils

from funcs import *

def shorten(value: str, length: int = 20) -> str:
    return value[:length - 2] + ".." if len(value) > length else value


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

class Ranks(commands.Cog):
    def __init__(self, bot):
        self.bot = bot 
        self.dbb = db['ranks']
        self.guilds = db['guilds']
        
    async def compile_custom_message(self, ctx: Context, child_role: discord.Role, target, params: str) -> str:
        if '{user}' in params:
            params=params.replace('{user}', ctx.author)
        if '{user.mention}' in params:
            params=params.replace('{user.mention}', ctx.author.mention)
        if '{user.name}' in params:
            params=params.replace('{user.name}', ctx.author.name)
        if '{user.avatar}' in params:
            params=params.replace('{user.avatar}', ctx.author.display_avatar.url)
        if '{user.joined_at}' in params:
            params=params.replace('{user.joined_at}', discord.utils.format_dt(ctx.author.joined_at, style='R'))
        if '{user.created_at}' in params:
            params=params.replace('{user.created_at}', discord.utils.format_dt(ctx.author.created_at, style='R'))
        if '{user.discriminator}' in params:
            params=params.replace('{user.discriminator}', ctx.author.discriminator)
        if '{guild.name}' in params:
            params=params.replace('{guild.name}', ctx.author.guild.name)
        if '{guild.count}' in params:
            params=params.replace('{guild.count}', str(ctx.author.guild.member_count))
        if '{guild.count.format}' in params:
            params=params.replace('{guild.count.format}', len(ctx.author.guild.members))
        if '{guild.id}' in params:
            params=params.replace('{guild.id}', ctx.author.guild.id)
        if '{guild.created_at}' in params:
            params=params.replace('{guild.created_at}', discord.utils.format_dt(ctx.author.guild.created_at, style='R'))
        if '{guild.boost_count}' in params:
            params=params.replace('{guild.boost_count}', str(ctx.author.guild.premium_subscription_count))
        if '{guild.booster_count}' in params:
            params=params.replace('{guild.booster_count}', str(len(ctx.author.guild.premium_subscribers)))
        if '{guild.boost_count.format}' in params:
            params=params.replace('{guild.boost_count.format}', str(len(ctx.author.guild.premium_subscriber_count)))
        if '{guild.booster_count.format}' in params:
            params=params.replace('{guild.booster_count.format}', str(len(ctx.author.guild.premium_subscriber_count)))
        if '{guild.boost_tier}' in params:
            params=params.replace('{guild.boost_tier}', str(ctx.author.guild.premium_tier))
        if '{guild.icon}' in params:
            if ctx.author.guild.icon:
                params=params.replace('{guild.icon}', ctx.author.guild.icon.url)
            else:
                params=params.replace('{guild.icon}', '')
        if '{child}' in params:
            params=params.replace('{child}', child_role.mention)
        if '{child.name}' in params:
            params=params.replace('{child.name}', child_role.name)
        if '{child.id}' in params:
            params=params.replace('{child.id}', str(child_role.id))
        if '{child.color}' in params:
            params=params.replace('{child.color}', str(child_role.color))
        if '{child.mention}' in params:
            params=params.replace('{child.mention}', child_role.mention)
        if '{target}' in params:
            params=params.replace('{target}', target.mention)
        if '{target.name}' in params:
            params=params.replace('{target.name}', target.name)
        if '{target.id}' in params:
            params=params.replace('{target.id}', str(target.id))
        if '{target.mention}' in params:
            params=params.replace('{target.mention}', target.mention)
        return params
        
    
    async def check_existing(self, ctx: Context, parent: discord.Role, child: discord.Role) -> bool:
        return await self.dbb.find_one({
            "guild_id": ctx.guild.id,
            "parent": parent.id,
            "children": {"$in": [child.id]}
        }) is not None

    def is_premium(self, guild_id: int) -> bool:
        return guild_id in self.bot.prem_cache.get('premium_guilds', set())

    async def get_total_links(self, guild_id: int) -> int:
        count = 0
        async for doc in self.dbb.find({"guild_id": guild_id}):
            count += len(doc.get("children", []))
        return count

    @commands.hybrid_group(name="ranks", aliases=["ranking"], invoke_without_command=True,
                    description="Configure your server's ranking system.",
                    usage="None", brief="subcommand",
                    help="```Syntax: ranks (subcommand)\nExample: ranks grant @kk.apo @Moderator```")
    @commands.guild_only()
    async def ranks(self, ctx: Context):
        await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)

    @ranks.command(name="add", aliases=["new", "cr", "create"],
                   description="Create a new rank link",
                   usage="manage_role, manage_guild", brief="parent role, child role", help='```Syntax: ranks add (parent) (child)\nExample: ranks add @Administrator @Moderator```')
    @commands.has_permissions(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 5, commands.BucketType.guild)
    async def rank_add(self, ctx: Context, parent: discord.Role, child: discord.Role):
        if parent.id == child.id:
            return await utils.send_issue(ctx, "Your **rank link** roles **cannot** be the same")

        if parent.position >= ctx.guild.me.top_role.position or child.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, "I cannot manage one or both of these roles due to hierarchy.")

        if await utils.an_dangerous_role(child): 
            return await utils.send_issue(ctx, f"Your **rank link** role `{child.name}` has **elevated permissions** and cannot be used")

        if await self.check_existing(ctx, parent, child):
            return await utils.send_issue(ctx, f"{parent.mention} → {child.mention} is already a **linked** rank")

        premium = self.is_premium(ctx.guild.id)
        limit = 10 if premium else 2
        current_links = await self.get_total_links(ctx.guild.id)

        if current_links >= limit:
            premium_msg = " Get **premium** for up to 10 links." if not premium else ""
            return await utils.send_issue(ctx, f"You have reached the maximum of **{limit}** rank links.{premium_msg}")

        await self.dbb.update_one(
            {"guild_id": ctx.guild.id, "parent": parent.id},
            {"$addToSet": {"children": child.id}},
            upsert=True
        )

        note = "\n> Consider purchasing [premium](https://docs.kyosbot.xyz/premium) for **additional perks**" if not premium else ""
        return await utils.send_blurple(ctx, f"Added new **rank link**{note}")

    @ranks.command(name="configuration", aliases=["config", "cfg", "ls","list"], description="View the current rank link configuration",
                   usage="manage_role, manage_guild", brief="none", help='```Syntax: ranks configuration```')
    @commands.has_permissions(manage_roles=True, manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def rank_config(self, ctx: Context):
        rank_links = await self.dbb.find({"guild_id": ctx.guild.id}).to_list(None)
        premium = self.is_premium(ctx.guild.id)

        if not rank_links:
            return await utils.send_issue(ctx, "No **rank links** found in this server.")

        rows = []
        total_links = 0

        for entry in rank_links:
            parent = ctx.guild.get_role(entry["parent"])
            if not parent:
                continue

            children = [ctx.guild.get_role(cid) for cid in entry.get("children", []) if ctx.guild.get_role(cid)]
            if not children:
                continue

            total_links += 1
            child_mentions = ", ".join(role.mention for role in children)
            rows.append(f"`{total_links}` **{parent.mention}** → {child_mentions}")

        if not rows:
            return await utils.send_issue(ctx, "No valid **rank links** found (some roles may have been deleted?)")

        embed = discord.Embed(
            title=f"Rank Links in {ctx.guild.name}",
            description="\n".join(rows),
            color=discord.Color.green() if premium else discord.Color.red()
        )
        embed.set_footer(text=f"Premium: {'✅' if premium else '❌'} | Links Used: {total_links}/{10 if premium else 2}")
        embed.set_author(name=ctx.author.name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)

        await ctx.paginate(embed, display_entries=False, of_text="ranks")

    @ranks.command(name="remove", aliases=["delete", "del", "rem"],
                   description="Remove a rank link or all links for a parent",
                   usage="manage_role, manage_guild",
                   brief="parent role, child role | 'all'", help='```Syntax: ranks remove (parent) (child)\nExample: ranks remove @Administrator @Moderator```')
    @commands.has_permissions(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 5, commands.BucketType.guild)
    async def rank_remove(self, ctx: Context, parent: discord.Role, child: discord.Role):
        if isinstance(child, discord.Role):
            if parent.id == child.id:
                return await utils.send_issue(ctx, "Parent and child roles **cannot** be the same.")

            result = await self.dbb.update_one(
                {"guild_id": ctx.guild.id, "parent": parent.id},
                {"$pull": {"children": child.id}}
            )

            if result.matched_count == 0 or result.modified_count == 0:
                return await utils.send_issue(ctx, f"{parent.mention} → {child.mention} is not currently a **linked** rank")

            updated_doc = await self.dbb.find_one({"guild_id": ctx.guild.id, "parent": parent.id})
            if not updated_doc.get("children"):
                await self.dbb.delete_one({"guild_id": ctx.guild.id, "parent": parent.id})
                return await utils.send_blurple(ctx, f"Removed **rank link** for {parent.mention} → {child.mention}. Parent role has no more links and was removed.")

            return await utils.send_blurple(ctx, f"Removed **rank link** for {parent.mention} → {child.mention}")

        return await utils.send_issue(ctx, f"Invalid argument `{child}`. Use a **role mention/ID** or the keyword `all`.")

    @ranks.command(name="removeall", aliases=["deleteall"],
                     description="Remove all rank links for a parent role",
                     usage="manage_role, manage_guild", brief="parent role", help='```Syntax: ranks removeall (parent)\nExample: ranks removeall @Administrator```')
    @commands.has_permissions(manage_roles=True, manage_guild=True)
    @commands.cooldown(2, 7, commands.BucketType.guild)
    async def rank_remove_all(self, ctx: Context, parent: discord.Role):
        result = await self.dbb.delete_one({"guild_id": ctx.guild.id, "parent": parent.id})
        if result.deleted_count == 0:
            return await utils.send_issue(ctx, f"No **rank links** found for {parent.mention}")

        return await utils.send_blurple(ctx, f"Removed all **rank links** for {parent.mention}")
    
    async def has_perms_to_grant(self, ctx: Context, target_role: discord.Role) -> bool:
        if ctx.author.guild_permissions.administrator:
            return True

        async for link in self.dbb.find({"guild_id": ctx.guild.id, "children": target_role.id}):
            if link.get("parent") in [role.id for role in ctx.author.roles]:
                if ctx.guild.get_role(link["parent"]) and ctx.guild.me.top_role > target_role:
                    return True
        return False

    @ranks.command(name="grant", aliases=["promote"],
                   description="Grant a linked rank to a user",
                   usage="Parent role or Administrator", brief="user, role", help='```Syntax: ranks grant (member) (role)\nExample: ranks grant @kk.apo @Moderator```')
    @commands.cooldown(1, 5, commands.BucketType.member)
    @commands.bot_has_permissions(manage_roles=True)
    async def rank_grant(self, ctx: Context, member: discord.Member, role: discord.Role):
        if role in member.roles:
            return await utils.send_issue(ctx, f"**{member.name}** already has the `{role.name}` role")
        
        if role == ctx.guild.premium_subscriber_role:
            return await utils.send_issue(ctx, "I cannot manage a **booster role**!")
        if not await self.has_perms_to_grant(ctx, role):
            config = await self.dbb.find_one({"guild_id": ctx.guild.id, "children": role.id})
            if not config:
                return await utils.send_issue(ctx, f"`{role.name}` is not a **valid rank link**")
            if not ctx.guild.me.top_role > role:
                return await utils.send_issue(ctx, f"Hierarchy issue - {role.mention} is higher than or equal to my highest role.")

            return await utils.send_issue(ctx, f"You're **missing** a required **parent role**")

        
        if ctx.guild.id in self.bot.prem_cache['premium_guilds']:
            config = await self.guilds.find_one({"guild_id": ctx.guild.id})
            
            if config:
                message = config.get("promote_message", "{embed}$v{description: <:check:1340315223055269909> {user.mention}: Granted {child.mention} to {target.mention}}") 
                message = await self.compile_custom_message(ctx, role, member, message)
                await member.add_roles(role, reason=f"granted by {ctx.author} via ranks command")
                return await ctx.send(**await to_object(message))
            else:
                pass
        
        if ctx.guild.id not in self.bot.prem_cache['premium_guilds'] and ctx.author.top_role <= role:
            return await utils.send_error(ctx, f"You cannot **manage** that role ({role.mention}). **[Premium](https://docs.kyosbot.xyz/premium) servers** can optionally bypass hierarchy for the **ranking system!**")
            

        await member.add_roles(role, reason=f"granted by {ctx.author} via ranks command")
        return await utils.send_blurple(ctx, f"Granted **{role.mention}** to {member.mention}")

    @ranks.command(name="revoke", aliases=["demote"],
                   description="Remove a linked rank from a user",
                   usage="Parent role or Administrator", brief="user, role",  help='```Syntax: ranks revoke (member) (role)\nExample: ranks revoke @kk.apo @Moderator```')
    @commands.cooldown(1, 5, commands.BucketType.member)
    @commands.bot_has_permissions(manage_roles=True)
    async def rank_revoke(self, ctx: Context, member: discord.Member, role: discord.Role):
        if role not in member.roles:
            return await utils.send_issue(ctx, f"**{member.name}** doesn't have the `{role.name}` role")

        if not await self.has_perms_to_grant(ctx, role):
            config = await self.dbb.find_one({"guild_id": ctx.guild.id, "children": role.id})
            if not config:
                return await utils.send_issue(ctx, f"`{role.name}` is not a **valid rank link**")
            if not ctx.guild.me.top_role > role:
                return await utils.send_issue(ctx, f"Hierarchy issue - {role.mention} is higher than or equal to my highest role.")
            return await utils.send_issue(ctx, f"You're **missing** a required **parent role**")

        if ctx.guild.id in self.bot.prem_cache['premium_guilds']:
            config = await self.guilds.find_one({"guild_id": ctx.guild.id})
            if config:
                message = config.get("demote_message", "{embed}$v{description: <:check:1340315223055269909> {user.mention}: Revoked {child.mention} from {target.mention}}") 
                message = await self.compile_custom_message(ctx, role, member, message)
                await member.remove_roles(role, reason=f"revoked by {ctx.author} via ranks command")
                return await ctx.send(**await to_object(message))
            else:
                pass
        
        if ctx.guild.id not in self.bot.prem_cache['premium_guilds'] and ctx.author.top_role <= role:
            return await utils.send_error(ctx, f"You cannot **manage** that role ({role.mention}). **[Premium](https://docs.kyosbot.xyz/premium) servers** can optionally bypass hierarchy for the **ranking system!**")

        await member.add_roles(role, reason=f"revoked by {ctx.author} via ranks command")
        return await utils.send_blurple(ctx, f"Revoked **{role.mention}** from {member.mention}")

    @ranks.command(name="view", aliases=["show"], description="View specific rank links for a parent", brief='parent role', help='```Syntax: ranks view (parent)\nExample: ranks view @Administrator```')
    @commands.guild_only()
    @commands.cooldown(2, 7, commands.BucketType.user)
    async def rank_view(self, ctx: Context, parent: discord.Role):
        doc = await self.dbb.find_one({"guild_id": ctx.guild.id, "parent": parent.id})
        if not doc:
            return await utils.send_issue(ctx, f"No **rank links** found for the parent role {parent.mention}.")

        children = [ctx.guild.get_role(cid) for cid in doc.get("children", []) if ctx.guild.get_role(cid)]
        if not children:
            return await utils.send_issue(ctx, f"No valid **rank links** found for the parent role {parent.mention}.")

        child_mentions = ", ".join(role.mention for role in children)
        return await ctx.send(embed=discord.Embed(description=f":information_source: {ctx.author.mention}: List of **child roles** for `{parent.name}`:\n> {child_mentions}", color=discord.Color.blue()))
    
    @ranks.command(name="promotemessage", description="Set the custom promote message", usage="manage_guild", brief="message", help='```Syntax: ranks promotemessage (embed code)```')
    @commands.cooldown(2, 7, commands.BucketType.guild)
    @commands.has_permissions(manage_guild=True)
    @utils.server_premium()
    async def rank_promotemessage(self, ctx: Context, *, message: str):
        if len(message) > 200:
            return await utils.send_issue(ctx, f"The message is too long - maximum length is **200 characters** (`{len(message)}/200`).")

        await self.guilds.update_one({"guild_id": ctx.guild.id}, {"$set": {"promote_message": message}}, upsert=True)
        return await utils.send_blurple(ctx, f"**Promote message** set to:\n```{message}```")
        
    @ranks.command(name="demotemessage", description="Set the custom demote message", usage="manage_guild", brief="message",help='```Syntax: ranks demotemessage (embed code)```') 
    @commands.has_permissions(manage_guild=True)  
    @commands.cooldown(2, 7, commands.BucketType.guild)
    @utils.server_premium()
    async def rank_demotemessage(self, ctx: Context, *, message: str):
        if len(message) > 200:
            return await utils.send_issue(ctx, f"The message is too long - maximum length is **200 characters** (`{len(message)}/200`).")

        await self.guilds.update_one({"guild_id": ctx.guild.id}, {"$set": {"demote_message": message}}, upsert=True)
        return await utils.send_blurple(ctx, f"**Demote message** set to:\n```{message}```")
    
    @ranks.command(name='ignorehierarchy', description="Ignore hierarchy for ranks", usage="manage_guild", brief="enable/disable", help='```Syntax: ranks ignorehierarchy (enable/disable)```')
    @commands.has_permissions(manage_guild=True)
    @commands.cooldown(2, 7, commands.BucketType.guild)
    async def rank_ignore_hierarchy(self, ctx: Context, *, status: str):
        if status.lower() not in ['enable', 'disable']:
            return await utils.send_issue(ctx, "Please specify either `enable` or `disable`.")

        status = status.lower() == 'enable'
        await self.guilds.update_one({"guild_id": ctx.guild.id}, {"$set": {"ignore_hierarchy": status}}, upsert=True)
        return await utils.send_blurple(ctx, f"**{'Enabled' if status else 'Disabled'}** hierarchy check for rank **granting/revoking**")
    
async def setup(bot):
    await bot.add_cog(Ranks(bot))
