import discord

from discord import Embed, Message, Status
from discord.ext.commands import Cog, Command, Group, command
from psutil import Process
from geopy.geocoders import Nominatim
import traceback
import asyncio
import datetime
import os
from helpers import variables
from PIL import Image
from io import BytesIO
from http import client
from discord import app_commands
from discord import app_commands
from discord.ext import commands
import re
from kyos_core import utils
from deep_translator import GoogleTranslator
from deep_translator.exceptions import LanguageNotSupportedException
import requests
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from timezonefinder import TimezoneFinder
import math
from discord import Embed
import humanize
import aiohttp
import string
from helpers.context import Context
import arrow
from io import BytesIO
import io
from kyos import bot as Bot
import tempfile
import random
import animec
from _db_initiator import *
import pytesseract
import asyncio
import contextlib
import io
import yt_dlp
from typing import Any
gg = "C:\\Program Files\\Tesseract-OCR\\tesseract.exe"

pytesseract.pytesseract.tesseract_cmd = gg
from dotenv import load_dotenv
load_dotenv()


PROXY = 'http://p.webshare.io:9999'
WEATHER_API = os.getenv("WEATHER_API")
timezone_db = db['timezones']
from discord import ui, Embed
from discord.ext import commands
import difflib 

class RenameInput(ui.Modal, title='Search for a command'):
    def __init__(self, ctx, bot):
        super().__init__()
        self.bot = bot
        self.ctx = ctx

    renamee = ui.TextInput(label='Query', placeholder="Enter a query:")

    async def on_submit(self, interaction: discord.Interaction) -> None:
        ctx = self.ctx
        cmd = self.renamee.value.lower()
        restricted = {'jsk', 'jishaku', 'kyos', 'guilds', 'newservers'}

        cmds = [
            command.name.lower()
            for command in self.bot.walk_commands()
            if cmd in command.name.lower() and command.name not in restricted
        ]

        closest_matches = difflib.get_close_matches(cmd, cmds, n=10, cutoff=0)
        if not closest_matches:
            await interaction.response.defer()
            return await utils.send_issue(ctx, "No similar commands found.")

        embeds = list()
        for match in closest_matches:
            command = self.bot.get_command(match)
            if not command:
                continue

            embed = Embed(
                color=discord.Color.dark_gray(),
                title=(
                    ("Group Command: " if isinstance(command, Group) else "Command: ")
                    + command.qualified_name
                ),
                description=command.description,
            )

            embed.add_field(
                name="Aliases",
                value=(", ".join(command.aliases) if command.aliases else "N/A"),
                inline=True,
            )
            embed.add_field(
                name="Parameters",
                value=(
                    command.brief if command.brief else "N/A"
                ),
                inline=True,
            )

            information = []

    
            if cooldown := command.cooldown:
                information.append(f"🕒 {int(cooldown.per)} seconds")
            us = ""
            if command.qualified_name.startswith("antinuke"):
                information.append("⚠️ Server Owner")
            else:
                if commandperms := command.usage:
                    us = commandperms.replace('_', ' ')
                    information.append(f"⚠️ {us.title()}")
                

            embed.add_field(
                name="Information",
                value=(
                    "\n".join(information) if information else "N/A"
                ),
                inline=True,
            )

            embed.add_field(
                name="Usage",
                value=(
                    command.help
                ),
                inline=False,
            )
            embed.set_footer(
                text=(
                    "Module: " + command.cog_name.lower() +".py" if command.cog_name else "N/A"
                ),
            )

            embeds.append(embed)
            
        await interaction.response.defer()
        await ctx.paginate(embeds)  
        
def ordinal(num: str) -> str:
   """Convert from number to ordinal (10 - 10th)""" 
   num = str(num) 
   if num in ["11", "12", "13"]:
       return num + "th"
   if num.endswith("1"):
      return num + "st"
   elif num.endswith("2"):
      return num + "nd"
   elif num.endswith("3"): 
       return num + "rd"
   else: return num + "th"

def _safe_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0

class aaa(discord.ui.View):
    def __init__(self, ctx, bot):
        super().__init__(timeout=None)
        self.value = 0
        self.bot = bot
        self.ctx = ctx
        
    @discord.ui.button(label="🔍 Find a command", style=discord.ButtonStyle.green)
    async def name(self, interaction: discord.Interaction, button: discord.ui.Button):
        ctx=self.ctx
        await interaction.response.send_modal(RenameInput(ctx, self.bot))
        button.disabled = True
        button.label = "Done!"
        await asyncio.sleep(3)
        await interaction.message.delete()
        
class Timezone:
    def __init__(self, bot):
        self.bot = bot
        self.clock = "🕑"
        self.months = {
            '01': 'January',
            '02': 'February',
            '03': 'March',
            '04': 'April',
            '05': 'May',
            '06': 'June',
            '07': 'July',
            '08': 'August',
            '09': 'September',
            '10': 'October',
            '11': 'November',
            '12': 'December'
        }

    async def timezone_send(self, ctx: Context, message: str):
        return await ctx.reply(embed=discord.Embed(color=discord.Color.dark_blue(), description=f"{self.clock} {ctx.author.mention}: {message}"))

    async def timezone_request(self, member: discord.Member):
        coord = await self.get_user_lat_long(member)
        if coord is None:
            return None
        utc = arrow.utcnow()
        local = utc.to(coord)
        timestring = local.format('YYYY-MM-DD HH:mm').split(" ")
        date = timestring[0][5:].split("-")
        try:
            hours, minutes = [int(x) for x in timestring[1].split(":")[:2]]
        except IndexError:
            return "N/A"

        if hours >= 12:
            suffix = "PM"
            hours -= 12
        else:
            suffix = "AM"
        if hours == 0:
            hours = 12
        return f"{self.months.get(date[0])} {ordinal(date[1])} {hours}:{minutes:02d} {suffix}"

    async def get_user_lat_long(self, member: discord.Member):
        check = await timezone_db.find_one({"user_id": member.id})
        if check is None:
            return None
        return check['zone']

    async def tz_set_cmd(self, ctx: Context, location: str):
        await ctx.typing()
        geolocator = Nominatim(proxies=PROXY, user_agent="kyos/1.0 (kapo@kyos-bot.com)")
        lad = location
        location = geolocator.geocode(lad)
        if location is None:
            return await utils.send_error(ctx, "Couldn't find a **timezone** for that location.")
        check = await timezone_db.find_one({"user_id": ctx.author.id})
        obj = TimezoneFinder()
        result = obj.timezone_at(lng=location.longitude, lat=location.latitude)
        if not check:
            await timezone_db.insert_one({"user_id": ctx.author.id, "zone": result})
        else:
            await timezone_db.update_one({"user_id": ctx.author.id}, {"$set": {"zone": result}})
        await utils.send_blurple(ctx, f"Successfully set your timezone as **{result}**\n{self.clock} Current time: **{await self.timezone_request(ctx.author)}**")

    async def get_user_timezone(self, ctx: Context, member: discord.Member):
        if await self.timezone_request(member) is None:
            if member.id == ctx.author.id:
                return await utils.send_error(ctx, f"You don't have a timezone set yet. Use the `{ctx.prefix}tz set` command!")
            else:
                return await utils.send_error(ctx, f"{member.name} doesn't have their timezone set")
        if member.id == ctx.author.id:
            return await self.timezone_send(ctx, f"Your current time: **{await self.timezone_request(member)}**")
        else:
            return await self.timezone_send(ctx, f"{member.name}'s current time: **{await self.timezone_request(member)}**")


def convert(seconds):
    seconds = seconds % (24 * 3600)
    hour = seconds // 3600
    seconds %= 3600
    minutes = seconds // 60
    seconds %= 60

    return "%d:%02d:%02d" % (hour, minutes, seconds)
import typing

def human_format(number):
    if number > 999:
        return humanize.naturalsize(number, False, True)
    return number


class funmisc(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.tz = Timezone(bot)
        self.http = None
        
    async def file(self, url: str):
        async with aiohttp.ClientSession() as session:
            async with session.get(url, proxy=PROXY) as resp:
                if resp.status == 200:
                    return await resp.read()
                else:
                    return None

    @commands.command(
        name='opticalcharacterrecognition',
        aliases=['ocr'],
        description='Extract text from an image',
        brief='attachment',
        usage='premium',
        help='```Syntax: ocr (attachment)```'
    )
    @commands.cooldown(1, 7, commands.BucketType.user)
    @utils.premium_only()
    async def opticalcharacterrecognition(self, ctx: Context, image: typing.Optional[str] = None):
        async with ctx.typing():
            start = datetime.datetime.now() 
            if image is None:
                if ctx.message.attachments:
                    image = ctx.message.attachments[0].url
                else:
                    return await utils.send_command_help2(ctx=ctx, command=ctx.command.qualified_name)
            try:
                image_data = await self.file(image) 
                if image_data is None:
                    return await utils.send_issue(ctx, f"Failed to fetch **OCR results** - try another image perhaps?")
                
                img = Image.open(io.BytesIO(image_data))
                text = pytesseract.image_to_string(img, config='--psm 6')

            except Exception as e:
                return await utils.send_issue(ctx, f"Failed to fetch **OCR results** - try another image perhaps?")
            end = datetime.datetime.now()
            dif = end - start
            dif_millis = f"{dif.microseconds / 1000:,}"
            embed = discord.Embed(color=discord.Color.dark_gray(), description=f"**OCR results:**\n```{text}```\n\n")
            embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else '')
            embed.set_footer(text=f"Took {dif_millis}ms")
            return await ctx.reply(embed=embed)

    @commands.hybrid_command(name="channelinfo", aliases=["ci", "cinfo"], usage = 'send_messages',
        description = 'View certain information upon the given channel',
        brief = 'channel',
        help = '```Syntax: cinfo (channel)\nExample: channel #general```')
    async def channelinfo(
        self, ctx: commands.Context, *, channel: typing.Optional[discord.TextChannel] = None
    ):

        channel = channel or ctx.channel

        embed = (
            discord.Embed(color=discord.Color.dark_gray(), title=f"# {channel.name}")
            .set_author(name=f"Requested by {ctx.author.display_name}", icon_url=ctx.author.display_avatar)
            .add_field(name="⤳ Channel ID", value=f"`{channel.id}`", inline=True)
            .add_field(name="⤳ Type", value=str(channel.type), inline=True)
            .add_field(
                name="⤳ Guild",
                value=f"{channel.guild.name} (`{channel.guild.id}`)",
                inline=True,
            )
            .add_field(
                name="⤳ Category",
                value=f"{channel.category.name} (`{channel.category.id}`)",
                inline=False,
            )
            .add_field(name="⤳ Topic", value=channel.topic or "N/A", inline=True)
            .add_field(
                name="⤳ Created At",
                value=f"{discord.utils.format_dt(channel.created_at, style='F')} ({discord.utils.format_dt(channel.created_at, style='R')})",
                inline=False,
            )
        )
        embed.timestamp = ctx.message.created_at

        await ctx.send(embed=embed)

    @commands.group(invoke_without_command=True, description="Check yours or somebody elses current time.", aliases=['tz'])
    @utils.check_voted()
    async def timezone(self, ctx: Context, *, member: discord.Member = None):
        if member is None:
            member = ctx.author
        return await self.tz.get_user_timezone(ctx, member)

    @timezone.command(name='reset', description='Reset your timezone', help='```Syntax: tz reset```', usage='none', brief='none')
    @commands.cooldown(2, 25, commands.BucketType.member)
    @utils.check_voted()
    async def tz_reset(self, ctx: Context):
        await timezone_db.delete_one({"user_id": ctx.author.id})
        return await utils.send_blurple(ctx, f"Successfully **reset** your **timezone**")

    @timezone.command(name="set", description="Set your timezone.", help="```Syntax: tz set (location)\nExample: tz set London```", usage='none', brief='location')
    @commands.cooldown(2, 25, commands.BucketType.member)
    @utils.check_voted()
    async def tz_set(self, ctx: Context, *, location: str):
        return await self.tz.tz_set_cmd(ctx, location)

    @commands.command(aliases=['emojidelete', 'deletemoji'], description='Deletes an emoji.', brief='emoji', usage='manage_emojis')
    @utils.guild_perms(manage_emojis=True)
    @commands.bot_has_permissions(manage_emojis=True)
    @commands.cooldown(2, 25, commands.BucketType.member)
    async def edelete(self, ctx, emote : discord.Emoji = None):
        if emote == None:
            await utils.send_command_help(ctx=ctx, command=ctx.command.name)
            return
            
        await utils.send_blurple(ctx, message=f"{emote} has been **deleted**.")
        await emote.delete()  

    @commands.command(name='yt', description='Lookup a Youtube video', help='```Syntax: youtube (query)\nExample: youtube discord bot```', brief='query', usage='premium')
    @commands.cooldown(1, 4.5, commands.BucketType.guild)
    @utils.server_premium()
    async def yt(self, ctx: commands.Context, *, params: str):
        if len(params) > 45:
            return await utils.send_error(ctx, f"query cannot exceed **45 characters**")
        msgs = []
        async with aiohttp.ClientSession() as s:
            async with s.get("http://www.youtube.com/results", params={'search_query': params}) as response:
                a = await response.text()	
                search_results = re.findall(r'\/watch\?v=([a-zA-Z0-9_-]{11})', a)
                for i in search_results:
                    msg = f'http://youtube.com/watch?v={i}'
                    msgs.append(msg)
        
        if len(msgs) > 1:
            return await ctx.send(msgs[1])
        elif msgs:
            return await ctx.send(msgs[0])
        else:
            return await utils.send_error(ctx, f"No **search results** found for: {params}")

    @commands.command(aliases=["emotes", "emojis", "servemotes"])
    @commands.cooldown(1, 10 ,commands.BucketType.member)
    async def serveremotes(self, ctx):
        try:
            msg = ""
            for x in ctx.guild.emojis:
                if x.animated:
                    msg += "<a:{}:{}> ".format(x.name, x.id)
                else:
                    msg += "<:{}:{}> ".format(x.name, x.id)
            if msg == "":
                await utils.send_error(ctx, message='This server has no emojis.')
                return
            else:
                i = 0 
                n = 2000
                for x in range(math.ceil(len(msg)/2000)):
                    while msg[n-1:n] != " ":
                        n -= 1
                    s=discord.Embed(description=msg[i:n], color=discord.Color.green())
                    i += n
                    n += n
                    if i <= 2000:
                        s.set_author(name="{} emotes".format(ctx.guild.name), icon_url=ctx.guild.icon.url)
                    await ctx.send(embed=s)
        except:
            pass

    ai = app_commands.Group(name="ai", description="AI generating commands.") #// declare the ai slash commands group

    @ai.command(name="dog-image", description="Get a cute dog picture.")
    @discord.app_commands.checks.cooldown(1, 120.0, key=lambda i: (i.guild_id, i.user.id))
    async def ai_dog(self, interaction):
        await interaction.response.defer()
        url = "https://random.dog/woof.json"
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                data = await response.json()
                image = data.get("url")

                try:
                    await interaction.followup.send(image)
                except Exception:
                    return
    
    @ai.command(name="password", description="Generate a random password!")
    @discord.app_commands.checks.cooldown(2, 10, key=lambda i: (i.guild_id, i.user.id))
    async def ai_pass(self, interaction, length: int):
        if length > 50:
            return await interaction.response.send_message(embed=discord.Embed(description=f"{interaction.user.mention}: Password **length** cannot be above **50** characters.", color=discord.Color.red()), ephemeral=True)

        characters = string.ascii_letters + string.digits + string.punctuation

        password = ''.join(random.choice(characters) for _ in range(length))
        pass_e = discord.Embed(
            description=f"🔒: Here is your generated password: **{password}**",
            color=discord.Color.dark_embed()
        )
        try:
            return await interaction.response.send_message(embed=pass_e, ephemeral=True)
        except Exception:
            return
        
    @ai.command(name="weather", description="Check the weather of somewhere.")
    @discord.app_commands.checks.cooldown(1, 120.0, key=lambda i: (i.guild_id, i.user.id))
    @app_commands.describe(place="The place to check the weather of.")
    async def ai_weather(self, interaction, place: str):
        await interaction.response.defer()
        if any(char.isdigit() for char in place):
            return await interaction.followup.send("Invalid timezone.")

        url = "https://weatherapi-com.p.rapidapi.com/current.json"
        querystr = {"q": str(place)}

        headers = {
            "X-RapidAPI-Key": f"{WEATHER_API}",
            "X-RapidAPI-Host": "weatherapi-com.p.rapidapi.com"
        }
    
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=querystr) as response:
                data = await response.json()

                location = data.get("location", {})
                current = data.get("current", {})
                condition = current.get("condition", {})
                placee = location.get('name')
                region = location.get('region')
                country = location.get('country')
                latitude = location.get('lat')
                longitude = location.get('lon')
                timezone = location.get('tz_id')
                weatheras = condition.get('text')  
                icon_weather = condition.get('icon')
                current_time = location.get('localtime')
                farenheit = current.get("temp_f")
                faren_heit = current.get("temp_c")
                place_e = discord.Embed(
                    title=f"{placee}, {region}",
                    description=f">>> ↪ **Country:** {country}\n↪ **Latitude:** {latitude}\n↪ **Longitude:** {longitude}\n↪ **Timezone:** {timezone}\n↪ **Current time:** {current_time}\n↪ **Conditions:** {weatheras}\n↪ **Temperatures:** {farenheit}°F, {faren_heit}°C",
                    color=discord.Color.blue()
                )
                print(icon_weather)
                place_e.set_thumbnail(url=icon_weather.replace('//', 'https://') if icon_weather else None)
                try:
                    return await interaction.followup.send(embed=place_e)
                except Exception as e:
                    return
                
    @ai.error  
    async def kapo_cd_cmd_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CommandOnCooldown):
            formatted = "{:.0f}".format(error.retry_after)
            cmdcooldown = discord.Embed(
                description=f"You are on cooldown for using the AI commands, please retry after {formatted} seconds.",
                color=discord.Color.blue()
            )
            await interaction.response.send_message(embed=cmdcooldown, ephemeral=True)

    @commands.command(
        name="fivelookup",
        aliases=["fl", "lookupfivem", "fivemserver"],
        description="Look up info on a FiveM server",
        help="```Syntax: fivelookup (invite code)```",
        usage="none",
        brief="invite code"
        
    )
    @commands.cooldown(1, 15, commands.BucketType.guild)
    @utils.premium_only()
    async def fivelookup(self, ctx: Context, invitecode: str):
        url = f"https://servers-frontend.fivem.net/api/servers/single/{invitecode}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    return await utils.send_issue(ctx, f"**Invalid FiveM server invite code:** `{invitecode}`")

                json_data = await response.json()

        if not json_data:
            return await utils.send_issue(ctx, f"**Server not found:** `{invitecode}`")

        server_name = json_data['Data'].get('hostname', 'Unknown Server')
        resource_count = len(json_data['Data'].get('resources', []))
        max_players = json_data['Data'].get('sv_maxclients', 0)
        current_players = json_data['Data'].get('clients', 0)
        onesync_enabled = json_data['Data']['vars'].get('onesync_enabled', "Unknown")
        game_build = json_data['Data']['vars'].get('sv_enforceGameBuild', "Unknown")
        upvotes = json_data['Data'].get('upvotePower', 0)
        owner_name = json_data['Data'].get('ownerName', 'Unknown')
        owner_profile = json_data['Data'].get('ownerProfile', '#')

        embed = discord.Embed(
            title=f"🌍 FiveM Server Lookup: {server_name}",
            description=f"🔗 **Invite Code:** [`{invitecode}`](https://cfx.re/join/{invitecode})",
            color=discord.Color.blue(),
        )

        embed.add_field(name="👥 Players", value=f"`{current_players}/{max_players}`", inline=True)
        embed.add_field(name="🛠️ Resources", value=f"`{resource_count}`", inline=True)
        embed.add_field(name="🚀 Game Build", value=f"`{game_build}`", inline=True)
        
        embed.add_field(name="🔄 OneSync", value=f"`{onesync_enabled}`", inline=True)
        embed.add_field(name="📢 Upvotes", value=f"`{upvotes}`", inline=True)
        embed.add_field(
            name="👑 Server Owner",
            value=f"[{owner_name}]({owner_profile})" if owner_profile != "#" else f"`{owner_name}`",
            inline=True
        )

        embed.set_thumbnail(url="https://external-content.duckduckgo.com/iu/?u=https%3A%2F%2Fpluspng.com%2Flogo-img%2Ffi13fiv6efe-fivem-logo-fivem-icon-in-color-style.png&f=1&nofb=1&ipt=e2b8743ee41d485e7028ef1f247d156be712d1ecb38f0215b8b5f68b4684c2ce&ipo=images")  

        await ctx.send(embed=embed)

    @commands.command(
        name="fiveplayers",
        aliases=["fivemplayers", "fplist"],
        description="View all online players in a FiveM server",
        help="```Syntax: fiveplayers (invite code)```",
        usage="premium",
        brief="invite code"
    )
    @commands.cooldown(1, 15, commands.BucketType.guild)
    @utils.premium_only()
    async def fiveplayers(self, ctx: Context, invitecode: str):
        url = f"https://servers-frontend.fivem.net/api/servers/single/{invitecode}"

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    return await utils.send_issue(ctx, f"**Invalid FiveM server invite code:** `{invitecode}`")
                data = await response.json()

        D = data.get("Data")
        if not D:
            return await utils.send_issue(ctx, f"No server found for: `{invitecode}`")

        players = D.get("players", [])

        if not players:
            return await utils.send_issue(ctx, "There are **no players online** on this server.")

        pages = []
        chunk_size = 10

        for i in range(0, len(players), chunk_size):
            chunk = players[i:i + chunk_size]

            embed = discord.Embed(
                title=f"Players Online — {D.get('hostname', 'Unknown Server')}",
                description=f"Total Online: **{D.get('clients', 0)}** / **{D.get('sv_maxclients', 0)}**",
                color=discord.Color.blue()
            )

            for p in chunk:
                name = p.get("name", "Unknown")
                pid = p.get("id", "N/A")
                ping = p.get("ping", "N/A")

                embed.add_field(
                    name=f"{name}",
                    value=f"ID: `{pid}` • Ping: `{ping}`ms",
                    inline=False,
                )

            embed.set_footer(text=f"Invite code: {invitecode}")
            pages.append(embed)

        await ctx.paginate(pages)


    
    @commands.command(
        name="help",
        usage="None",
        brief="command",
        help="```Syntax: help (command)\nExample: help modhistory```",
        aliases=["commands", "h"]
    )
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def help(self, ctx: Context, *, command: str = None) -> Message:
        if not command:
            return await ctx.reply(
                f"🌐 **Website:** <https://kyosbot.xyz/>\n📌 **Support:** <https://discord.gg/h3sUxstPJW>\n"
            )

        command_obj: Command | Group = self.bot.get_command(command)
        if not command_obj:
            msg = await ctx.send(
                embed=Embed(
                    color=discord.Color.yellow(),
                    description=(
                        f"⚠️ {ctx.author.mention}: Command `{command}` does not exist.\n"
                        "Click below to search for a relevant command."
                    )
                ),
                view=aaa(ctx=ctx, bot=self.bot)
            )
            return msg

        embeds = []
        for cmd in [command_obj] + (
            list(command_obj.walk_commands()) if isinstance(command_obj, Group) else []
        ):
            embed = Embed(
                color=discord.Color.dark_gray(),
                title=f"🔹 {'Group Command: ' if isinstance(cmd, Group) else 'Command: '}{cmd.qualified_name}",
                description=cmd.description or "No description available.",
            )

            embed.add_field(
                name="🔗 Aliases",
                value=", ".join(cmd.aliases) if cmd.aliases else "None",
                inline=True,
            )
            embed.add_field(
                name="📌 Parameters",
                value=cmd.brief or "None",
                inline=True,
            )

            info = []

            if cooldown := cmd.cooldown:
                info.append(f"⏳ Cooldown: **{int(cooldown.per)}s**")
            if cmd.qualified_name.startswith("antinuke"):
                info.append("⚠️ **Required:** Server Owner")
            elif cmd.usage:
                info.append(f"⚠️ **Required:** {cmd.usage.replace('_', ' ').title()}")

            embed.add_field(
                name="ℹ️ Information",
                value="\n".join(info) if info else "None",
                inline=False,
            )

            prefix = ctx.prefix 
            replaced_help = cmd.help.replace(cmd.qualified_name, f"{prefix}{cmd.qualified_name}")
            usage = f"{replaced_help.strip() if replaced_help.strip().startswith('```') else '```' + replaced_help.strip() + '```'}"
            embed.add_field(
                name="📖 Usage",
                value=usage or "No usage info available.",
                inline=False,
            )

            embed.set_footer(
                text=f"📜 Module: {cmd.cog_name.lower()}.py" if cmd.cog_name else "Unknown Module"
            )

            embeds.append(embed)

        await ctx.paginate(embeds)


    
    @commands.command(name='perks', aliases=['donperks', 'dprks', 'dperks'], description='List of donator only commands', usage='none', brief='none')
    @commands.cooldown(1, 5, commands.BucketType.member)
    @commands.guild_only()
    async def perks(self, ctx: commands.Context):

        commands = [
            f"**{c.qualified_name}**"
            for c in set(self.bot.walk_commands())
            if any(check.__qualname__.split(".")[0] in ["premium_only"] for check in c.checks)
        ]
        commands2 = [
            f"**{c.qualified_name}**"
            for c in set(self.bot.walk_commands())
            if any(check.__qualname__.split(".")[0] in ["server_premium"] for check in c.checks)
        ]

        embed = discord.Embed(
            color=discord.Color.dark_gray(), title="⭐ Donator Perks", description=f"<:premium:1243026355516608543> All **donator** commands"
        )
        embed.add_field(name='👤 Purchaser Exclusive', value=f'{"\n".join(commands)}', inline=True)
        embed.add_field(name='💻 Server wide', value=f'{"\n".join(commands2)}', inline=True)
        embed.set_footer(text=f"run {ctx.prefix}help (command) to view it")
        embed.timestamp = ctx.message.created_at
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else ctx.guild.me.avatar)

        return await ctx.send(embed=embed)
    
    @commands.command(
        name="crypto",
        aliases=["cryptolookup", "coin", "price"],
        description="Lookup the current price for a cryptocurrency.",
        help="```Syntax: crypto (symbol)\nExample: crypto btc```",
        usage="premium",
        brief="symbol"
    )
    @commands.cooldown(1, 10, commands.BucketType.guild)
    @utils.premium_only()
    async def crypto(self, ctx: Context, symbol: str):
        """
        Premium only command.
        Looks up a crypto price using the CoinGecko API.
        """

        symbol = symbol.lower()

        await ctx.typing()

        # 🔥 FIX: CoinGecko uses IDs, not symbols
        mapping = {
            "btc": "bitcoin",
            "eth": "ethereum",
            "xrp": "ripple",
            "sol": "solana",
            "doge": "dogecoin",
            "ltc": "litecoin",
            "ada": "cardano",
            "bnb": "binancecoin",
            "matic": "polygon",
            "dot": "polkadot",
        }

        if symbol in mapping:
            symbol = mapping[symbol]

        url = f"https://api.coingecko.com/api/v3/simple/price?ids={symbol}&vs_currencies=usd,eur,gbp"

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    return await utils.send_issue(
                        ctx,
                        f"Failed to fetch crypto price for `{symbol}` — try again."
                    )
                
                data = await response.json()

        if symbol not in data:
            return await utils.send_issue(
                ctx,
                f"Could not find cryptocurrency: `{symbol.upper()}`"
            )

        price_usd = data[symbol].get("usd", "N/A")
        price_eur = data[symbol].get("eur", "N/A")
        price_gbp = data[symbol].get("gbp", "N/A")

        embed = discord.Embed(
            title=f"💰 Crypto Price: {symbol.upper()}",
            color=discord.Color.dark_gray(),
            description=(
                f"**USD:** `${price_usd:,}`\n"
                f"**EUR:** `€{price_eur:,}`\n"
                f"**GBP:** `£{price_gbp:,}`"
            )
        )

        return await ctx.reply(embed=embed)
    

    @commands.command(
        name="instagram",
        aliases=["ig", "insta"],
        description="Get information about an Instagram post or reel",
        help="```Syntax: ig <instagram url>\nExample: ig <url>```",
    )
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def instagram_info(self, ctx: Context, post_url: str):
        if not post_url.startswith(("http://", "https://")):
            return await utils.send_error(ctx, f"Invalid Instagram URL: `{post_url}`")

        if not self.http:
            self.http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25))

        msg = await utils.send_blurple(ctx, "Fetching Instagram post information...")

        try:
            def _extract() -> dict[str, Any]:
                opts = {
                    "quiet": True,
                    "no_warnings": True,
                    "skip_download": True,
                    "noplaylist": True,
                    "extract_flat": False,
                }
                with yt_dlp.YoutubeDL(opts) as ydl:
                    return ydl.extract_info(post_url, download=False)

            data = await asyncio.to_thread(_extract)

            if not isinstance(data, dict):
                with contextlib.suppress(Exception):
                    await msg.delete()
                return await utils.send_error(ctx, "Failed to Get information from that Instagram post")

            username = str(data.get("uploader") or data.get("channel") or "unknown")
            caption = str(data.get("description") or data.get("title") or "No caption provided.")
            thumbnail = data.get("thumbnail")
            likes = _safe_int(data.get("like_count"))
            comments = _safe_int(data.get("comment_count"))
            created = _safe_int(data.get("timestamp"))

            video_url = data.get("url")
            if not video_url:
                formats = data.get("formats") or []
                for fmt in formats:
                    url = fmt.get("url")
                    if url:
                        video_url = url
                        break

            if not video_url:
                with contextlib.suppress(Exception):
                    await msg.delete()
                return await utils.send_error(ctx, "No downloadable video was found for that Instagram post")

            async with self.http.get(video_url) as video_resp:
                if video_resp.status != 200:
                    with contextlib.suppress(Exception):
                        await msg.delete()
                    return await utils.send_error(ctx, "Failed to download the Instagram video")

                video_bytes = await video_resp.read()

            description = ""
            if created:
                description += f"Uploaded: <t:{created}:F> (<t:{created}:R>)\n\n"

            description += (
                f"↪ **Likes:** {likes:,}\n"
                f"↪ **Comments:** {comments:,}\n"
                f"↪ **[Jump to post]({post_url})**\n\n"
                f"{caption[:1000]}"
            )

            embed = discord.Embed(
                title=f"Instagram post by {username}",
                description=description,
                color=discord.Color.dark_gray(),
            )

            embed.set_author(
                name=f"@{username}",
                url=post_url,
            )

            if isinstance(thumbnail, str) and thumbnail.startswith(("http://", "https://")):
                embed.set_image(url=thumbnail)

            file = discord.File(io.BytesIO(video_bytes), filename="instagram.mp4")

            with contextlib.suppress(Exception):
                await msg.delete()

            await ctx.send(embed=embed, file=file)

        except Exception as e:
            with contextlib.suppress(Exception):
                await msg.delete()
            return await utils.send_error(ctx, f"Failed to look up that Instagram post: `{str(e)[:200]}`")    

    @commands.command(name="tiktok", aliases=["tt"], description="Get info about a TikTok video" , help="```Syntax: tiktok (url)```")
    @utils.server_premium()
    async def tiktok(self, ctx: Context, video_url: str):
        if not video_url.startswith("https://"):
            return await utils.send_error(
                ctx, f"Invalid [Tiktok URL]({video_url}) **URL**"
            )

        api_url = f"https://tikwm.com/api/?url={video_url}"

        async with ctx.typing():
            async with aiohttp.ClientSession() as session:
                async with session.get(api_url) as resp:
                    data = await resp.json()

        if data.get("msg") != "success":
            return await utils.send_error(
                ctx, f"Invalid [Tiktok URL]({video_url}) **URL**"
            )

        created = data["data"]["create_time"]
        download_count = data["data"]["download_count"]
        comment_count = data["data"]["comment_count"]
        likes_count = data["data"]["digg_count"]
        play_count = data["data"]["play_count"]
        share = data["data"]["share_count"]
        username = data["data"]["author"]["unique_id"]
        avatarr = data["data"]["author"]["avatar"]
        cover = data["data"]["cover"]
        video_play = data["data"]["play"]

        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp_file:
            temp_file_name = temp_file.name

            async with aiohttp.ClientSession() as session:
                async with session.get(video_play) as resp:
                    if resp.status == 200:
                        temp_file.write(await resp.read())
                    else:
                        return await utils.send_error(
                            ctx, "Error retrieving **video**"
                        )

        new_file_name = f"kyos_{username}.mp4"
        os.rename(temp_file_name, new_file_name)

        bot_avatar = (
            ctx.guild.me.display_avatar.url
            if ctx.guild and ctx.guild.me
            else None
        )

        em = discord.Embed(
            description=(
                f"It was created <t:{created}> (<t:{created}:R>)\n"
                f"↪ **Plays:** {play_count:,}\n"
                f"↪ **Likes:** {likes_count:,}\n"
                f"↪ **Shares:** {share:,}\n"
                f"↪ **Comments:** {comment_count:,}\n"
                f"↪ **Downloads:** {download_count:,}\n"
                f"↪ **[Jump to video]({video_play})** ↩"
            ),
            color=discord.Color.dark_gray(),
        )

        em.set_author(
            name=username,
            url=f"https://tiktok.com/@{username}",
            icon_url=avatarr,
        )
        em.set_image(url=cover)
        em.set_footer(text="kyos", icon_url=bot_avatar)
        em.timestamp = ctx.message.created_at

        await ctx.send(embed=em, file=discord.File(new_file_name))
        os.remove(new_file_name)
    
    @commands.command(aliases=["tr"], description='Translate some text', usage='premium', brief='language, message')
    @utils.server_premium()
    @commands.cooldown(2, 16, commands.BucketType.member)
    async def translate(self, ctx: commands.Context, language: str, *, message: str = None):
        if language is None:
            return await utils.send_error(ctx, "Please provide a **language** to translate to.")
        
        if message is None and ctx.message.reference:
            referenced_message = await ctx.channel.fetch_message(ctx.message.reference.message_id)
            if len(referenced_message.content) <= 300:
                message = referenced_message.content
            else:
                return await utils.send_error(ctx, "The message you're replying to is over 300 characters.")

        if not message:
            return await utils.send_error(ctx, "Please provide a **message** to translate or reply to a message.")

        try:
            translator = GoogleTranslator(source="auto", target=language.lower())
            translated = await asyncio.to_thread(translator.translate, message)
            embed = discord.Embed(
                color=discord.Color.dark_gray(),
                description=f"**Original message:** {message}\n**{language.capitalize()} translation:** {translated}",
            )
            await ctx.send(embed=embed)

        except LanguageNotSupportedException:
            await utils.send_error(ctx, f"Unsupported **language** (`{language}`).")

    @commands.hybrid_command(name="8ball", brief='question', help='```Syntax: 8ball (question)```', usage='none')
    @commands.cooldown(2, 8, commands.BucketType.member)
    async def eightball(self, ctx: commands.Context, *, question: str):
        if len(question) >= 100:
            return await utils.send_error(ctx, f"**question** must be **100** characters or less")
        await ctx.reply(embed=discord.Embed(description=f"**{question}{'?' if not question.endswith('?') else ''}**\n**8ball response:** {random.choice(['yes', 'no', 'never', 'most likely', 'absolutely', 'absolutely not', 'of course not'])}", color=discord.Color.dark_gray())
        )

    @commands.command(
        description="Shows information on an anime",
        brief="anime",
        help='```Syntax: anime (anime name)\nExample: anime 11eyes```',
        usage='send_messages',
        aliases=["ani"],
    )
    @commands.guild_only()
    @commands.cooldown(1, 9, commands.BucketType.guild)
    async def anime(self, ctx, *, query):
        try:
            embed = discord.Embed(
                description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Searching for anime: **{query}...**", 
                colour=discord.Color.dark_gray()
            )
            message = await ctx.reply(embed=embed)
            anime = animec.Anime(query)
        except:
            await message.delete()
            return await utils.send_error(ctx, f"no **anime** was found with the name **{query}**")

        try:
            genres = ', '.join(anime.genres)

            embed = discord.Embed(
                title=anime.title_english if anime.title_english else anime.title_jp,
                url=anime.url,
                description=f"**Description:** {anime.description[:500]}...",
                colour=discord.Color.light_grey(),
            )
            nsfw = anime.is_nsfw()
            embed.add_field(
                name="Anime Information",
                value=f"""**Genres:** {genres}
**Aired:** {anime.aired}
**Episodes:** {anime.episodes}
**NSFW:** {'Yes' if nsfw == True else 'No'}
**Status:** {anime.status}
**Favorites:** {anime.favorites}
**Rating:** {anime.rating}
**Rank:** {anime.ranked}""",
                inline=False
            )
            embed.set_thumbnail(url=anime.poster)
            embed.set_author(
                name=ctx.author.display_name, icon_url=ctx.message.author.avatar.url
            )
            embed.set_footer(text='Information provided by: Myanimelist', icon_url="https://appcheck.mobilsicher.de/wp-content/uploads/2022/06/zVwzSU7ozKU0x78V7zYWDw2XFjgGsBBJA_qIJQXAFnS1R3VemFbpdaV9Bm3zOTTHvXw.png")
            
            await message.delete()
            await ctx.reply(embed=embed)
        except Exception as e:
            print(e)
        
async def setup(bot):
    await bot.add_cog(funmisc(bot))
