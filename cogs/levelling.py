import yarl
from kyos_core import confirm as cop_is_gae
import discord, math
from discord.ext import commands
import random
def shorten(value: str, length: int = 20) -> str:
    if len(value) > length:
        value = value[: length - 2] + (".." if len(value) > length else "").strip()

    return value
  
def validator(text: str, max_len: int, error: str):
        if len(text) >= max_len:
            raise commands.BadArgument(error)
          
def ordinal(num: int) -> str:
        """Convert from number to ordinal (10 - 10th)"""
        numb = str(num)
        if numb.startswith("0"):
            numb = numb.strip("0")
        if numb in ["11", "12", "13"]:
            return numb + "th"
        if numb.endswith("1"):
            return numb + "st"
        elif numb.endswith("2"):
            return numb + "nd"
        elif numb.endswith("3"):
            return numb + "rd"
        else:
            return numb + "th"
          

def shorten(value: str, length: int = 20) -> str:
    if len(value) > length:
        value = value[: length - 2] + (".." if len(value) > length else "").strip()

    return value

SCAM_PATTERNS = [
    r"discord\.gg/[a-zA-Z0-9]+",  # Discord invite links
    r"discord\.com/invite/[a-zA-Z0-9]+",
    r"free nitro", r"claim your nitro", r"nitro giveaway", 
    r"steam gift", r"discord gift", r"get free", 
    r"crypto giveaway", r"airdrop", r"claim your reward",
    r"verify your account", r"click here to win", r"earn money fast"
]


def is_url(text: str, parameter: str):
        regex = r"(?i)\b((?:https?://|www\d{0,3}[.]|[a-z0-9.\-]+[.][a-z]{2,4}/)(?:[^\s()<>]+|\(([^\s()<>]+|(\([^\s()<>]+\)))*\))+(?:\(([^\s()<>]+|(\([^\s()<>]+\)))*\)|[^\s`!()\[\]{};:'\".,<>?«»“”‘’]))"
        if not re.search(regex, text):
            raise commands.BadArgument(
                f"The **{parameter}** parameter got an invalid url"
            )
            
def get_parts(params):
    params = params.replace("{embed}", "")
    return [p[1:][:-1] for p in params.split("$v")]
import typing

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
      
def get_progress(xp, level):
  corner_black_left = "<:white_lr:1338166942145708196>"
  black = "<:white_1:1338166940933554176>"
  corner_black_right = "<:white_rr:1338166943965909043>" 
  corner_white_left = "<:blue_lr:1338166938404261999>"
  white = "<:blue_1:1338166937099964517>"
  corner_white_right = "<:blue_rr:1338166939649835088>"
  xp_end = math.floor(5 * math.sqrt(level) + 50 * level + 30)
  percentage = xp/xp_end * 100 
  if percentage < 10: 
    rest = ""
    for _ in range(8):
      rest = rest + black 
    return corner_black_left + rest + corner_black_right
  elif percentage > 10 and percentage < 20: 
      return corner_white_left + white + black + black + black + black + black + black + black + corner_black_right
  elif percentage > 20 and percentage < 30: 
    rest = ""
    rest2 = ""
    for _ in range(6): 
       rest = rest + black 
    for _ in range(2):         
      rest2 = rest2 + white

    return corner_white_left + rest2 + rest + corner_black_right
  elif percentage > 30 and percentage < 40: 
    rest = ""
    rest2 = ""
    for _ in range(5): 
       rest = rest + black 
    for _ in range(3):         
      rest2 = rest2 + white

    return corner_white_left + rest2 + rest + corner_black_right   
  elif percentage > 40 and percentage < 50:
    rest = ""
    rest2 = ""
    for _ in range(4): 
       rest = rest + black 
    for _ in range(4):         
      rest2 = rest2 + white

    return corner_white_left + rest2 + rest + corner_black_right      
  elif percentage > 50 and percentage < 60: 
    rest = ""
    rest2 = ""
    for _ in range(3): 
       rest = rest + black 
    for _ in range(5):         
      rest2 = rest2 + white

    return corner_white_left + rest2 + rest + corner_black_right  
  elif percentage > 60 and percentage < 70: 
    rest = ""
    rest2 = ""
    for _ in range(2): 
       rest = rest + black 
    for _ in range(6):         
      rest2 = rest2 + white

    return corner_white_left + rest2 + rest + corner_black_right    
  elif percentage > 70 and percentage < 80: 
    rest = ""
    for _ in range(7): 
      rest = rest + white 
    return corner_white_left + rest + black + corner_black_right      
  elif percentage > 80 and percentage < 90: 
    rest = ""
    for _ in range(8):
      rest = rest + white 
    return corner_white_left + rest + corner_black_right
  elif percentage > 90: 
    rest = ""
    for _ in range(8):
      rest = rest + white 
    return corner_white_left + rest + corner_white_right  
  return "N/A"  

import discord
from discord.ext import commands
from motor.motor_asyncio import AsyncIOMotorClient
import math
import contextlib
from aiocache import SimpleMemoryCache
import discord, re, aiohttp, io
from discord.ext import commands
import kyos_core.exceptions as exceptions
import kyos_core.utils as utils, math, asyncio
from _db_initiator import db
import datetime
import kyos_core.lastfm_embed as LFMEmbed
from kyos import bot
from helpers.context import Context

def embed_replacement(user, newlevel, oldlevel, params: str = None):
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
                "{guild.count.format}", ordinal(len(user.guild.members))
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
                ordinal(user.guild.premium_subscription_count),
            )
        if "{guild.booster_count.format}" in params:
            params = params.replace(
                "{guild.booster_count.format}",
                ordinal(len(user.guild.premium_subscribers)),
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

        if "{new.level}" in params:
          params = params.replace("{new.level}", str(newlevel))
          
        if "{old.level}" in params:
          params = params.replace("{old.level}", str(oldlevel))
          
        return params
      
class Leveling(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.cooldown = commands.CooldownMapping.from_cooldown(2, 5, commands.BucketType.member)
        self.db = db['levels']
        self.udb = db['userlevels']
        self.eco_db = db['economy']
        self.cache = SimpleMemoryCache()

    async def get_ratelimit(self, message: discord.Message):
        bucket = self.cooldown.get_bucket(message)
        return bucket.update_rate_limit()

    async def get_guild_settings(self, guild_id: int):
        cached_data = await self.cache.get(f"guild_settings:{guild_id}")
        if cached_data:
            return cached_data
        
        guild_data = await self.db.find_one({"guild_id": guild_id})
        if not guild_data:
            return None
        await self.cache.set(f"guild_settings:{guild_id}", guild_data, ttl=300) 
        return guild_data
    
    @commands.Cog.listener()
    async def on_reaction_add(self, reaction: discord.Reaction, user: discord.Member):
        if user.bot or reaction.message.guild is None:
            return

        guild_id = reaction.message.guild.id
        guild_data = await self.get_guild_settings(guild_id)
        
        if not guild_data or guild_data.get("locked", True) or not guild_data.get("reactions", False):
            return
        
        user_data = await self.udb.find_one({"guild_id": guild_id, "author_id": user.id})
        if not user_data:
            await self.udb.insert_one({"guild_id": guild_id, "author_id": user.id, "level": 1, "exp": 1, "total_xp": 1})
            return

        if await self.get_ratelimit(reaction.message):
            return 

        xp_multiplier = float(guild_data.get("xp_multiplier", 1.0))
        base_xp = 1
        gained_xp = round(base_xp * xp_multiplier, 2) 

        exp = user_data["exp"] + gained_xp
        total_xp = user_data["total_xp"] + gained_xp
        level = user_data["level"]
        msggg = guild_data["message"]
        xp_needed = math.floor(5 * math.sqrt(level) + 50 * level + 30)

        if exp >= xp_needed:
            level += 1
            exp = 0
            msg = embed_replacement(user, level, level-1, msggg)

            destination = guild_data.get("destination", "channel")
            curr = guild_data.get("currency", False)
            if destination == "channel":
                if curr:
                    await self.eco_db.update_one({"user_id": user.id}, {"$inc": {"balance": random.randint(300, 11000)}}, upsert=True)
                channel = reaction.message.guild.get_channel(guild_data.get("channel_id")) or reaction.message.channel
                await channel.send(**await to_object(msg))
            elif destination == "current":
                if curr:
                    await self.eco_db.update_one({"user_id": user.id}, {"$inc": {"balance": random.randint(300, 11000)}}, upsert=True)
                await reaction.message.channel.send(**await to_object(msg))
            elif destination == "dms":
                if curr:
                    await self.eco_db.update_one({"user_id": user.id}, {"$inc": {"balance": random.randint(300, 11000)}}, upsert=True)
                try:
                    await user.send(**await to_object(msg))
                except:
                    pass

        await self.udb.update_one(
            {"guild_id": guild_id, "author_id": user.id},
            {"$set": {"exp": exp, "total_xp": total_xp, "level": level}}
        )
        
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.guild is None or message.author.bot:
            return

        try:
            pref = self.bot.prefix_cache[message.guild.id]
        except KeyError:
            pref = ','

        if message.content.startswith(pref):
            return  

        guild_data = await self.get_guild_settings(message.guild.id)
        if not guild_data:
            return

        user_data = await self.udb.find_one({"guild_id": message.guild.id, "author_id": message.author.id})
        if not user_data:
            await self.udb.insert_one({"guild_id": message.guild.id, "author_id": message.author.id, "level": 1, "exp": 2, "total_xp": 2})
            return

        if guild_data.get("locked", True):
          return 
        
        xp_multiplier = float(guild_data.get("xp_multiplier", 1.0))

        base_xp = 2

        gained_xp = round(base_xp * xp_multiplier, 2) 

        exp = user_data["exp"] + gained_xp
        total_xp = user_data["total_xp"] + gained_xp
        level = user_data["level"]
        msggg = guild_data["message"]
        try:
            level = int(user_data.get("level", 1))
        except (ValueError, TypeError):
            level = 1

        if level < 1:
            level = 1

        xp_needed = math.floor(5 * math.sqrt(level) + 50 * level + 30)

        if exp >= xp_needed:
            level += 1
            exp = 0
            msg = embed_replacement(message.author, level, level-1, msggg)
            curr = guild_data.get("currency", False)
            
            if guild_data.get("destination", "channel") == "channel":
              if curr:
                await self.eco_db.update_one({"user_id": message.author.id}, {"$inc": {"balance": random.randint(300, 11000)}}, upsert=True)
              channel = message.guild.get_channel(guild_data.get("channel_id")) or message.channel
              await channel.send(**await to_object(msg))
            elif guild_data.get("destination", "channel") == "current":
              if curr:
                await self.eco_db.update_one({"user_id": message.author.id}, {"$inc": {"balance": random.randint(300, 11000)}}, upsert=True)
              channel = message.channel
              await channel.send(**await to_object(msg))
              
            elif guild_data.get("destination") == "dms":
                if curr:
                    await self.eco_db.update_one({"user_id": message.author.id}, {"$inc": {"balance": random.randint(300, 11000)}}, upsert=True)
                try:
                    await message.author.send(**await to_object(msg))
                except:
                    pass

        await self.udb.update_one(
            {"guild_id": message.guild.id, "author_id": message.author.id},
            {"$set": {"exp": exp, "total_xp": total_xp, "level": level}}
        )

    @commands.command(
        name='setlevel', 
        aliases=['slvl'], 
        description="Set a member's level correctly (adjusting XP accordingly).", 
        usage="administrator", 
        help="```Syntax: setlevel (member) (level)\nExample: setlevel @kapo 50```", 
        brief="member, level"
    )
    @utils.premium_only()
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 8, commands.BucketType.member)
    async def setlevel(self, ctx: Context, member: discord.Member, new_level: int):
        if new_level < 1:
            return await utils.send_issue(ctx, "Level must be **1 or higher**.")

        guild_id = ctx.guild.id
        user_data = await self.udb.find_one({"guild_id": guild_id, "author_id": member.id})

        if not user_data:
            return await utils.send_issue(ctx, f"No **levelling data** found for **{member.name}**")

        current_level = user_data["level"]
        total_xp = user_data["total_xp"]

        def xp_for_level(lvl: int) -> int:
            if lvl < 1:
                return 0
            return math.floor((25 * lvl * (lvl + 1)) + (50 * lvl * (lvl + 1) / 2) + (30 * lvl))

        new_total_xp = xp_for_level(new_level)
        new_exp = 0

        await self.udb.update_one(
            {"guild_id": guild_id, "author_id": member.id},
            {"$set": {"level": new_level, "exp": new_exp, "total_xp": new_total_xp}}
        )

        xp_gain = new_total_xp - total_xp
        return await utils.send_blurple(ctx, f"Set **{member.name}'s** level to `{new_level}` with a `{xp_gain:,}` **XP gain**")


    @commands.command(
        name='givexp',
        aliases=['addxp', 'xpadd', 'gxp'],
        description="Give a member XP",
        usage="administrator",
        help="```Syntax: givexp (member) (amount)\nExample: givexp @kapo 500```", 
        brief="member, amount"
    )
    @utils.premium_only()
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 8, commands.BucketType.member)
    async def givexp(self, ctx: Context, member: discord.Member, amount: int):
        if amount < 1:
            return await utils.send_issue(ctx, "XP amount must be **1 or higher**.")

        guild_id = ctx.guild.id
        user_data = await self.udb.find_one({"guild_id": guild_id, "author_id": member.id})

        if not user_data:
            return await utils.send_issue(ctx, f"No **levelling data** found for **{member.name}**")

        level = user_data["level"]
        exp = user_data["exp"]
        total_xp = user_data["total_xp"]

        xp_needed = math.floor(5 * math.sqrt(level) + 50 * level + 30)

        if exp + amount >= xp_needed:
            amount = xp_needed - exp  

        if amount == 0:
            return await utils.send_issue(ctx, f"**{member.name}** already has the max XP for their **current level**")

        new_exp = exp + amount
        new_total_xp = total_xp + amount

        await self.udb.update_one(
            {"guild_id": guild_id, "author_id": member.id},
            {"$set": {"exp": new_exp, "total_xp": new_total_xp}}
        )

        return await utils.send_blurple(ctx, f"Gave `{amount:,}` XP to **{member.name}** (updated xp: `{new_exp}/{xp_needed}`)")


    @commands.command(name='rank', aliases=['rnk', 'levelview'], description="Check any member's rank", usage="none", help='```Syntax: rank (member)```', brief='member')
    @commands.cooldown(2, 8, commands.BucketType.member)
    async def rank(self, ctx: Context, member: discord.Member = None):
        guild_data = await self.get_guild_settings(ctx.guild.id)
        if not guild_data:
            return await utils.send_issue(ctx, f"No **levelling data** found for this guild")
          
        member = member or ctx.author

        people = self.udb.find({"guild_id": ctx.guild.id})

        sorted_people = sorted(await people.to_list(length=999), key=lambda person: person['level'], reverse=True)
        rank_position = next((i for i, person in enumerate(sorted_people, start=1) if person['author_id'] == member.id), None)
        user_data = await self.udb.find_one({"guild_id": ctx.guild.id, "author_id": member.id})
        if not user_data:
            return await utils.send_issue(ctx, f"No **levelling data** found for **{member.name}**")

        
        
        level = user_data["level"]
        exp = user_data["exp"]
        tot = user_data["total_xp"]
        xp_needed = math.floor(5 * math.sqrt(level) + 50 * level + 30)
        percentage = int(exp / xp_needed * 100)

        
        embed = discord.Embed(
            color=discord.Color.dark_gray(),
        )
        
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        
        embed.add_field(name="Level", value=f"{level}", inline=True)
        embed.add_field(name="Server Rank", value=f"#{rank_position} out of {len(sorted_people)}", inline=True)
        embed.add_field(name="XP", value=f"{exp:,}**/**{xp_needed:,}", inline=True)
        embed.add_field(name=f"Progres ({percentage}%)", value=f"{get_progress(exp, level)}", inline=False)
        embed.set_thumbnail(url=member.avatar if member.avatar else None)
        embed.set_footer(text=f"Total XP: {tot:,}")
        embed.timestamp = ctx.message.created_at
        
        await ctx.reply(
            content=f"{'Levelling has been **disabled** by administrators in this server.' if guild_data.get('locked', True) else ''}", 
            embed=embed
        )




    @commands.group(name='level', description='Configure the levelling module', aliases=['levels', 'levelling'], help='```Syntax: level (subcommand)\nExample: level lock```', invoke_without_command=True)
    async def level(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            print(e) 

    @level.command(name='currency', aliases=['cur', 'money', 'cash'], description='Toggle currency rewards', usage='administrator', brief='toggle', help='```Syntax: level currency (toggle)\nExample: level currency on```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    async def level_currency(self, ctx: Context, toggle: typing.Literal["on", "off"]):
        guild_id = ctx.guild.id
        cache_key = f"guild_settings:{guild_id}"
        cached_data = await self.cache.get(cache_key)
        if not cached_data:
            return await utils.send_issue(ctx, "Levelling is **already** disabled or no **data** has been found!")
        
        new_value = toggle == "on"
        cached_data["currency"] = new_value
        await self.cache.set(cache_key, cached_data, ttl=300)
        await self.db.update_one({"guild_id": guild_id}, {"$set": {"currency": True if toggle =='on' else False}})
        return await utils.send_blurple(ctx, f"{'Now **giving** currency for **level ups**' if toggle =='on' else '**No longer** giving currency for **level ups**'}")
    
    @level.command(name='disable', aliases=['wipe', 'turnoff'], description="Disable the leveling system", usage="server owner", brief='none', help='```Syntax: level disable```')
    @utils.server_owner()
    @commands.cooldown(1, 120, commands.BucketType.member)
    async def toggle(self, ctx: Context):
      cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
      if cached_data:
        await self.cache.delete(f"guild_settings:{ctx.guild.id}")
      else:
        return await utils.send_issue(ctx, f"Levelling is **already** disabled or no **data** has been found!")
      yes = discord.Embed(description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: Are you sure you want to disable the levelling system? This will wipe **all levelling data** and cannot be reverted.", color=discord.Color.dark_gray())
      msg = await ctx.send(embed=yes)
      yes2 = discord.Embed(description=f"<a:kyos_loading:1221900467135582331>: Initiating...", color=discord.Color.dark_gray())
      async def confirm():
          msgg = await msg.edit(view=None, embed=yes2)
          rows = []
          content = discord.Embed(description = f"<:check:1340315223055269909> {ctx.author.mention}: Disabled **and** cleared levelling in this server.", color=discord.Color.dark_gray())
          await self.udb.delete_many({"guild_id": ctx.guild.id})
          await self.db.delete_many({"guild_id": ctx.guild.id})
          await msgg.edit(embed=content)
          
          

      async def cancel():
          no = discord.Embed(description=f"<:cross:1340315221499187321> {ctx.author.mention}: **Cancelled** process", color=discord.Color.dark_gray())
          await msg.edit(view=None, embed=no)
          pass

      confirmed:bool = await cop_is_gae.confirm(self, ctx, msg)
      if confirmed:
          await confirm()
      else:
          await cancel()
    
    @level.command(name='enable', aliases=['turnon', 'on'], description="Enable the leveling system", usage="server owner", brief='none', help='```Syntax: level enable```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 120, commands.BucketType.member)
    async def toggleon(self, ctx: Context):
      cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
      if cached_data:
        return await utils.send_issue(ctx, f"Levelling is **already** enabled ")
      await self.db.insert_one({"guild_id": ctx.guild.id, "xp_multiplier": 1.0, "destination": "current", "currency": False, "ignored": [], "locked": False, "reactions": False,  "message": "{embed}$v{content: Congratulations {user.mention}, you've leveled up the level `{new.level}`!}"})
      return await utils.send_blurple(ctx, f"**Enabled** levelling system - `{ctx.prefix}level lock` to lock it")
    
    @level.command(name='reactions', aliases=['rr', 'rcts', 'react'], description='Toggle reaction xp tracking', usage='premium', brief='toggle', help='```Syntax: level reactions (toggle)\nExample: level reactions on```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    @utils.server_premium()
    async def level_reactions(self, ctx: Context, toggle: typing.Literal["on", "off"]):
        guild_id = ctx.guild.id
        cache_key = f"guild_settings:{guild_id}"
        cached_data = await self.cache.get(cache_key)
        if not cached_data:
            return await utils.send_issue(ctx, "Levelling is **already** disabled or no **data** has been found!")
        
        new_value = toggle == "on"
        cached_data["reactions"] = new_value
        await self.cache.set(cache_key, cached_data, ttl=300)
        await self.db.update_one({"guild_id": guild_id}, {"$set": {"reactions": True if toggle =='on' else False}})
        return await utils.send_blurple(ctx, f"{'Now **giving** xp for reactions' if toggle =='on' else '**No longer** giving xp for reactions'}")
    
    @level.command(name='settings', aliases=['config', 'cfg', 'sttngs', 'configuration'], description='View the levelling settings', brief='none', usage='manage guild', help='```Syntax: level settings```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    async def level_settings(self, ctx: Context):
        guild_id = ctx.guild.id
        cache_key = f"guild_settings:{guild_id}"
        cached_data = await self.cache.get(cache_key)
        if not cached_data:
            return await utils.send_issue(ctx, "Levelling is **already** disabled or no **data** has been found!")
        
        onn = '<:check:1340315223055269909>'
        offf = '<:cross:1340315221499187321>'
        def des(dest):
            if dest == 'dms':
                return 'Direct Messages'
            elif dest =='channel':
                return 'Channel'
            elif dest == 'current':
                return 'Current Channel'
            elif dest == 'off':
                return 'Disabled'
            
        embed = discord.Embed(title='Levelling Settings', description=f'Levelling is {'**unlocked**' if not cached_data.get("locked") else '**locked**'} in this server', color=discord.Color.dark_gray(), timestamp=ctx.message.created_at)
        embed.add_field(name='General', value=f"**Reactions:** {onn if cached_data.get("reactions") else offf}\n**Multiplier:** `{cached_data.get("xp_multiplier")}`\n**Message Mode:** {des(cached_data.get("destination"))}\n**Level up message:** {shorten(cached_data.get("message"), 70)}\n**Destination Channel:** {f'<#{cached_data.get("channel_id")}>' if cached_data.get("channel_id") else 'N/A'}\n**Currency Gain:** {'<:check:1340315223055269909>' if cached_data.get('currency') else '<:cross:1340315221499187321>'}", inline=False)
        return await ctx.send(embed=embed)
    
    @level.group(invoke_without_command=True, name='ignore', aliases=['ign', 'igno'], description='Ignore a channel from receiving xp', usage='manage guild', brief='channel', help='```Syntax: level ignore (channel)\nExample: level ignore #bot-commands```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    async def level_ignore(self, ctx: Context, channel: typing.Union[discord.TextChannel, str]):
        if not isinstance(channel, discord.TextChannel) and channel != 'all':
            return await utils.send_issue(ctx, f"Invalid **channel** argument passed!")
        
        guild_id = ctx.guild.id
        cache_key = f"guild_settings:{guild_id}"
        
        cached_data = await self.cache.get(cache_key)
        if not cached_data:
            return await utils.send_issue(ctx, "Levelling is **already** disabled or no **data** has been found!")
        
        if isinstance(channel, str) and channel.lower() == 'all':
            ignored_channel_ids = [c.id for c in ctx.guild.text_channels]
            await self.db.update_one({"guild_id": guild_id}, {"$push": {"ignored": {"$each": ignored_channel_ids}}})
            cached_data["ignored"].extend(ignored_channel_ids)
            await self.cache.set(cache_key, cached_data, ttl=300)
            return await utils.send_blurple(ctx, f"No longer **giving** XP gain in `{len(ignored_channel_ids)}` **text channels**")
        
        if "ignored" not in cached_data:
            cached_data["ignored"] = []
        
        if channel.id not in cached_data["ignored"]:
            cached_data["ignored"].append(channel.id)
            await self.db.update_one({"guild_id": guild_id}, {"$push": {"ignored": channel.id}})
            action = f"No longer **giving** XP gain in {channel.jump_url}"
        else:
            cached_data["ignored"].remove(channel.id)
            await self.db.update_one({"guild_id": guild_id}, {"$pull": {"ignored": channel.id}})
            action = f"Now **giving** XP gain in {channel.jump_url}"

        await self.cache.set(cache_key, cached_data, ttl=300)

        return await utils.send_blurple(ctx, action)


    @level_ignore.command(name='view', aliases=['list', 'ls', 'viewall'], description='View the xp ignored channels', brief='none', usage='manage_guild', help='```Syntax: level ignore list```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    async def levelignorelist(self, ctx: Context):
        guild_id = ctx.guild.id
        cache_key = f"guild_settings:{guild_id}"
        
        cached_data = await self.cache.get(cache_key)
        if not cached_data:
            return await utils.send_issue(ctx, "Levelling is **already** disabled or no **data** has been found!")
        
        ss = cached_data.get("ignored", [])
        if len(ss) == 0:
            return await utils.send_issue(ctx, f"No XP gain **ignored** channels found")
        embn = discord.Embed(title='Levelling Ignored', description='\n'.join([f'<#{bb}>' for bb in ss]), timestamp=ctx.message.created_at, color=discord.Color.dark_gray())
        return await ctx.paginate(embn)
    
    @level_ignore.command(name='reset', aliases=['rst', 'removeall', 'remall'], description='Reset xp ignored channels', brief='none', usage='administrator', help='```Syntax: level ignore reset```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    async def levelignorereset(self, ctx: Context):
        guild_id = ctx.guild.id
        cache_key = f"guild_settings:{guild_id}"
        
        cached_data = await self.cache.get(cache_key)
        if not cached_data:
            return await utils.send_issue(ctx, "Levelling is **already** disabled or no **data** has been found!")
        
        cached_data["ignored"] = []
        await self.cache.set(cache_key, cached_data, ttl=300)
        await self.db.update_one({"guild_id": guild_id}, {"$set": {"ignored": []}})
        return await utils.send_blurple(ctx, f"**Reset** XP gain ignored channels")
    
    @level.command(name='message', aliases=['levelup'], description='Set the level up message', usage='manage guild', brief='message', help='```Syntax: level message (message)```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    @utils.server_premium()
    async def lvlup_msg(self, ctx: Context, *, message: str):
      cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
      if not cached_data:
        return await utils.send_issue(ctx, f"Levelling data **not found** in this server!")
      if message == 'view':
          return await utils.send_blurple(ctx, f"Current **level up message** is:\n```{cached_data.get("message")}```")
        
      if any(re.search(pattern, message, re.IGNORECASE) for pattern in SCAM_PATTERNS):
        return await utils.send_issue(ctx, "Your message **contains** prohibited words/links - try again.")
          
      if "{new.level}" not in message and "{old.level}" not in message:
        return await utils.send_issue(ctx, "Message must **contain** one of the following variables: `{new.level}` `{old.level}`")
      if len(message) > 80 and not message.startswith("{embed}"):
        return await utils.send_issue(ctx, f"Message **length** cannot exceed `80` characters!")
      
      await self.db.update_one(
          {"guild_id": ctx.guild.id},
          {"$set": {"message": message}},
          upsert=True
      )
      await self.cache.delete(f"guild_settings:{ctx.guild.id}")
      return await utils.send_blurple(ctx, f"Updated the **level up** message with **{'an embed response' if message.startswith("{embed}") else 'plain text'}**")
      
    @level.command(name='destination', aliases=['msgmode', 'msg', 'messagemode'], description="Set where level up messages will be sent", usage="manage server", brief='destination', help='```Syntax: level destination (destination)\nExample: level destination current```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    async def levelup(self, ctx: Context, destination: str):
        if destination not in ["dms", "channel", "off", "current"]:
            return await utils.send_issue(ctx, f"Invalid **destination** provided - must be either: `dms` `channel` `off` or `current`")
        cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
        if not cached_data:
            return await utils.send_issue(ctx, f"Levelling data **not found** in this server!")
        await self.db.update_one(
            {"guild_id": ctx.guild.id},
            {"$set": {"destination": destination}},
            upsert=True
        )
        new_value = destination
        cached_data["destination"] = new_value
        await self.cache.set(f"guild_settings:{ctx.guild.id}", cached_data, ttl=300)
        def des(dest):
            if dest == 'dms':
                return 'Direct Messages'
            elif dest =='channel':
                return 'Channel'
            elif dest == 'current':
                return 'Current Channel'
            elif dest == 'off':
                return 'Disabled'
        return await utils.send_blurple(ctx, f"**Level up messages** will now be sent to `{des(destination).lower()}`")

    @level.command(
        name='leaderboard',
        aliases=['lb'],
        description='View the rank leaderboard',
        brief='none',
        help='```Syntax: level leaderboard```',
        usage='send_messages'
    )
    @commands.cooldown(2, 12, commands.BucketType.member)
    @commands.guild_only()
    async def level_lb(self, ctx: Context):
        people = self.udb.find({"guild_id": ctx.guild.id})

        sorted_people = sorted(await people.to_list(length=50), key=lambda person: person['level'], reverse=True)

        rows = []
        for person in sorted_people:
            user = self.bot.get_user(person['author_id'])  
            rows.append(f"**{user.name if user else 'Unknown User'}** is level `{person['level']:,}` - **{person['total_xp']:,}XP**")


        embed = discord.Embed(
            title='Rank Leaderboard',
            url='https://discord.gg/h3sUxstPJW',
            description='\n'.join(rows[:10]), 
            timestamp=ctx.message.created_at,
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        
        return await ctx.paginate(embed)
    
    @level.command(name='multiplier', aliases=['sr', 'setrate', 'str'], description='Set the xp multiplier rate', usage='premium', brief='multiplier', help='```Syntax: level setrate (multiplier)\nExample: level setrate 2```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 12, commands.BucketType.member)
    async def level_sr(self, ctx: Context, mutiplier: int):
        if mutiplier <= 1:
            return await utils.send_issue(ctx, f"Multiplier cannot be **greater** or **equal** to `1.0`")
        
        if mutiplier > 3:
            return await utils.send_issue(ctx, f"You can't have a **multiplier** greater than `3`")
        
        cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
        if cached_data:
            await self.db.update_one({"guild_id": ctx.guild.id}, {"$set": {"xp_multiplier": int(mutiplier)}})
            return await utils.send_blurple(ctx, f"Set the **level gain multiplier** to `{int(mutiplier)}`")
        else:
            return await utils.send_issue(ctx, f"No **levelling** data found for this server!")
        

    @level.command(name='lock', description='Lock the level system', brief='none', usage='administrator', help='```Syntax: level lock```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 12, commands.BucketType.member)
    async def level_lock(self, ctx: Context):
      cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
      if cached_data:
        new_value = True
        cached_data["locked"] = new_value
        await self.cache.set(f"guild_settings:{ctx.guild.id}", cached_data, ttl=300)
      else:
        return await utils.send_issue(ctx, f"Levelling is **already** disabled or no **data** has been found!")
      await self.db.update_one({"guild_id": ctx.guild.id}, {"$set": {"locked": True}})
      return await utils.send_blurple(ctx, f"Disabled **levelling** system, use `{ctx.prefix}level unlock` to re-enable")
    
    @level.command(name='unlock', description='Unlock the level system', brief='none', usage='administrator', help='```Syntax: level unlock```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 12, commands.BucketType.member)
    async def level_unlock(self, ctx: Context):
      cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
      if not cached_data.get("locked", False):
        return await utils.send_issue(ctx, f"Levelling is **already** enabled in this server!")
      else:
        await self.db.update_one({"guild_id": ctx.guild.id}, {"$set": {"locked": False}})
        new_value = False
        cached_data["locked"] = new_value
        await self.cache.set(f"guild_settings:{ctx.guild.id}", cached_data, ttl=300)
        return await utils.send_blurple(ctx, f"Enabled **levelling** system, use `{ctx.prefix}level lock` to lock")
    
    
    @level.command(description="Set the channel for level-up messages", usage="manage guild", brief='channel', help='```Syntax: level channel (channel)\nExample: level channel #level-up```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 6, commands.BucketType.member)
    async def channel(self, ctx: Context, *, channel: discord.TextChannel):
        cached_data = await self.cache.get(f"guild_settings:{ctx.guild.id}")
        if not cached_data:
            return await utils.send_issue(ctx, f"Levelling is **disabled** or no **data** has been found!")
        if cached_data.get("destination") != 'channel':
            return await utils.send_issue(ctx, f"**Level up message** destination must be **channel** to use this command - execute `{ctx.prefix}levels destination channel` and retry this command")
        await self.db.update_one(
            {"guild_id": ctx.guild.id},
            {"$set": {"channel_id": channel.id}},
            upsert=True
        )
        new_value = channel.id
        cached_data["channel_id"] = new_value
        await self.cache.set(f"guild_settings:{ctx.guild.id}", cached_data, ttl=300)
        return await utils.send_blurple(ctx, f"**Level up message** destination channel is now {channel.jump_url}")


async def setup(bot):
    await bot.add_cog(Leveling(bot))
