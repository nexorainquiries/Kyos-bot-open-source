import textwrap
import pytz
from typing import Iterator, AsyncIterator, Any, Optional, Union, Callable, Iterable, AsyncIterable, List, Dict, Awaitable, Type, NamedTuple, Generator, TypeVar, Tuple
import random
from discord.ext import commands
import discord
import copy 
from helpers.ctxpaginator import Paginator
from _db_initiator import db
import unicodedata
from kyos_core import exceptions
import os 
import yarl
import io
import re
import aiohttp
import datetime
from PIL import Image
from kyos import bot
from io import BytesIO
import regex
import uuid
from discord.ext import tasks
import requests
import os 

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
            for p in z[1:]:
                if p.startswith('link:'):
                    p=p[len('link:') :]
                    url=p.replace(' ', '')
                    
            try:
                label = z[0] if z[0] else None
            except:
                pass
                

            view.add_item(
                discord.ui.Button(
                    style=discord.ButtonStyle.link, label=label, url=url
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

class ModLogs(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.ratelimit = []
    
    @tasks.loop(seconds=5)
    async def clearRLimit(self):
        self.ratelimit.clear()
    
    async def create_mod_log(self, guild: discord.Guild, action, moderator: Union[discord.Member, discord.User], target: Union[discord.Member, discord.User], reason, misc):
        if guild.id in self.ratelimit:
            return None
        duration = None
        case_id = None
        if misc:
            duration = misc.get("duration", 'N/A')
            case_id = misc.get("case_id", 'N/A')
        mod_log = discord.Embed(description=f"{target.mention} has been **{action}!** | **Case ID:** `{case_id}`", color=discord.Color.dark_gray())
        mod_log.add_field(name='Moderator', value=moderator.mention, inline=True)
        mod_log.add_field(name='Reason', value=reason[:30], inline=True)
        if duration: 
            mod_log.add_field(name='Duration', value=duration, inline=True)
        mod_log.set_thumbnail(url=guild.icon if guild.icon else None)
        
        mod_log.set_author(name=f"kyos moderation logs", url="https://discord.gg/kyos", icon_url=guild.me.avatar if guild.me else None)
        return mod_log   


def format_custom_message(template, ctx, member, reason):
    guild = ctx.guild
    user = member
    replacements = {
        '{user}': str(user),
        '{user.name}': user.name,
        '{user.mention}': user.mention,
        '{user.avatar}': user.avatar.url if user.avatar else '',
        '{user.discriminator}': user.discriminator,
        '{guild.name}': guild.name,
        '{guild.count}': str(guild.member_count),
        '{guild.icon}': guild.icon.url if guild.icon else '',
        '{guild.id}': str(guild.id),
        '{reason}': reason,
        '{moderator}': ctx.author.display_name,
        '{moderator.avatar}': ctx.author.avatar.url if ctx.author.avatar else '',
        '{moderator.name}': ctx.author.display_name,
        '{moderator.id}': str(ctx.author.id)
    }
    
    for key, value in replacements.items():
        template = template.replace(key, value)
    
    return template

def create_warn_embed(ctx, member, reason):
    warn_embed = discord.Embed(
        title='⚠️ You\'ve been warned',
        description=f'You have received a warning due to the reason: **{reason}**',
        color=discord.Color.dark_gray()
    )
    warn_embed.timestamp = ctx.message.created_at
    warn_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)
    
    view = discord.ui.View()
    if isinstance(member, discord.Member) and member.guild:
        name = textwrap.shorten(f'{member.guild.name}', width=55, placeholder='...')
        view.add_item(discord.ui.Button(label=f"Sent from: {name}", disabled=True, style=discord.ButtonStyle.blurple))
        view.disabled = True

    return warn_embed, view

async def send_warn_message(member, embed, view, custom_message=None):
    try:
        if custom_message:
            message_content = await to_object(custom_message)
            await member.send(**message_content)
        else:
            await member.send(embed=embed, view=view)
    except Exception as e:
        print(e)
        return f" // couldn't DM **{member.name}**"
    return ""

def create_ban_embed(ctx, member, reason):
    warn_embed = discord.Embed(
        description=f'You\'ve been banned from due to the reason: {reason}',
        color=discord.Color.dark_gray()
    )
    warn_embed.timestamp = ctx.message.created_at
    warn_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)
    
    view = discord.ui.View()
    if isinstance(member, discord.Member) and member.guild:
        name = textwrap.shorten(f'{member.guild.name}', width=55, placeholder='...')
        view.add_item(discord.ui.Button(label=f"Sent from: {name}", disabled=True, style=discord.ButtonStyle.blurple))
        view.disabled = True

    return warn_embed, view

async def send_ban_message(member, embed, view, custom_message=None):
    try:
        if custom_message:
            message_content = await to_object(custom_message)
            await member.send(**message_content)
        else:
            await member.send(embed=embed, view=view)
    except Exception as e:
        print(e)
        return f" // couldn't DM **{member.name}**"
    return ""

async def send_ban_message_response(ctx, member, embed, view=None, custom_message=None):
    try:
        if custom_message:
            message_content = await to_object(custom_message)
            await ctx.send(**message_content)
        else:
            await ctx.send(embed=embed, view=view if view else None)
    except Exception as e:
        print(e)

def create_banmsg_embed(ctx, member, reason):
    warn_embed = discord.Embed(
        description=f'<:check:1340315223055269909> {ctx.author.mention}: **{member.name}** has been **banned** from the server.',
        color=discord.Color.green()
    )
    warn_embed.timestamp = ctx.message.created_at
    warn_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)
    
    view = discord.ui.View()
    if hasattr(member, 'guild'):
        name = textwrap.shorten(f'{member.guild.name}', width=55, placeholder='...')
        view.add_item(discord.ui.Button(label=f"Sent from: {name}", disabled=True, style=discord.ButtonStyle.blurple))
        view.disabled = True

    return warn_embed, view

async def send_hardban_message(ctx, member, embed, view=None, custom_message=None):
    try:
        if custom_message:
            message_content = await to_object(custom_message)
            await ctx.send(**message_content)
        else:
            await ctx.send(embed=embed, view=view if view else None)
    except Exception as e:
        print(e)

def create_hardban_embed(ctx, member, reason):
    warn_embed = discord.Embed(description=f":thumbsup:", color=discord.Color.green())
    
    view = discord.ui.View()

    return warn_embed, view

async def send_kick_message(member, embed, view, custom_message=None):
    try:
        if custom_message:
            message_content = await to_object(custom_message)
            await member.send(**message_content)
        else:
            await member.send(embed=embed, view=view)
    except Exception as e:
        print(e)
        return f" // couldn't DM **{member.name}**"
    return ""

async def send_kick_message_custom(ctx, member, embed, view=None, custom_message=None):
    try:
        if custom_message:
            message_content = await to_object(custom_message)
            await ctx.send(**message_content)
        else:
            await ctx.send(embed=embed, view=view if view else None)
    except Exception as e:
        print(e)
        
async def send_kick_message_response(ctx, member, embed, view=None, custom_message=None):
    try:
        if custom_message:
            message_content = await to_object(custom_message)
            await ctx.send(**message_content)
        else:
            await ctx.send(embed=embed, view=view if view else None)
    except Exception as e:
        print(e)


def create_kickmsg_embed(ctx, member, reason):
    warn_embed = discord.Embed(
        description=f'You\'ve been kicked from due to the reason: {reason}',
        color=discord.Color.green()
    )
    warn_embed.timestamp = ctx.message.created_at
    warn_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)
    
    view = discord.ui.View()
    if hasattr(member, 'guild'):
        name = textwrap.shorten(f'{member.guild.name}', width=55, placeholder='...')
        view.add_item(discord.ui.Button(label=f"Sent from: {name}", disabled=True, style=discord.ButtonStyle.blurple))
        view.disabled = True

    return warn_embed, view

def create_kickresp_embed(ctx, member, reason):
    warn_embed = discord.Embed(
        description=f'<:check:1340315223055269909> {ctx.author.mention}: **{member.name}** has been **kicked** from the server.',
        color=discord.Color.green()
    )
    warn_embed.timestamp = ctx.message.created_at
    warn_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)
    
    view = discord.ui.View()
    # if hasattr(member, 'guild'):
    #     name = textwrap.shorten(f'{member.guild.name}', width=55, placeholder='...')
    #     view.add_item(discord.ui.Button(label=f"Sent from: {name}", disabled=True, style=discord.ButtonStyle.blurple))
    #     view.disabled = True

    return warn_embed, view