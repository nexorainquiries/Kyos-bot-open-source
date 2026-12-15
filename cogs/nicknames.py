from helpers.context import Context
import discord
import os
from http import client
import random
from discord.ext import commands
import pymongo
import typing
from kyos_core import utils as utils
import difflib
import re
import aiohttp
from itertools import groupby
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from kyos import bot
from funcs import snipe_whitelist
from helpers.ctxpaginator import Paginator
from _db_initiator import *

from discord import (
    ActivityType,
    Colour,
    Embed,
    TextChannel,
    CategoryChannel,
    VoiceChannel,
    Guild,
    Invite,
    ButtonStyle,
    Member,
    Message,
    PartialInviteGuild,
    Permissions,
    Role,
    Spotify,
    Status,
    Streaming,
    User,
    app_commands,
    Interaction,
    TextStyle,
    SelectOption
)

from typing import Sequence, Set
def human_join(seq: list[str], delim: str = ", ", final: str = "or") -> str:
    size = len(seq)
    if size == 0:
        return ""
    if size == 1:
        return seq[0]
    if size == 2:
        return f"{seq[0]} {final} {seq[1]}"
    return delim.join(seq[:-1]) + f" {final} {seq[-1]}"

uri = os.getenv("uri")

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

import datetime
from humanize import precisedelta
def humanize_date(date: datetime.datetime) -> str:
        """
        Humanize a datetime (ex: 2 days ago)
        """

        if date.timestamp() < datetime.datetime.now().timestamp():
            return f"{(precisedelta(date, format='%0.0f').replace('and', ',')).split(', ')[0]} ago"
        else:
            return f"in {(precisedelta(date, format='%0.0f').replace('and', ',')).split(', ')[0]}"

guilds_db_d = db['guilds']
nicknames_db = db['nicknames']

def get_perms(permissions: discord.Permissions):
    if permissions.administrator:
        return ['Administrator']
    wanted_perms = dict({x for x in permissions if x[1] is True} - set(discord.Permissions(521942715969)))
    return [p.replace('_', ' ').replace('guild', 'server').title() for p in wanted_perms]

from discord.ext import tasks

class nicknames(commands.Cog):
    def __init__(self, bot):
        self.bot = bot  
        self.nick_cache = {}
        self.cacheNicknames.start()
         
    @tasks.loop(hours=1)
    async def cacheNicknames(self):
        getDbs = nicknames_db.find({})
       
        self.nick_cache = {}

        for entry in await getDbs.to_list(length=999):
            guild_id = entry['guild_id']
            user_id = entry['user_id']
            nickname = entry['nickname']
         
            if guild_id not in self.nick_cache:
                self.nick_cache[guild_id] = {}

            self.nick_cache[guild_id][user_id] = nickname

    @cacheNicknames.before_loop
    async def before_cachefns(self):
        await self.bot.wait_until_ready()
        
    @commands.command(
        aliases=['fns', 'forcednicknames'],
        description="View your server's forced nicknames.",
        brief='None',
        help="```Syntax: forcednames```",
        usage='manage server'
    )
    @commands.guild_only()
    @utils.guild_perms(manage_guild=True)
    async def forcednames(self, ctx: Context):
        try:
            results_cursor = nicknames_db.find({"guild_id": ctx.guild.id})
            results = await results_cursor.to_list(length=100) 

            if not results:
                return await utils.send_issue(ctx, "No **forced** nicknames found.")
            content = discord.Embed(
                title=f"Forced Nicknames",
                color=discord.Color.dark_gray()
            )
            content.set_author(
                name=ctx.author.display_name,
                icon_url=ctx.author.avatar.url if ctx.author.avatar else None
            )

            rows = [f"<@{result.get('user_id', 'Unknown')}> fned to `{result.get('nickname', 'Unknown')}`" for result in results]

            if not rows:
                return await utils.send_issue(ctx, "No **forced** nicknames found.")
            
            content.timestamp = ctx.message.created_at
            content.description = "\n".join(rows)
    
            await ctx.paginate(content)

        except Exception as e:
            return
            
    @commands.command(
        name='userinfo',
        aliases=['whois', 'uinfo', 'ui'],
        description='Get information about a member',
        help='```Syntax: userinfo (user)\nExample: userinfo @kyos```',
        brief='member'
    )
    @commands.guild_only()
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def userinfo_cmd(
        self, ctx: commands.Context,
        *, member: typing.Union[discord.Member, discord.User, str] = None
    ):
        async with ctx.typing():
            if member is None:
                target = ctx.author
            elif isinstance(member, str):
                choices = {m.name.lower(): m for m in ctx.guild.members}
                match = difflib.get_close_matches(member.lower(), choices, n=1)
                target = choices.get(match[0]) if match else None
            else:
                target = member

            if target is None:
                return await utils.send_issue(ctx,
                    f"I cannot find a **member** with the name **{member}**")

            is_user = isinstance(target, discord.User) and not isinstance(target, discord.Member)

            embed = discord.Embed(color=discord.Color.dark_gray())

            if is_user:
                embed.set_author(name=f"{target.name} ({target.id})")
                embed.set_thumbnail(url=target.avatar.url if target.avatar else None)
            else:
                embed.set_author(
                    name=target.display_name,
                    icon_url=target.display_avatar.url if target.display_avatar else target.default_avatar.url
                )
                embed.set_footer(text=f"{len(target.mutual_guilds)} mutual servers")

            embed.timestamp = ctx.message.created_at

            created = discord.utils.format_dt(target.created_at, style='R')
            if not is_user:
                joined = discord.utils.format_dt(target.joined_at, style='R')
                position = sorted(
                    [m for m in ctx.guild.members if m.joined_at],
                    key=lambda m: m.joined_at
                ).index(target) + 1
                embed.description = (
                    f"{target.mention}, {target.id}\n"
                    f"**Joined** {joined}, **created** {created} and was the **{ordinal(position)}** to join"
                )
            else:
                embed.description = (
                    f"Account creation: {discord.utils.format_dt(target.created_at)} "
                    f"({created})"
                )

            if not is_user and hasattr(target, 'activities'):
                for atype, acts in groupby(target.activities, key=lambda a: a.type):
                    acts = list(acts)
                    if isinstance(acts[0], discord.Spotify):
                        sp = acts[0]
                        line = (
                            f"🎧 **{sp.title}** by *{sp.artists[0]}* "
                            f"— [Listen on Spotify]({sp.track_url})"
                        )
                    elif isinstance(acts[0], discord.Streaming):
                        line = human_join([
                            f"[**{a.name}**]({a.url})" for a in acts
                        ], final="and")
                    elif atype == discord.ActivityType.playing:
                        line = human_join([f"**{a.name}**" for a in acts], final="and")
                    elif atype == discord.ActivityType.watching:
                        line = human_join([f"**{a.name}**" for a in acts], final="and")
                    elif atype == discord.ActivityType.competing:
                        line = (
                            "🏆 Competing in " +
                            human_join([f"**{a.name}**" for a in acts], final="and")
                        )
                    else:
                        continue
                    embed.description += "\n" + line

            if not is_user:
                role_list = [r.mention for r in target.roles if r.name != '@everyone']
                embed.add_field(name="Roles", value=', '.join(role_list[:12]) or 'None')
                perms = get_perms(target.guild_permissions)
                if perms:
                    embed.add_field(name="Notable Permissions", value=', '.join(perms), inline=False)
                if getattr(target, 'banner', None):
                    embed.set_image(url=target.banner.url)

            return await ctx.send(embed=embed)


    @commands.command(
        aliases = ['nickname', 'rename', 'setnick'],
        usage = "Manage nicknames",
        description = "Change a specified users nickname in the server.",
        help = "```Example: setnick @kyos bestbotever```"
    )
    @commands.guild_only()
    @utils.guild_perms(manage_nicknames=True)
    async def nick(self, ctx, member: discord.Member=None, *, nickname: str = None):

        if member == None:
            member == ctx.author
        if member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
            return await utils.send_issue(ctx, f"**{member.name}** is above you on the hierachy")
        else:
            await member.edit(nick=nickname)
            await ctx.message.add_reaction("✅")

    @commands.command(
        aliases = ['rpfp', 'rimage', 'roleicon'],
        usage = 'manage_roles',
        description = 'Change the icon of a specified role.',
        brief = 'role, url',
        help = '```Syntax: role icon (role) <url, emoji, or image>\nExample: role icon https://image.jpg```'
    )
    @utils.guild_perms(manage_roles=True)
    @commands.bot_has_permissions(manage_roles=True)
    async def ricon(self, ctx: commands.Context, role: discord.Role, url: typing.Union[str, discord.PartialEmoji]):
        try:
            if role.position >= ctx.author.top_role.position:
                return await utils.send_issue(ctx, mesage=f"**{role.name}** is higher or equal to your top role, you can't edit it.")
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
                        return await utils.send_blurple(ctx, f"Successfully changed role icon for **{role.name}** to {url}")
        except Exception as e:
            print(e); return await utils.send_issue(ctx, f"Invalid icon. ``Please try {ctx.prefix}help ricon``")

    @commands.command(
        aliases=['fn', 'forcename'],
        description='Force server nickname a user, this is irreversible by the user unless removed by a moderator.',
        help='```Example: fn @kyos thebestbot```',
        brief='member, nickname',
        usage='manage_nicknames'
    )
    @commands.guild_only()
    @commands.cooldown(2, 10, commands.BucketType.user)
    @commands.bot_has_permissions(manage_nicknames=True)
    @utils.guild_perms(manage_nicknames=True, manage_guild=True)
    async def forcenick(self, ctx, member: discord.Member, *, nickname: str = None): 
        if member.top_role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner and member.id != ctx.author.id:
            try:
                return await utils.send_issue(ctx, f"You cannot **force name** that user")
            except (discord.HTTPException, discord.Forbidden):
                return
        elif member == ctx.guild.owner and ctx.author != ctx.guild.owner:
            try:
                return await utils.send_issue(ctx, f"You cannot **force name** that user")
            except (discord.HTTPException, discord.Forbidden):
                return
            
        force_nicked_db = await nicknames_db.find_one({"guild_id": ctx.guild.id, "user_id": member.id})
        if force_nicked_db and force_nicked_db["nickname"] == nickname:
            try:
                return await utils.send_issue(ctx, f"**{member.name}** is already **force named**")
            except (discord.HTTPException, discord.Forbidden):
                return
        elif force_nicked_db and nickname is None:
            try:
                await nicknames_db.delete_many({"guild_id": ctx.guild.id, "user_id": member.id})
                self.cacheNicknames.restart()
                await member.edit(nick=None)
                return await utils.send_blurple(ctx, f"Removed **force name** for **{member.name}**")
            except (discord.HTTPException, discord.Forbidden):
                return
        elif force_nicked_db and force_nicked_db["nickname"] != nickname:
            try:
                await member.edit(nick=nickname)
                await nicknames_db.update_one(
                    {"guild_id": ctx.guild.id, "user_id": member.id},
                    {"$set": {"nickname": nickname}}
                )
                self.cacheNicknames.restart()
                return await utils.send_blurple(ctx, message=f"Now **forcing nickname** onto **{member.name}**")
            except (discord.HTTPException, discord.Forbidden):
                return
        elif not force_nicked_db and nickname is None:
            try:
                return await utils.send_issue(ctx, message=f"**{member.name}** doesn't currently have a **forced nickname**")
            except (discord.HTTPException, discord.Forbidden):
                return
        elif not force_nicked_db:
            try:
                await member.edit(nick=nickname)
                await nicknames_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "nickname": nickname})
                self.cacheNicknames.restart()
                return await utils.send_blurple(ctx, message=f"Now **forcing nickname** onto **{member.name}**")
            except (discord.HTTPException, discord.Forbidden):
                return
    
    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if before.nick == after.nick:
            return
        
        try:

            nickname_db_cmd = self.nick_cache[before.guild.id][before.id]
        except KeyError:
            return

        if nickname_db_cmd and after.nick != nickname_db_cmd:
            try:
                await after.edit(nick=nickname_db_cmd, reason="forced nickname enforcement")
            except (discord.HTTPException, discord.Forbidden):
                return
        
    @commands.hybrid_command(aliases=['ri', 'inforole', 'roleinformation', 'rinfo'],
        usage = 'send_messages',
        description = 'View certain information upon the given role',
        brief = 'role',
        help = '```Syntax: roleinfo (role)\nExample: roleinfo @Moderator```')
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def roleinfo(self, ctx: commands.Context, *, role: typing.Optional[discord.Role] = None):

        if role is None:
            role = ctx.author.top_role

        embed = (
            discord.Embed(
                color=role.color if role.color.value != 0 else discord.Color.dark_gray(),
                title=role.name,
            )
            .set_author(
                name=f" {ctx.author.display_name}",
                icon_url=role.display_icon
                if isinstance(role.display_icon, discord.Asset)
                else ctx.author.avatar if ctx.author.avatar else ctx.guild.me.avatar,
            )
            .add_field(name="⤳ Role ID", value=f"`{role.id}`")
            .add_field(
                name="⤳ Role color",
                value=f"`#{hex(role.color.value)[2:]}`"
                if role.color.value != 0
                else "No color",
            )
            .add_field(
                name="⤳ Created",
                value=f"{discord.utils.format_dt(role.created_at, style='f')} **{humanize_date(role.created_at.replace(tzinfo=None))}**",
                inline=False,
            )
            .add_field(
                name=f"⤳ {len(role.members)} member{'s' if len(role.members) != 1 else ''}",
                value=", ".join([str(m) for m in role.members])
                if len(role.members) < 7
                else f"{', '.join([str(m) for m in role.members][:7])} + {len(role.members)-7} others",
                inline=False,
            )
        )
        embed.timestamp = ctx.message.created_at
        await ctx.send(embed=embed)

    @commands.command(name='serveravatar', aliases=['sav'], description="Get a users server avatar.", usage='None', help='```Example: serveravatar kyos```', brief='member')
    @commands.guild_only()
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def serverav(self, ctx, member: typing.Union[discord.Member, str]=None):
            
        if isinstance(member, str):
            channel=ctx.channel
            mem=[]
            me=member
            members=[m.name.lower() for m in ctx.guild.members]
            closest=difflib.get_close_matches(me, members,n=1, cutoff=0)
            memb=discord.utils.find(lambda m: m.name == closest[0], ctx.guild.members)
            if memb.guild_avatar:
                pass
            else:
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: **{member.name}** doesn't have a **server avatar.**", color=discord.Color.brand_red()))
            await ctx.send(embed=discord.Embed(description=f"[{memb.name}'s serveravatar]({memb.display_avatar.url})", color=discord.Color.blue()).set_image(url=memb.display_avatar.url).set_footer(text=f" {ctx.author.display_name}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None))
        else:
            member = member if member else ctx.author
            if member.guild_avatar:
                pass
            else:
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: **{member.name}** doesn't have a **server avatar.**", color=discord.Color.brand_red()))
            await ctx.send(embed=discord.Embed(description=f"[{member.name}'s serveravatar]({member.display_avatar.url})", color=discord.Color.blue()).set_image(url=member.display_avatar.url).set_footer(text=f" {ctx.author.display_name}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None))
    
    @commands.command(name='banner', description="Show a user's banner.", usage='None', help='```Example: banner @kyos```')
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def banner(self, ctx, user:typing.Union[discord.Member, discord.User]=None):
        footer=f" {ctx.author}"
        user = user or ctx.author
        try:
            user = await self.bot.fetch_user(user.id)
        except:
            pass
        if isinstance(user, str):
            channel=ctx.channel
            mem=[]
            me=user
            members=[m.name() for m in ctx.guild.members]
            closest=difflib.get_close_matches(me, members,n=1, cutoff=0)
            user=discord.utils.find(lambda m: m.name == closest[0], channel.guild.members)
            if not user:
                return await ctx.send(embed=discord.Embed(description=f"<:cross:1340315221499187321>  {ctx.author.mention}: No user found with the name **``{user}``**. This command is **capitilization sensitive.**", color=discord.Color.blue()))
            av=user.banner
            return await ctx.send(embed=discord.Embed(color=discord.Color.blue(), description=f"[{user.name}'s banner]({av})").set_image(url=av).set_footer(text=f" {ctx.author}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None))
        if user.banner:
            link=user.banner.with_size(512)
            embed=discord.Embed(description=f"[{user.name}'s banner]({link})", color=discord.Color.blue())
            embed.set_image(url=link)
            embed.set_footer(text=footer, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
            await ctx.send(embed=embed)
        else:
            eembed=discord.Embed(description=f"{ctx.author.mention}: **{user}** does not have a banner set.", color=discord.Color.blue())
            await ctx.send(embed=eembed)

    @commands.command(name='avatar', aliases=['av'], description="Show a member's avatar.", usage='None', help="```Example: av @kyos```", brief='member')
    @commands.cooldown(2, 10, commands.BucketType.user)
    async def avatar(self, ctx, member: typing.Union[discord.Member, discord.User, str] = None):
        if isinstance(member, str):
            channel=ctx.channel
            mem=[]
            me=member
            members=[m.name.lower() for m in ctx.guild.members]
            closest=difflib.get_close_matches(me, members,n=1, cutoff=0)
            user=discord.utils.find(lambda m: m.name == closest[0], channel.guild.members)
            av=user.avatar or user.default_avatar
            await ctx.send(embed=discord.Embed(color=discord.Color.blue(), description=f"[{user.name}'s avatar]({av})").set_image(url=av).set_footer(text=f" {ctx.author}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None))
        else:
            if member is None:
                member = ctx.author
            if not member:
                member=self.bot.get_user(member)
            user=member
            av=user.avatar or user.default_avatar
            await ctx.send(embed=discord.Embed(color=discord.Color.blue(), description=f"[{member.name}'s avatar]({av})").set_image(url=av).set_footer(text=f" {ctx.author}", icon_url=ctx.author.avatar.url if ctx.author.avatar else None))

   

async def setup(bot): 
   await bot.add_cog(nicknames(bot))