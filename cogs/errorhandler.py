from discord import Status
import time
from aiohttp.client_exceptions import (
    ClientConnectorError,
    ClientResponseError,
    ContentTypeError,
)
from discord import AuditLogEntry, Embed, Guild, HTTPException, Message
from typing import Any
import tuuid
from datetime import datetime, timedelta
import discord
import copy
from discord.ext import commands
from kyos import bot
from _db_initiator import db
import asyncio
from humanfriendly import format_timespan
import kyos_core.utils as utils
from collections import deque
from helpers.utilities import human_size, human_timedelta
from psutil import Process
from builtins import bot

def multi_replace(text: str, to_replace: dict, once: bool = False) -> str:
    for r1, r2 in to_replace.items():
        if once:
            text=text.replace(str(r1), str(r2), 1)
        else:
            text=text.replace(str(r1), str(r2))
    return text

async def snd_error(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.yellow(), description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: {message}"))
    return msg

class errorhandler(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.errors = dict()
        self.aliases = db['cmdaliases']
        self.cooldown_errors = {}  # Caches cooldown errors per user
        self.bl = db['blacklist']

    @property
    def members(self):
        return list(self.bot.get_all_members())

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
    
    @commands.command(
        name="botinfo",
        aliases=["bi"],
    )
    @commands.is_owner()
    async def botinfo(self, ctx: commands.Context) -> Message:

        process = Process()

        embed = Embed(
            description=(
                f"**Memory:** {human_size(process.memory_full_info().uss, trim=True)}"
            ),
            timestamp=ctx.message.created_at,
            color=discord.Color.dark_gray()
        )
        embed.set_author(
            name=self.bot.user.display_name,
            icon_url=self.bot.user.display_avatar,
        )

        embed.add_field(
            name="Members",
            value=(
                f"> `{len(self.members):,}` total\n"
                f"> `{len([user for user in self.members if not user.bot]):,}` unique\n"
                f"> `{len([user for user in self.members if not user.bot and user.status != Status.offline]):,}` unique online"
            ),
            inline=True,
        )
        embed.add_field(
            name="Channels",
            value=(
                f"> `{len(self.channels):,}` total\n"
                f"> `{len(self.text_channels):,}` text\n"
                f"> `{len(self.voice_channels):,}` voice"
            ),
            inline=True,
        )
        embed.add_field(
            name="Guilds",
            value=(f"> `{len(self.bot.guilds):,}` (private)"),
            inline=True,
        )

        return await ctx.send(embed=embed)
    
    async def alias_resolver(self, ctx: commands.Context):
        alias = await self.aliases.find_one({"guild_id": ctx.guild.id, "alias": ctx.invoked_with})
        if not alias:
            return

        command_name = alias["command"]
        predefined_args = alias.get("arguments", [])

        user_args = ctx.message.content.split()[1:] 
        final_args = []

        for arg in predefined_args:
            if arg.startswith("{") and arg.endswith("}"):  
                index = int(arg[1:-1])  
                final_args.append(user_args[index] if index < len(user_args) else "")
            else:
                final_args.append(arg) 

        final_args += user_args[len(predefined_args):]

        message = copy.copy(ctx.message)
        message.content = f"{ctx.prefix}{command_name} {' '.join(final_args)}"
        await self.bot.process_commands(message)
        
    @commands.Cog.listener()
    async def on_command_error(self, ctx: commands.Context, error: Any):
        
        if ctx.channel.permissions_for(ctx.guild.me).send_messages is False:
            return
        
        if type(error) in (commands.NotOwner, commands.CheckFailure):
            return

        if isinstance(error, asyncio.CancelledError):
            return await snd_error(ctx, 'this task was **manually cancelled**')

        if isinstance(error, commands.BotMissingPermissions):
            permission = error.missing_permissions[0].lower().replace('_', ' ')
            return await snd_error(ctx, f"I'm missing the **{permission}** permission")

        if isinstance(error, commands.MissingPermissions):
            permission = error.missing_permissions[0].lower().replace('_', ' ')
            return await snd_error(ctx, f"You're missing the **{permission}** permission to execute `{ctx.command.qualified_name}`")

        if isinstance(error, commands.MemberNotFound):
            return await snd_error(ctx, 'Please provide a **valid** member')

        if isinstance(error, commands.UserNotFound):
            return await snd_error(ctx, 'Please provide a **valid** user')

        if isinstance(error, commands.ChannelNotFound):
            return await snd_error(ctx, 'Please provide a **valid** channel')

        if isinstance(error, commands.RoleNotFound):
            return await snd_error(ctx, 'Please provide a **valid** role')

        if isinstance(error, commands.EmojiNotFound):
            return await snd_error(ctx, 'Please provide a **valid** emoji')

        if isinstance(error, commands.GuildNotFound):
            return await snd_error(ctx, 'Please provide a **valid** guild')
        
        if isinstance(error, commands.CommandNotFound):
            await self.alias_resolver(ctx)

        
        if isinstance(error, commands.CommandNotFound):
            return
            
        if isinstance(error, commands.CommandOnCooldown):
            user_id = ctx.author.id
            now = time.time()

            if user_id not in self.cooldown_errors:
                self.cooldown_errors[user_id] = []
            
            self.cooldown_errors[user_id].append(now)

            self.cooldown_errors[user_id] = [ts for ts in self.cooldown_errors[user_id] if now - ts <= 10]

            if len(self.cooldown_errors[user_id]) >= 3:
                await self.bl.insert_one({"user_id": ctx.author.id, "reason": "Automated blacklist - Abuse", "mod": '1065596802235109426'})
                blacklisted_users = await self.bl.find({}, {"user_id": 1}).to_list(None)
                user_ids = {entry.get("user_id") for entry in blacklisted_users}
                owner_cog = self.bot.get_cog('owner')
                if owner_cog:
                    await owner_cog.send_blacklist_log(
                        action="Blacklisted",
                        target=ctx.author,
                        moderator=ctx.author,  
                        reason="Automated blacklist - Abuse"
                    )
                await ctx.send(f"{ctx.author.mention}, you have been flagged for excessive cooldown errors.")
                return
            
            cooldown_e = discord.Embed(
                description=f"<:new_cooldown:1233632168685867018> {ctx.author.mention}: Please wait **{format_timespan(error.retry_after)}** before using this command again.",
                color=discord.Color.blue()
            )
            try:
                return await ctx.send(embed=cooldown_e, delete_after=5.0)
            except discord.HTTPException:
                return

        if isinstance(error, commands.BadInviteArgument):
            return await snd_error(ctx, 'Please provide a **valid** invite')

        if isinstance(error, commands.MissingRequiredArgument):
            try:
                return await utils.send_command_help2(ctx, command=ctx.command.qualified_name)
            except discord.HTTPException:
                return

        if isinstance(error, commands.BadArgument):
            return await snd_error(ctx, 
                multi_replace(
                    error.args[0].lower(), {'"': '**', 'int': 'number', 'str': 'text'}
                )[:-1]
            )

        if isinstance(error, commands.BadUnionArgument):
            return await snd_error(ctx, 
                multi_replace(
                    error.args[0].lower(), {'"': '**', 'into': 'into a', 'member': '**member**', 'user': '**user**'}
                )[:-1]
            )

        elif isinstance(error, commands.CommandInvokeError):
            if isinstance(error.original, HTTPException):
                if error.original.code == 50035:
                    return await snd_error(ctx,
                        "**Invalid code**" f"```\n{error.original}```"
                    )

                elif error.original.code == 50013:
                    return await snd_error(ctx, "I'm missing necessary **permissions** to execute something - review my permissions.")

                elif error.original.code == 60003:
                    return await snd_error(ctx,
                        f"**My owner** doesn't have **2FA** enabled!"
                    )

            elif isinstance(error.original, ClientConnectorError):
                return await snd_error(ctx, "**API** connection error - most likely down.")

            elif isinstance(error.original, ClientResponseError):
                if error.original.status == 522:
                    return await snd_error(ctx,
                        "**Timed out** while requesting data - probably the API's fault"
                    )
                else:
                    return await snd_error(ctx,
                        f"**API** returned a `{error.original.status}` - try again later"
                    )

            elif isinstance(error.original, ContentTypeError):
                return await snd_error(ctx,
                    "**API** returned an error for that request - try again later"
                )

        else:
            error_code = tuuid.tuuid()
            await ctx.bot.get_channel(1403796655052161154).send(error)
            self.errors[error_code] = {
                'guild_id': ctx.guild.id,
                'command': ctx.command.qualified_name,
                'user_id': ctx.author,
                'channel_id': ctx.channel.id,
                'error_code': error
            }
            
            await ctx.send(content=f"`{error_code}`",embed=discord.Embed(color=discord.Color.yellow(), description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: An error occurred with the **{ctx.command.qualified_name}** command. Please use the error code above and report it to the developers in the **[support server](https:///discord.gg/h3sUxstPJW)**"))
        
    @commands.command(
        name='traceback',
        hidden=True,
        aliases=['trace', 'trc', 'trac'],
        description='Trace a command error',
        brief='error code',
        help='```Syntax: trace (error code)\nExample: trace gJVm8q7E0nO2j',
    )
    @commands.is_owner()
    async def _traceback(self, ctx: commands.Context, code: str):

        if self.errors.get(code) is None:
            return await snd_error(ctx, "Couldn't find an **error** with that code")

        error = self.errors[code]

        embed = discord.Embed(
            title=f"Error #{code} - {error['command']}",
            description=(
                f"**User:** {self.bot.get_user(error['user_id']) or 'Unknown User'} (`{error['user_id']}`)\n"
                f"**Guild:** {self.bot.get_guild(error['guild_id']) or 'Unknown Server'} (`{error['guild_id']}`)\n"
                f"**Channel:** {self.bot.get_channel(error['channel_id']) or 'Unknown Channel'} (`{error['channel_id']}`)\n"
                f"**Timestamp:** {discord.utils.format_dt(tuuid.decode(code), style='f')}\n"
                f"**Error:** `{code}`\n"
                f"```py\n{type(error['error_code']).__name__}: {error['error_code']}```"
            ),
        )

        return await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(errorhandler(bot))