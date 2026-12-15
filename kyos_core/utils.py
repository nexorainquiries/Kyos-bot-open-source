import orjson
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
import re
import aiohttp
import datetime
from PIL import Image
from kyos import bot
from io import BytesIO
import yarl
import io
import regex
import uuid
import requests
import builtins
import textwrap
topgg_token = os.getenv("TOPGG")
prem_db = db['premium']
prem_server_db = db['premium_servers']
from discord.ext import tasks
an_s = db['antinukeServers']
from json import dumps, loads
PROXY = None
import aiohttp


    
async def send_command_help2(ctx, *, command):
    try:
        commandd = builtins.bot.get_command(str(command))
        
        if not commandd:
            return await send_error(ctx, f"Invalid **command** usage: `{command}` not found.")

        prefix = ctx.prefix
        if isinstance(prefix, list):
            prefix = prefix[0] 

        embed = discord.Embed(title=f"Command: {commandd}", color=discord.Color.dark_gray())
        embed.description = commandd.description or 'No description provided.'

        if commandd.help:
            replaced_help = commandd.help.replace(commandd.qualified_name, f"{prefix}{commandd.qualified_name}")
            usage = f"{replaced_help.strip() if replaced_help.strip().startswith('```') else '```' + replaced_help.strip() + '```'}"
            embed.add_field(name="Usage", value=usage, inline=False)
        else:
            embed.add_field(name="Usage", value="```No command usage provided.```", inline=False)

        embed.set_author(
            name='kyos help',
            url='https://discord.gg/kyos',
            icon_url="https://cdn.discordapp.com/avatars/1065596802235109426/bc74eff2f1077bd22a1182ebc36d36ea.png?size=1024"
        )

        await ctx.send(embed=embed)
    except Exception as e:
        print(f"Error occurred in `send_command_help`: {e}")
        return await send_error(ctx, "An error occurred while fetching the command information.")


def an_admin(): 
   async def predicate(ctx: commands.Context): 
    dataa = builtins.bot.an_penalty.get(ctx.guild.id)
    dd = dataa.get("admins", [])
    if ctx.author.id == ctx.guild.owner_id or ctx.author.id in dd:
        return True
    await send_issue(ctx, f"Only **antinuke admins** may use this command.")
    return False   
   return commands.check(predicate) 

async def lastfm_replacements(self, username, params, userrr):
    data = await api_req(self, params={"user": username, "method": "user.getrecenttracks"}, ignore_errors=True)
    if data is None:
        return None
    
    track = data['recenttracks']['track'][0]['name'] if data['recenttracks']['track'][0]['name'] else 'N/A'
    url = data['recenttracks']['track'][0]['url'] if data['recenttracks']['track'][0]['url'] else 'N/A'
    album = data['recenttracks']['track'][0]['album']['#text'] if data['recenttracks']['track'][0]['album']['#text'] else 'None'
    img = data['recenttracks']['track'][0]['image'][-1]['#text'] if data['recenttracks']['track'][0]['image'][-1]['#text'] else 'N/A'
    artist = data['recenttracks']['track'][0]['artist']['#text'] if data['recenttracks']['track'][0]['artist']['#text'] else 'N/A'

    albumdata = await api_req(self, params={"user": username, "method": "album.getinfo", "artist": artist, "album": album}, ignore_errors=True)
    if albumdata is None:
        return None
    albumurl = albumdata['album']['url'] if albumdata['album']['url'] else 'None'
    try:
        albumcount = int(albumdata["album"]["userplaycount"])
    except (KeyError, TypeError):
        albumcount = 0

    trackdata = await api_req(self, params={"user": username, "method": "track.getinfo", "artist": artist, "track": track}, ignore_errors=True)
    if trackdata is None:
        return None
    try:
        count = int(trackdata['track']['userplaycount'])
    except (KeyError, TypeError):
        count = 0
        
    params = params.replace('{track.name}', f'{track}').replace('{artist.url}', f'https://last.fm/music/{artist.replace(' ', '+')}').replace('{artist.name}', f'{artist}').replace('{artist}', f'{artist}').replace('{track.playcount}', f"{count}").replace('{album.playcount}', f'{albumcount}').replace('{album.name}', f'{album}').replace('{track.image}', f'{img}').replace('{track.url}', f'{url}').replace('{album.url}', f'{albumurl}').replace('{album.cover}', f'{img}').replace('{user.name}', f'{userrr.name}').replace('{user.avatar}', f'{userrr.avatar if userrr.avatar else None}').replace('{user.id}', f'{userrr.id}')
    return params

def get_parts(params):
    params = params.replace("{embed}", "")
    return [p[1:][:-1] for p in params.split("$v")]

def guild_perms(**perms: bool) -> Any:
    async def predicate(ctx: commands.Context):
        required_perms = {perm_name.lower().replace('_', ' ') for perm_name, is_required in perms.items() if is_required}
        fakeperms_db = db['fakeperms']
        author_permissions = {perm[0].replace('_', ' ') for perm in ctx.author.guild_permissions if perm[1]}

        if not any(p in author_permissions for p in required_perms):
            roles = [role.id for role in ctx.author.roles]
            guild_id = ctx.guild.id
            user_id = ctx.author.id
            
            user_check = await fakeperms_db.find_one({"guild_id": guild_id, 'object': user_id})
            if user_check and ("administrator" in user_check.get('fakeperms', []) or any(p in user_check.get('fakeperms', []) for p in required_perms)):
                return True
            role_check = await fakeperms_db.find_one({"guild_id": guild_id, 'object': {"$in": roles}})
            if role_check and ("administrator" in role_check.get('fakeperms', []) or any(p in role_check.get('fakeperms', []) for p in required_perms)):
                return True
            raise commands.MissingPermissions(list(required_perms))

        return True

    return commands.check(predicate)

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
        embed.timestamp=datetime.now(__import__('pytz').timezone('America/New_York'))

    return {"content": content, "embed": embed, "files": files, "view": view}

def format_custom_message(template, ctx, member, reason):
    guild = ctx.guild
    user = member
    replacements = {
        '{user}': str(user),
        '{user.name}': user.name,
        '{user.mention}': user.mention,
        '{user.avatar}': user.avatar.url,
        '{user.joined_at}': f'<t:{int(user.joined_at.timestamp())}:R>',
        '{user.discriminator}': user.discriminator,
        '{guild.name}': guild.name,
        '{guild.count}': str(guild.member_count),
        '{guild.icon}': guild.icon.url if guild.icon else '',
        '{guild.id}': str(guild.id),
        '{reason}': reason,
        '{moderator}': ctx.author.name,
        '{moderator.avatar}': ctx.author.avatar.url if ctx.author.avatar else ''
    }
    
    for key, value in replacements.items():
        template = template.replace(key, value)
    
    return template

def create_warn_embed(self, ctx, member, reason):
    warn_embed = discord.Embed(
        title='⚠️ You\'ve been warned',
        description=f'You have received a warning due to the reason: **{reason}**',
        color=discord.Color.dark_gray()
    )
    warn_embed.timestamp = ctx.message.created_at
    warn_embed.set_author(name=ctx.author.name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)
    
    view = discord.ui.View()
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


async def is_server_premium(ctx):
    global prem_server_db 
    fnd = await prem_server_db.find_one({"guild_id": ctx.guild.id})
    if fnd is None:
        await send_issue(ctx, f"This server must be **[premium](https://kyosbot.xyz/premium)** to use this command. View **__[this page](https://docs.kyosbot.xyz/premium)__** to learn more about how you can gain access.")
        return False
    return True

async def is_server_premium2(ctx):
    global prem_server_db 
    fnd = await prem_server_db.find_one({"guild_id": ctx.guild.id})
    if fnd is None:
        return False
    return True

def server_premium():
    return commands.check(lambda ctx: is_server_premium(ctx))

async def has_voted(ctx):
    user_id = ctx.author.id
    global prem_server_db 
    fnd = await prem_server_db.find_one({"guild_id": ctx.guild.id})
    url = f"https://top.gg/api/bots/1065596802235109426/check?userId={user_id}"
    headers = {
        "Authorization": f"{topgg_token}"
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            jsosn = await response.json()
    if jsosn and jsosn.get('voted', 0) >= 1 or fnd is not None:
        return True
    await send_issue(ctx, f"Please **[vote](https://top.gg/bot/1065596802235109426/vote)** to use this command. It's free and supports kyos **alot!**")
    return False

async def has_voted2(ctx):
    user_id = ctx.author.id
    global prem_server_db 
    url = f"https://top.gg/api/bots/1065596802235109426/check?userId={user_id}"
    headers = {
        "Authorization": f"{topgg_token}"
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            jsosn = await response.json()
    if jsosn and jsosn['voted'] >= 1:
        return True
    await send_issue(ctx, f"Please **[vote](https://top.gg/bot/1065596802235109426/vote)** to use this command. It's free and supports kyos **alot!**")
    return False

def check_voted():
    return commands.check(lambda ctx: has_voted(ctx))


def check_voted2():
    return commands.check(lambda ctx: has_voted2(ctx))

def server_owner(): 
   async def predicate(ctx: commands.Context): 
    if ctx.author.id != ctx.guild.owner_id: 
      await send_error(ctx, f"This command may only be used by the **server owner.**") 
      return False 
    return True   
   return commands.check(predicate)

userhistory_db = db['userhistory']


def dangerous_role(role: discord.Role):
    if any([
        role.permissions.ban_members,
        role.permissions.kick_members,
        role.permissions.manage_channels,
        role.permissions.manage_roles,
        role.permissions.manage_guild,
        role.permissions.manage_webhooks,
        role.permissions.manage_events
    ]):
        return True
    return False

async def an_dangerous_role(role: discord.Role):
    fakeperms_db = db['fakeperms']
    role_check = await fakeperms_db.find_one({"guild_id": role.guild.id, 'object': role.id})
    if any([
        role.permissions.ban_members,
        role.permissions.kick_members,
        role.permissions.manage_channels,
        role.permissions.manage_roles,
        role.permissions.manage_guild,
        role.permissions.manage_webhooks,
        role.permissions.manage_events
    ]) or role_check is not None:
        return True
    return False

async def is_premium(ctx):
    global prem_db
    user_id = ctx.author.id

    fnd = await prem_db.find_one()

    voted = False
    url = f"https://top.gg/api/bots/1065596802235109426/check?userId={user_id}"
    headers = {
        "Authorization": f"{topgg_token}"
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                voted = data.get("voted", 0) == 1

    is_in_db = fnd and (
        user_id in fnd.get('premium_tier_3', []) or
        user_id in fnd.get('premium_tier_2', []) or
        user_id in fnd.get('premium_tier_1', [])
    )

    if not voted and not is_in_db:
        await send_issue(ctx, "You need **[premium perks](https://kyosbot.xyz/premium)** to use this command - or, you alternatively you can **[vote](https://top.gg/bot/1065596802235109426/vote)!**")
        return False

    return True



def premium_only():
    return commands.check(lambda ctx: is_premium(ctx))


def generate_unique_case_id(guild_id):
    while True:
        case_id = f"#{uuid.uuid4().hex[:6]}"
        return case_id

async def async_dl(url: str, headers: Optional[dict] = None, params: Optional[dict] = None, proxy: bool = False, ssl: Optional[bool] = False) -> bytes:

    total_size = 0
    data = b''

    async with aiohttp.ClientSession(headers=headers, json_serialize=orjson.dumps) as session:
        async with session.get(url, params=params, proxy=(PROXY if proxy else None), ssl=ssl) as response:
            while True:
                chunk = await response.content.read(4*1024)
                data += chunk
                total_size += len(chunk)

                if not chunk:
                    break

                if total_size > 500_000_000:
                    return None

    return data

async def async_read(url: str, headers: Optional[dict] = None, params: Optional[dict] = None, proxy: bool = False, ssl: Optional[bool] = False) -> bytes:
    return await async_dl(url, headers, params, proxy, ssl)

async def file(url: str, filename: str = 'unknown.png'):
    return discord.File(BytesIO(await async_read(url)), filename=filename)

if hasattr(discord, "ui"):

    class BaseView(discord.ui.View):
        def disable_all(self) -> None:
            for button in self.children:
                if isinstance(button, discord.ui.Button):
                    button.disabled = True

        async def on_timeout(self) -> None:
            return self.stop()

userjail_db = db['userJail']

def get_parts(string):
    '''
    Splits the sections of the embed command
    '''
    for i, char in enumerate(string):
        if char == "(":
            ret = ""
            while char != ")":
                i += 1
                char = string[i]
                ret += char
            yield ret.rstrip(')')

async def is_jailed(guild: discord.Guild, member: discord.Member):
    check = await userjail_db.find_one({"guild_id": guild.id, "user_id": member.id})
    if check:
        return True
    else:
        return False

def parse_field(string):
    '''
    Recursive function to get all the key val
    pairs in each section of the parsed embed command
    '''
    ret = {}

    parts = string.split(':')
    key = parts[0].strip().lower()
    val = ':'.join(parts[1:]).strip()

    ret[key] = val

    if '&&' in string:
        string = string.split('&&')
        for part in string:
            ret.update(parse_field(part))
    # print(ret)
    return ret

async def to_embed(ctx, params):
    '''Actually formats the parsed parameters into an Embed'''
    em = discord.Embed()

    if not params.count('('):
        if not params.count(')'):
            em.description = params

    for field in get_parts(params):
        data = parse_field(field)

        color = data.get('color') or data.get('colour')
        if color == 'random':
            em.color = random.randint(0, 0xFFFFFF)
        elif color == 'chosen':
            maybe_col = os.environ.get('COLOR')
            if maybe_col:
                raw = int(maybe_col.strip('#'), 16)
                return discord.Color(value=raw)
            else:
                return await ctx.send('color error')

        elif color:
            color = int(color.strip('#'), 16)
            em.color = discord.Color(color)

        if data.get('description'):
            em.description = data['description']

        if data.get('desc'):
            em.description = data['desc']

        if data.get('title'):
            em.title = data['title']

        if data.get('content'):
            message = data['content']

        if data.get('url'):
            em.url = data['url']

        author = data.get('author')
        icon, url = data.get('icon'), data.get('url')

        if author:
            em._author = {'name': author}
            if icon:
                em._author['icon_url'] = icon
            if url:
                em._author['url'] = url

        field, value = data.get('field'), data.get('value')
        inline = False if str(data.get('inline')).lower() == 'false' else True
        if field and value:
            em.add_field(name=field, value=value, inline=inline)

        if data.get('thumbnail'):
            em._thumbnail = {'url': data['thumbnail']}

        if data.get('image'):
            em._image = {'url': data['image']}

        if data.get('footer'):
            em._footer = {'text': data.get('footer')}
            if data.get('icon'):
                em._footer['icon_url'] = data.get('icon')

        if 'timestamp' in data.keys() and len(data.keys()) == 1:
            em.timestamp = ctx.message.created_at

    return em

async def welcome_vars(user, params, mod: discord.Member = None, reason = None):
    if "{user}" in params:
        params = params.replace("{user}", str(user))
    if "{user.mention}" in params:
        params = params.replace("{user.mention}", str(user.mention))
    if "{user.name}" in params:
        params = params.replace("{user.name}", str(user.name))
    if "{user.avatar}" in params:
        params = params.replace("{user.avatar}", str(user.avatar.url))
    if "{user.joined_at}" in params:
        params = params.replace("{user.joined_at}", discord.utils.format_dt(user.joined_at, style="R"))
    if "{user.discriminator}" in params:
        params = params.replace("{user.discriminator}", str(user.discriminator))
    if "{moderator.id}" in params:
        params = params.replace("{moderator.id}", mod.id if mod else 'N/A')
    if "{moderator.mention}" in params:
        params = params.replace("{moderator.mention}", mod.mention if mod else 'N/A')
    if "{moderator.name}" in params:
        params = params.replace("{moderator.name}", mod.name if mod else 'N/A')
    if "{reason}" in params:
        params = params.replace("{reason}", reason if reason else 'N/A')

    if "{guild.name}" in params:
        params = params.replace("{guild.name}", str(user.guild.name))
    if "{guild.count}" in params:
        params = params.replace("{guild.count}", str(user.guild.member_count))
    if "{guild.id}" in params:
        params = params.replace("{guild.id}", str(user.guild.id))
    if "{guild.created_at}" in params:
        params = params.replace("{guild.created_at}", discord.utils.format_dt(user.guild.created_at, style="R"))
    if "{guild.boost_count}" in params:
        params = params.replace("{guild.boost_count}", str(user.guild.premium_subscription_count))
    if "{guild.boost_tier}" in params:
        params = params.replace("{guild.boost_tier}", str(user.guild.premium_tier))
    if "{guild.icon}" in params:
        params = params.replace("{guild.icon}", str(user.guild.icon.url))
    return params


def rgb_to_hex(rgb):
    r, g, b = rgb

    def clamp(x):
        return max(0, min(x, 255))

    return "{0:02x}{1:02x}{2:02x}".format(clamp(r), clamp(g), clamp(b))

def displayname(member, escape=True):
    if member is None:
        return None

    name = member.name
    if isinstance(member, discord.Member):
        name = member.nick or member.name

    if escape:
        return escape_md(name)
    return name

def escape_md(s):
    """
    :param s : String to espace markdown from
    :return  : The escaped string
    """
    transformations = {regex.escape(c): "\\" + c for c in ("*", "`", "_", "~", "\\", "||")}

    def replace(obj):
        return transformations.get(regex.escape(obj.group(0)), "")

    pattern = regex.compile("|".join(transformations.keys()))
    return pattern.sub(replace, s)

async def api_req(self, params, ignore_errors=False):
    #Retrieving json data from the api
    url = "http://ws.audioscrobbler.com/2.0/"
    params["api_key"] = os.environ.get("LASTFM_TOKEN")
    params["format"] = "json"
    tries = 0 
    max_tries = 2
    while True:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                try:
                    content = await response.json()
                except aiohttp.client_exceptions.ContentTypeError:
                    if ignore_errors:
                        return None
                    text = await response.text()
                    raise exceptions.LastFMError(error_code=response.status, message=text)

                if content is None:
                    raise exceptions.LastFMError(
                        error_code=408,
                        message="Could not connect to LastFM",
                    )
                if response.status == 200 and content.get("error") is None:
                    return content
                if int(content.get("error")) == 8:
                    tries += 1
                    if tries < max_tries:
                        continue

                if ignore_errors:
                    return None
                raise exceptions.LastFMError(
                    error_code=content.get("error"),
                    message=content.get("message"),
                )

                
async def scrape_np_to_yt(self, username):
    data = await api_req(self, params=
        {"user": username, "method": "user.getrecenttracks"}, ignore_errors=True)
    if data is None:
        return None
    artist = data['recenttracks']['track'][0]['artist']['#text']
    track = data['recenttracks']['track'][0]['name']
    params = {'search_query': artist+track}
    async with aiohttp.ClientSession() as s:
        async with s.get(f"http://www.youtube.com/results?",  params=params) as html_content:
            a = await html_content.text()	
            search_results = re.findall(r'\/watch\?v=([a-zA-Z0-9_-]{11})',a)
            msgs = []
            for i in search_results:
                msg = f'https://youtube.com/watch?v={i}'
                msgs.append(msg)
    return msgs[1]


async def getnowplaying(self, username):
    playing = {"artist": None, "album": None, "track": None}
    data = await api_req(self, params=
        {"user": username, "method": "user.getrecenttracks", 'limit': 1}, ignore_errors=True)
    if data is None:
        return None
    playing = {"artist": None, "album": None, "track": None}
    try:
        tracks = data["recenttracks"]["track"]
        if tracks:
            playing["artist"] = tracks[0]["artist"]["#text"]
            playing["album"] = tracks[0]["album"]["#text"]
            playing["track"] = tracks[0]["name"]
    except KeyError:
        pass
    # print(playing)
    return playing
    pass

async def send_issue(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.yellow(), description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: {message}"))
    return msg

async def send_command_help(ctx, *, command):
    try:
        commandd = builtins.bot.get_command(str(command))
        
        prefix = ctx.prefix
        if not commandd:
            return await send_error(ctx, f"Invalid **command** usage: `{command}` not found.")

        embed = discord.Embed(title=f"Command: {ctx.prefix}{commandd}", color=discord.Color.dark_gray())

        embed.description = commandd.description if commandd.description else 'No description provided.'
        if commandd.brief:
            embed.add_field(name="⚠️ Parameters", value=commandd.brief if commandd.brief else 'N/A', inline=True)
        if commandd.usage:
            ss = commandd.usage.replace('_', ' ')
            embed.add_field(name="🔒 Permissions", value=ss.title(), inline=True)
        
        cooldown = commandd._buckets._cooldown  
        if cooldown:
            embed.add_field(name='Information', value=f"🕒 {cooldown.per:.0f} seconds", inline=True)
        
        if commandd.help:
            replaced_help = commandd.help.replace(commandd.qualified_name, f"{prefix}{commandd.qualified_name}")
            usage = f"{replaced_help.strip() if replaced_help.strip().startswith('```') else '```' + replaced_help.strip() + '```'}"
            embed.add_field(name="📲 Usage", value=f"{usage if usage else '```No command usage provided.```'}", inline=False)
        
        embed.set_author(name='kyos help', url='https://discord.gg/kyos', icon_url="https://cdn.discordapp.com/avatars/1065596802235109426/bc74eff2f1077bd22a1182ebc36d36ea.png?size=1024")
        await ctx.send(embed=embed)
    except Exception as e:
        return await send_error(ctx, "An error occurred while fetching the command information.")



async def getnowplaying(self, username):
    playing = {"artist": None, "album": None, "track": None}
    data = await api_req(self, params=
        {"user": username, "method": "user.getrecenttracks", 'limit': 1}, ignore_errors=True)
    if data is None:
        return None
    playing = {"artist": None, "album": None, "track": None}
    try:
        tracks = data["recenttracks"]["track"]
        if tracks:
            playing["artist"] = tracks[0]["artist"]["#text"]
            playing["album"] = tracks[0]["album"]["#text"]
            playing["track"] = tracks[0]["name"]
    except KeyError:
        pass
    #print(playing)
    return playing
    pass

async def getnowplaying2(self, username):
    playing = {"artist": None, "album": None, "track": None}
    data = await api_req(self, params=
        {"user": username, "method": "user.getrecenttracks", 'limit': 1}, ignore_errors=True)
    if data is None:
        return None
    try:
        tracks = data["recenttracks"]["track"]
        if tracks:
            playing["artist"] = tracks[0]["#text"]
    except KeyError:
        pass
   # print(playing)
    return playing
    pass


async def index_user(author):
    database_fs = db['lastfm']
    try:
        data = await database_fs.find_one({"user_id": author})
    except Exception:
        return None
    return data['lastfm_username']
    
async def server_lastfm_usernames(self, ctx):
    ids= []
    usernames =[]
    dbb = db['lastfm']
    guild_user_ids = [user.id for user in ctx.guild.members]
    cursor = dbb.find({"user_id": { "$in": guild_user_ids}})
    for doc in await cursor.to_list(length=999):
        usernames.append(doc['lastfm_username'])
        ids.append(doc['user_id'])
        resp = list(zip(ids, usernames))
    return resp

async def now_playing(self, username, avatar):
    data = await api_req(self, params={"user": username, "method": "user.getrecenttracks"}, ignore_errors=True)
    if data is None:
        return None

    track = data['recenttracks']['track'][0]['name']
    url = data['recenttracks']['track'][0]['url']
    album = data['recenttracks']['track'][0]['album']['#text'] if data['recenttracks']['track'][0]['album']['#text'] else 'None'
    img = data['recenttracks']['track'][0]['image'][-1]['#text']
    artist = data['recenttracks']['track'][0]['artist']['#text']

    albumdata = await api_req(self, params={"user": username, "method": "album.getinfo", "artist": artist, "album": album}, ignore_errors=True)
    if albumdata is None:
        return None
    albumurl = albumdata['album']['url'] if albumdata['album']['url'] else 'None'
    try:
        albumcount = int(albumdata["album"]["userplaycount"])
    except (KeyError, TypeError):
        albumcount = 0

    trackdata = await api_req(self, params={"user": username, "method": "track.getinfo", "artist": artist, "track": track}, ignore_errors=True)
    if trackdata is None:
        return None
    try:
        count = int(trackdata['track']['userplaycount'])
    except (KeyError, TypeError):
        count = 0

    results = discord.Embed()
    results.add_field(name="Track", value=f"[{track}]({url})", inline=True)
    results.add_field(name="Album", value=f"[{album if album else 'None'}]({albumurl if albumurl else 'https://discord.gg/kyos'})", inline=True)
    results.set_author(name=f"{username} Now playing", icon_url=avatar, url=f"https://www.last.fm/user/{username}")
    results.set_thumbnail(url=img)
    results.set_footer(text=f"Artist: {artist} ∙ Track plays: {count} ∙ Album plays: {albumcount}")
    try:
        results.colour = await color_from_image_url(url=img)
    except:
        results.colour = discord.Color.blurple()
    return results


async def color_from_image_url(url, fallback="E74C3C", return_color_object=False):
    if url.strip() == "":
        return fallback
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                image = Image.open(BytesIO(await response.read()))
                # Resize the image to reduce processing time if needed
                # image = image.resize((100, 100))  # Example resizing

                # Convert the image to RGB mode if it's not already
                image = image.convert("RGB")

                # Get the dominant color
                dominant_color = image.getpixel((0, 0))

        if return_color_object:
            return dominant_color
        return rgb_to_hex(dominant_color)
    except Exception as e:
        pass 
        return fallback

async def now_playing3(self, username, avatar):
    data = await api_req(self, params=
        {"user": username, "method": "user.getrecenttracks"}, ignore_errors=True)
    if data is None:
        return None

    track = data['recenttracks']['track'][0]['name']
    url = data['recenttracks']['track'][0]['url']
    album = data['recenttracks']['track'][0]['album']['#text'] if data['recenttracks']['track'][0]['album']['#text'] else 'None'
    img = data['recenttracks']['track'][0]['image'][-1]['#text']
    artist = data['recenttracks']['track'][0]['artist']['#text']

    albumdata = await api_req(self, params=
        {"user": username, "method": "album.getinfo", "artist": artist, "album": album}, ignore_errors=True)
    if albumdata is None:
        return None
    albumurl = albumdata['album']['url'] if albumdata['album']['url'] else 'None'
    try:
        albumcount = int(albumdata["album"]["userplaycount"])
    except (KeyError, TypeError):
        albumcount = 0

    trackdata = await api_req(self, params=
        {"user": username, "method": "track.getinfo", "artist": artist, "track": track}, ignore_errors=True)
    if trackdata is None:
        return None
    try:
        count = int(trackdata['track']['userplaycount'])
    except (KeyError, TypeError):
        count = 0

    results = discord.Embed()
        #title = f"{artist} - *{track}*", url=url
    #)
    results.add_field(name="Track", value=f"**[{track}]({url})**", inline=True)
    results.add_field(name="Album", value=f"**[{album if album else 'None'}]({albumurl if albumurl else 'https://discord.gg/kyos'})**", inline=True)
    results.set_author(name=username, icon_url=avatar)
    footer = results.set_footer(text=f"Artist: {artist} ∙ Track plays: {count} ∙ Album plays: {albumcount}")
    try:
        results.colour = int(await color_from_image_url(url=img), 16)
    except:
        results.colour = discord.Color.yellow()
    return results

def filter(iterable: Iterator[Any], /, key: Callable[[Any], bool] = bool) -> Iterator[Any]:
    for item in iterable:
        if key(item):
            yield item

async def get_userinfo_embed(self, username):
    start = datetime.datetime.now()
    data = await api_req(self, params=
        {"user": username, "method": "user.getinfo"}, ignore_errors=True)
    if data is None:
        return None

    data2 = await api_req(self, params=
        {"user": username, "method": "user.getrecenttracks", 'limit': '1'}, ignore_errors=True)
    if data2 is None:
        return None

    data3 = await api_req(self, params=
        {"user": username, "method": "user.gettopartists", 'limit': '1'}, ignore_errors=True)
    if data3 is None:
        return None

    data4 = await api_req(self, params=
        {"user": username, "method": "user.gettopalbums", 'limit': '1'}, ignore_errors=True)
    if data3 is None:
        return None
    
   # print(data)

   # avatar = data["user"]["image"]["size"]["medium"]["#text"]
    username = data["user"]["name"]
    playcount = data["user"]["playcount"]
    regis = data["user"]["registered"]["unixtime"]
    profile_url = data["user"]["url"]
    profile_pic_url = data["user"]["image"][3]["#text"]

    track_artist = data2['recenttracks']['track'][0]['artist']['#text']
    track = data2['recenttracks']['track'][0]['name']
    image_url = data2['recenttracks']['track'][0]["image"][-1]["#text"]

    top_artist = data3['topartists']['artist'][0]['name']
    artist_playcount = data3['topartists']['artist'][0]['playcount']

    top_album = data4['topalbums']['album'][0]['name']
    top_album_playcount = data4['topalbums']['album'][0]['playcount']


    content = discord.Embed(
        description=f"🎵  **[{track}]({image_url})** by **{track_artist}** \n**Registered:** <t:{regis}:R>"
        + (" `LAST.FM PRO`" if int(data["user"]["subscriber"]) == 1 else "")
    )
    end = datetime.datetime.now()
    dif = end - start
    dif_micro = dif.microseconds
    dif_millis = dif.microseconds / 1000
    content.set_author(name=username, url=profile_url, icon_url=str(profile_pic_url) if profile_pic_url else None)
    content.add_field(name="Country", value=data["user"]["country"])
    content.add_field(name="Total Scrobbles", value=f"{int(playcount):,}")
    content.set_thumbnail(url=str(profile_pic_url) if profile_pic_url else None)

    content.add_field(name="Profile", value=f"**[Here]({profile_url})**", inline=True)
    content.add_field(name="Top Artist", value=f"**__{top_artist}__**\n↪ (**{artist_playcount}** *plays*)", inline=True)
    content.add_field(name="Top Album", value=f"**__{top_album}__**\n↪ (**{top_album_playcount}** *plays*)", inline=True)
    
    content.set_footer(text=f"Results found from Last.fm", icon_url="http://icons.iconarchive.com/icons/danleech/simple/1024/lastfm-icon.png")
    content.colour = discord.Color.dark_gray()

    return content

async def do_removal(ctx, limit, predicate, *, before=None, after=None, message=True):
    if limit > 500:
        return await ctx.send(embed=discord.Embed(description=f"<:cross:1340315221499187321>  {ctx.author.mention}: Too many messages `{limit}/500`", color=discord.Color.red()))

    if not before:
        before = ctx.message
    else:
        before = discord.Object(id=before)

    if after:
        after = discord.Object(id=after)

    try:
        deleted = await ctx.channel.purge(limit=limit, before=before, after=after, check=predicate)
    except discord.Forbidden:
        return await ctx.send(embed=discord.Embed(description=f"<:cross:1340315221499187321>  {ctx.author.mention}: I do not have permissions to delete messages.", color=discord.Color.red()))
    except discord.HTTPException as e:
        return 

    deleted = len(deleted)
    return deleted

async def send_blurple(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.green(), description=f"<:check:1340315223055269909> {ctx.author.mention}: {message}"))
    return msg

async def send_error(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.red(), description=f"<:cross:1340315221499187321> {ctx.author.mention}: {message}"))
    return msg


async def send_premium(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.green(), description=f"<:premium:1273004484028792842> {ctx.author.mention}: {message}"))
    return msg

def format_plays(amount):
    if amount == 1:
        return "play"
    return "plays"

def create_pages(content, rows, maxrows=15, maxpages=10):
    pages = []
    content.description = ""
    thisrow = 0
    rowcount = len(rows)
    for row in rows:
        thisrow += 1
        if len(content.description) + len(row) < 2000 and thisrow < maxrows + 1:
            content.description += f"\n{row}"
            rowcount -= 1
        else:
            thisrow = 1
            if len(pages) == maxpages - 1:
                content.description += f"\n*+ {rowcount} more entries...*"
                pages.append(content)
                content = None
                break

            pages.append(content)
            content = copy.deepcopy(content)
            content.description = f"{row}"
            rowcount -= 1

    if content is not None and not content.description == "":
        pages.append(content)

    return pages

async def send_as_pages(ctx, content, rows, maxrows=10, maxpages=10):
    embeds=create_pages(content, rows, maxrows, maxpages)
    paginator = Paginator(ctx, pages=embeds)
    embeds2 = len(embeds)

    await paginator.start(embeded=True)