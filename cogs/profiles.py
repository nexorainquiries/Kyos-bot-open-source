from kyos_core import confirm as cop_is_gae
import discord
from http import client
from discord.ext import commands
import typing
from builtins import bot
import pytz
from helpers.ctxpaginator import Paginator 
import asyncio
from kyos_core.badges import *
import datetime
from kyos_core import utils as utils
from _db_initiator import db
from discord.ext import tasks
import humanfriendly
from datetime import timedelta
from helpers.context import Context

from kyos_core.lastfm_embed import *


def get_parts(params):
    params = params.replace("{embed}", "")
    return [p[1:][:-1] for p in params.split("$v")]

def embed_replacement(self, user: discord.Member, params: str = None, badges = 'None'):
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
        if "{invisible}" in params:
            params = params.replace("{invisible}", "2f3136")
        if "{botcolor}" in params:
            params = params.replace("{botcolor}", "7b90d5")
        if "{guild.icon}" in params:
            if user.guild.icon:
                params = params.replace("{guild.icon}", user.guild.icon.url)
            else:
                params = params.replace("{guild.icon}", "https://none.none")
        if "{badges}" in params:
            params = params.replace("{badges}", badges)
        return params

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

class profiles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.profile_db = db['profiles']
        self.profffff = set()  

    
        
    @commands.group(invoke_without_command=True, name='profile', aliases=['prof', 'profiles'], brief='subcommand', help='```Syntax: profile (subcommand) (arguments)\nExample: profile view @kapo```', description='Manage, view, and edit customised profiles')
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def profiles(self, ctx: Context):
        if ctx.invoked_subcommand is None:
            return await ctx.send(embed=discord.Embed(description=f"<:profiles:1319508846049493002> {ctx.author.mention}: To view the **profile** commands, click **[here](https://kyosbot.xyz/commands/)**", color=discord.Color.yellow()))
    
    @profiles.command(name='create', description='Create your profile', help='```Syntax: profile create (embed code)```', brief='embed code', usage='premium', aliases=['new', 'cr', 'crea'])
    @utils.premium_only()
    @commands.cooldown(1, 6, commands.BucketType.user)
    async def profiles_cr(self, ctx: Context, *, embedcode: str) -> discord.Message:
        blacklisted = ['nigger', 'giveaway', 'boosting', 'boosts', 'hacker', 'hacking', 'hack', 'accounts', 'n1tro']
        if any(word in embedcode for word in blacklisted):
            return await utils.send_error(ctx, f"Your **embed code** contains **blacklisted content.** Please fix this.")
        if len(embedcode) > 650:
            return await utils.send_error(ctx, f"**Embed code** too large ({embedcode}/650)")
        msg = await ctx.send(embed=discord.Embed(description=f"⚠️ {ctx.author.mention}: Are you sure you'd like to **set** your profile? It will clear any existing badges", color=discord.Color.dark_gray()))

        async def confirm():
            await self.profile_db.update_one({"user_id": ctx.author.id}, {"$set": {"code": embedcode, "badges": ""}}, upsert=True)
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Successfully inserted your new profile. You may view it using **{ctx.prefix}profile view**", color=discord.Color.green()))

        async def cancel():
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Cancelled**", color=discord.Color.dark_gray()))

        confirmed = await cop_is_gae.confirm(self, ctx, msg)
        if confirmed:
            await confirm()
        else:
            await cancel()
    
    @profiles.command(name='view', description='Lookup a profile', help='```Syntax: profile view (member)\nExample: profile view @kapo```', aliases=['lookup', 'v'], brief='member')
    @commands.cooldown(1, 8, commands.BucketType.user)
    async def profiles_view(self, ctx: Context, member: discord.Member = None) -> discord.Message:
        if member is None:
            member = ctx.author
        rr = await self.profile_db.find_one({"user_id": member.id})
        if rr is None:
            return await utils.send_error(ctx, f"No profile found for **{member.name}**")
    
        badg = rr.get("badges")
        if badg is None: 
            member_badges = member.badges if isinstance(member.badges, list) else []
            badg = ", ".join(member_badges) if member_badges else "No badges"

        replace = embed_replacement(self, member, rr.get("code"), badg)
        x = await to_object(replace)
        return await ctx.send(**x)
    
    @profiles.command(name='code', description='View your profile embed code', help='```Syntax: profile code```', aliases=['cd'], brief='none')
    @utils.premium_only()
    @commands.cooldown(1, 8, commands.BucketType.user)
    async def profiles_code(self, ctx: Context) -> discord.Message:

        rr = await self.profile_db.find_one({"user_id": ctx.author.id})
        if rr is None:
            return await utils.send_error(ctx, f"No profile found for **{ctx.author.display_name}**")
    

        return await utils.send_blurple(ctx, f"Successfully received your **profile embed code:**\n```{rr.get("code")}```")
    
    @profiles.command(name='badges', description='Set your badges', help='```Syntax: profile badges (badges)```', brief='badges', usage='premium')
    @commands.cooldown(1, 60, commands.BucketType.user)
    @utils.premium_only()
    async def profiles_badges(self, ctx: Context, *, badges):
        rr = await self.profile_db.find_one({"user_id": ctx.author.id})
        if rr is None:
            return await utils.send_error(ctx, f"No profile found for **{ctx.author.display_name}**")
        await self.profile_db.update_one({"user_id": ctx.author.id}, {"$set": {"badges": badges}})
        return await utils.send_blurple(ctx, f"Updated your **profile badges**")
    
    @profiles.command(name='remove', description='Delete your profile', help='```Syntax: profile delete```', brief='none', usage='premium', aliases=['del', 'delete', 'rem', 'rmv'])
    @utils.premium_only()
    @commands.cooldown(1, 60, commands.BucketType.user)
    async def profiles_delete(self, ctx: Context):
        await self.profile_db.delete_many({"user_id": ctx.author.id})
        return await utils.send_blurple(ctx, f"Deleted any profiles linked to **{ctx.author.display_name}**")
        
    
    
async def setup(bot):
    await bot.add_cog(profiles(bot))