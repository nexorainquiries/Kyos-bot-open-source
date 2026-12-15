import discord
from helpers.utilities.handler import ensure_future
from discord.ext import commands, tasks
from datetime import timedelta
from kyos import bot
from discord import app_commands
import datetime
from typing import Optional
from _db_initiator import *
from helpers.ctxpaginator import Paginator
from kyos_core import utils as utils
from kyos import bot
from helpers.utilities.text import shorten
guilds = db["guilds"] 
from discord.errors import HTTPException, Forbidden, RateLimited
from collections import defaultdict
import time

class logging(commands.Cog):
    def __init__(self, bot):
        self.bot = bot  
        self.mcd = commands.CooldownMapping.from_cooldown(
            5, 5, commands.BucketType.user
        )
        self.ccd = commands.CooldownMapping.from_cooldown(
            5, 5, commands.BucketType.channel
        )
        self.log_cache = bot.log_caching
        self.guild_db = db['guilds']
        self.userhistory_db = db['userhistory']
        self.cacheLogging.start()
        self.queue_cache = {}  
        self.log_queue = asyncio.Queue()
        self.channel_rate_limits = defaultdict(lambda: 0.0)
        self._batch_logger.start()

    def cog_unload(self):
        self._batch_logger.cancel()

    @staticmethod
    def _to_int(value):
        if value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _normalized_log_entry(self, entry):
        guild_id = self._to_int(entry.get("guild_id"))
        if guild_id is None:
            return None, None

        normalized = {
            "member": self._to_int(entry.get("member", None)),
            "server": self._to_int(entry.get("server", None)),
            "modlogs": self._to_int(entry.get("modlogs", None)),
            "messages": self._to_int(entry.get("messages", None)),
        }
        return guild_id, normalized

    async def log(self, guild: discord.Guild, type: str, embed: discord.Embed):
        guild_config = self.log_cache.get(guild.id) or self.log_cache.get(str(guild.id))
        if not guild_config or type not in guild_config:
            return
        if guild_config.get(type) is None:
            return
        await self.log_queue.put((guild.id, type, embed))


    @tasks.loop(seconds=2)
    async def _batch_logger(self): #\\ custom asynchronous task to handle log rate limiting and sending
        if self.log_queue.empty():
            return

        queue_items = []
        while not self.log_queue.empty() and len(queue_items) < 5:
            try:
                queue_items.append(self.log_queue.get_nowait())
            except asyncio.QueueEmpty:
                break

        now = time.time()

        for guild_id, log_type, embed in queue_items:
            guild_config = self.log_cache.get(guild_id) or self.log_cache.get(str(guild_id), {})
            channel_id = guild_config.get(log_type)
            if not channel_id:
                continue

            if now < self.channel_rate_limits[channel_id]:
                continue 

            channel = self.bot.get_channel(channel_id)
            if not isinstance(channel, discord.TextChannel):
                continue

            try:
                await channel.send(embed=embed)
            except Forbidden:
                continue  
            except HTTPException as e:
     
                if e.status == 429:
                    self.channel_rate_limits[channel_id] = now + 10  # wait 10 seconds
                continue 
            except Exception:
                continue  

    @_batch_logger.before_loop
    async def before_logger(self):
        await self.bot.wait_until_ready()
        
    def member_cooldown(self, message: discord.Message) -> Optional[int]:
        bucket = self.mcd.get_bucket(message)
        return bucket.update_rate_limit()

    def channel_cooldown(self, message: discord.Message) -> Optional[int]:
        bucket = self.ccd.get_bucket(message)
        return bucket.update_rate_limit()

    @tasks.loop(minutes=30)
    async def cacheLogging(self):
        get_ignored_data = self.guild_db.find({})
        
        log_cache = {}

        async for entry in get_ignored_data:
            guild_id, normalized_entry = self._normalized_log_entry(entry)
            if guild_id is None:
                continue

            if guild_id not in log_cache:
                log_cache[guild_id] = normalized_entry
                continue

            # Merge duplicate guild rows defensively: keep existing values unless missing.
            for key, value in normalized_entry.items():
                if log_cache[guild_id].get(key) is None and value is not None:
                    log_cache[guild_id][key] = value

        self.log_cache.clear()
        self.log_cache.update(log_cache)  
    
    @cacheLogging.before_loop
    async def before_cacheLogging(self):
        await self.bot.wait_until_ready()
    
    

    @commands.group(name='logging', aliases=['logs'], description='Setup logging', brief='subcommand', help="```Syntax: logging (subcommand)\nExample: logging set mod #mod-logs```", invoke_without_command=True)
    @commands.guild_only()
    async def logging(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        
    @logging.command(name='set', aliases=['update'], description='Set where certain logging events should go', help="```Syntax: logging set (logtype) (channel)\nExample: logging set member #member-logs```", brief='logtype, channel', usage="manage_server")
    @commands.cooldown(2, 20, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def logset(self, ctx, logtype:str, channel:discord.TextChannel):
        if logtype not in ["modlogs", "server", "member", "all", "messages"]:
            return await utils.send_error(ctx, f"invalid **logtype,** must be either **modlogs, messages, server, member or all**")
        
        if logtype != "all":
            await guilds.update_one(
                {"guild_id": ctx.guild.id},
                {"$set": {"guild_id": ctx.guild.id, f"{logtype}": channel.id}},
                upsert=True,
            )
        else:
            await guilds.update_one(
                {"guild_id": ctx.guild.id},
                {"$set": {"guild_id": ctx.guild.id, "messages": channel.id, "member": channel.id, "server": channel.id, "modlogs": channel.id}},
                upsert=True,
            )
        self.cacheLogging.restart()
        return await utils.send_blurple(ctx, f"Logging for **{logtype}** now sent to {channel.jump_url}")
        
    @logging.command(name='reset', aliases=['remove'], description='Reset a logging events channel', help="```Syntax: logging reset (logtype)\nExample: logging set member```",brief='logtype', usage="manage_server")
    @commands.cooldown(2, 20, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def logreset(self, ctx, logtype:str):
        if logtype not in ["modlogs", "server", "member", "messages", "all"]:
            return await utils.send_error(ctx, f"invalid **logtype,** must be either **modlogs, messages, server, member or all**")
        
        if logtype != "all":
            await guilds.update_one(
                {"guild_id": ctx.guild.id},
                {"$set": {"guild_id": ctx.guild.id, f"{logtype}": None}},
                upsert=True,
            )
        else:
            await guilds.update_one(
                {"guild_id": ctx.guild.id},
                {"$set": {"guild_id": ctx.guild.id, "messages": None, "member": None, "server": None, "modlogs": None}},
                upsert=True,
            )
        self.cacheLogging.restart()
        return await utils.send_blurple(ctx, f"Logging for **{logtype}** now **disabled**")
    
    @logging.command(name='config', description='View your current log config', help="```Syntax: logging config\nExample: logging config```",brief='none', usage="manage_server")
    @commands.cooldown(2, 20, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def logconfig(self, ctx):
        if ctx.guild.id not in self.log_cache:
            return await utils.send_error(ctx, f"Logging **hasn't** been setup in this guild.")
        db_s = self.log_cache[ctx.guild.id]
        mod_log = f"<#{db_s.get("modlogs", None)}>" if db_s.get("modlogs", None) else 'Unconfigured'
        server_log = f"<#{db_s.get("server", None)}>" if db_s.get("server", None) else 'Unconfigured'
        member_log = f"<#{db_s.get("member", None)}>" if db_s.get("member", None) else 'Unconfigured'
        embed = discord.Embed(
            description=f">>> **Moderation logs:** {mod_log}\n**Server logs:** {server_log}\n**Member logs:** {member_log}",
            color=discord.Color.dark_gray()
        )
        embed.timestamp = ctx.message.created_at
        embed.set_author(name='Logging setup', icon_url=ctx.guild.icon.url if ctx.guild.icon else ctx.guild.me.avatar)
        embed.set_footer(text=f"{ctx.author.display_name}")
        return await ctx.send(embed=embed)

    
    @commands.Cog.listener("on_mod_log")
    async def on_mod_log(self, action, target, mod, caseid, guild: discord.Guild, reason: str = 'No reason provided'):
        if not guild.me.guild_permissions.view_audit_log:
            return
        
        try:
            finderr = self.log_cache[guild.id]
        except KeyError:
            return

        try:
            log_channel = guild.get_channel(finderr['modlogs'])
        except (discord.HTTPException, discord.Forbidden):
            return

        if log_channel is None:
            return

        emb = discord.Embed(color=discord.Color.dark_gray())
        emb.set_author(name=action, icon_url=mod.avatar if mod.avatar else None)
        emb.add_field(
            name='Info',
            value=f"**Case ID:** {caseid}\n**User:** {getattr(target, 'name', 'Unknown')} (`{target.id}`)\n"
                f"**Moderator:** {mod.name} (`{mod.id}`)\n**Reason:** {reason}"
        )

        try:
            gg = await ensure_future(log_channel.send(embed=emb))
            await ensure_future(self.userhistory_db.update_one({"case_id": caseid}, {"$set": {"message": gg.id}}))
        except Exception as e:
            print(e)
            pass

    @commands.Cog.listener("on_message_delete")
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot: return
        try:
            finderr = self.log_cache[message.guild.id]
        except KeyError:
            return

        try:
            channel = message.guild.get_channel(finderr['messages'])
        except (discord.HTTPException, discord.Forbidden):
            return

        
        embed = discord.Embed(title="Message Deleted", timestamp=datetime.datetime.now(), color=discord.Color.dark_gray())
        embed.set_author(name=f'{message.author.name}', icon_url=message.author.avatar.url if message.author.avatar is not None else message.author.default_avatar.url)
        embed.add_field(name='Information', value=f" > Message: ``{message.id}``\n > {message.author.mention} (``{message.author.id}``)\n > {message.channel.mention} (``{message.channel.id}``)", inline=False)
        embed.set_thumbnail(url=message.author.avatar.url if message.author.avatar is not None else message.author.default_avatar.url)
        embed.set_footer(text=message.author, icon_url=message.author.avatar.url if message.author.avatar is not None else message.author.default_avatar.url)
        
        if len(message.content) > 0: embed.description = f'{shorten(message.content, 100)}'
        
        if message.reference is not None:
            reference = await message.channel.fetch_message(message.reference.message_id)
            embed.add_field(name='Replying To', value=f'{reference.author.mention}: {reference.jump_url}', inline=False)

        if message.attachments is not None and len(message.attachments) > 0:
            embed.set_image(url=message.attachments[0].url)
            
        embed.set_footer(icon_url=message.author.avatar.url if message.author.avatar is not None else message.author.default_avatar.url)        
        
        try: await self.log(message.guild, 'messages', embed)
        except discord.Forbidden: return
        
    @commands.Cog.listener("on_guild_channel_update")
    async def channel_update_log(self, before, after):
        if not before.guild.me.guild_permissions.view_audit_log:
            return

        if not isinstance(before, (discord.TextChannel, discord.ForumChannel)):
            return

        try:
            finderr = self.log_cache[before.guild.id]
        except KeyError:
            return

        try:
            log_channel = before.guild.get_channel(finderr['server'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return

        message = ""

        if before.name != after.name:
            chan_cat = before.category.name if before.category else 'None'
            message += f"**Previous name:** {before.name}\n**After name:** {after.name}\n**Channel ID:** {before.id}\n**Channel category:** {chan_cat}\n"

        changed_overwrites = []
        for target, overwrite_after in after.overwrites.items():
            overwrite_before = before.overwrites.get(target)
            if overwrite_before != overwrite_after:
                changed_permissions = []
                for permission, value_after in overwrite_after:
                    value_before = getattr(overwrite_before, permission, None)
                    if value_before != value_after:
                        if value_before is False:
                            value_before = "❌"
                        elif value_before is True:
                            value_before = "✅"
                        elif value_before is None:
                            value_before = "⬜"
                        if value_after is False:
                            value_after = "❌"
                        elif value_after is True:
                            value_after = "✅"
                        elif value_after is None:
                            value_after = "⬜"
                        changed_permissions.append(f"{permission}: {value_before} ➜ {value_after}\n")

                changed_overwrites.append(f"{target.mention if target != before.guild.default_role else '@everyone'}:\n{' '.join(changed_permissions)}\n")

        if changed_overwrites:
            list_pe = "\n".join(changed_overwrites)
            formatted_properly = list_pe.replace('_', ' ').title()
            message += f"{formatted_properly}\n"

        if message:
            channel_perms_updated = discord.Embed(
                title=f"#{after.name} updated",
                description=f">>> **Channel jump:** {before.mention}\n**Channel ID:** {before.id}\n\n{message}",
                color=discord.Color.greyple()
            )
            if before.guild.icon is not None:
                channel_perms_updated.set_author(name=before.guild.name, icon_url=before.guild.icon.url)
            channel_perms_updated.set_thumbnail(url=after.guild.icon.url if after.guild.icon else 'https://images-ext-1.discordapp.net/external/2efJYRelIlXZTiNy0smjaVTVNntTL55l3aWJnPhtkUk/%3Fsize%3D1024/https/cdn.discordapp.com/avatars/1403828562397761546/d3a96e9e764691c0fc1551f933b114b2.png?format=png&quality=lossless&width=960&height=960')
            channel_perms_updated.timestamp = datetime.datetime.now()
            try:
                await self.log(before.guild, 'server', channel_perms_updated)
            except (discord.HTTPException, discord.Forbidden):
                pass 
    
    @commands.Cog.listener(name="on_member_update")
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        try:
            try:
                finderr = self.log_cache[before.guild.id]
            except KeyError:
                return

            try:
                log_channel = before.guild.get_channel(finderr['member'])
            except (discord.HTTPException, discord.Forbidden):
                return

            if log_channel is None:
                return
        
            if before.roles == after.roles:
                return

            roles = []
            role_text = ""

            if len(before.roles) > len(after.roles):
                for e in before.roles:
                    if e not in after.roles:
                        roles.append(e)
            else:
                for e in after.roles:
                    if e not in before.roles:
                        roles.append(e)

            if not roles:
                return

            for h in roles:
                role_text += f"`{h.name}`, "
            role_text = role_text[:-2]
            
            async for entry in after.guild.audit_logs(limit=1, action=discord.AuditLogAction.member_role_update, after=datetime.datetime.now() - datetime.timedelta(seconds=3)):
                roler = entry.user
                reason = entry.reason if entry and entry.reason else 'N/A'

            em = discord.Embed(
                title=f"User roles {'added' if len(before.roles) < len(after.roles) else 'removed'}",
                color=discord.Color.greyple(),
                timestamp=datetime.datetime.now(),
            )
            em.set_author(
                name=str(after),
                icon_url=after.display_avatar.url if after.display_avatar else None,
            )
            em.add_field(
                name="User",
                value=f"{after.mention} ({after})",
                inline=True,
            )
            em.add_field(
                name="Added" if len(before.roles) < len(after.roles) else "Removed",
                value=role_text,
                inline=True,
            )
            em.set_footer(
                text=f"{roler} | Reason: {reason}"
            )
            
            await self.log(before.guild, 'member', em)
        except Exception as e:
            pass;return
    
    @commands.Cog.listener('on_voice_state_update')
    async def logger_on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        
        try:
            finderr = self.log_cache[member.guild.id]
        except KeyError:
            return

        try:
            log_channel = member.guild.get_channel(finderr['member'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        try:
            if before.channel == None:
                embed = discord.Embed(title='🎙️ Member Joined Voice Channel', colour=discord.Color.greyple(), timestamp=discord.utils.utcnow(),
                        description=f"<@{member.id}> **joined** <#{after.channel.id}>")
                embed.set_author(name=member.name, icon_url=member.avatar.url if member.avatar else member.guild.me.avatar.url)
                await self.log(member.guild, 'member', embed)

            if after.channel == None:
                embed = discord.Embed(title='🎙️ Member Left Voice Channel', colour=discord.Color.greyple(), timestamp=discord.utils.utcnow(),
                        description=f"<@{member.id}> **left** <#{before.channel.id}>")
                embed.set_author(name=member.name, icon_url=member.avatar.url if member.avatar else member.guild.me.avatar.url)
                await self.log(member.guild, 'member', embed)

                        
            if before.channel != after.channel:
                embed = discord.Embed(title='🎙️ Member Moved Voice Channels', colour=discord.Color.greyple(), timestamp=discord.utils.utcnow(),
                            description=f"<@{member.id}> **moved** from <#{before.channel.id}> to <#{after.channel.id}>")
                embed.set_author(name=member.name, icon_url=member.avatar.url if member.avatar else member.guild.me.avatar.url)
                await self.log(member.guild, 'member', embed)
            else:
                return
        except:
            pass; return

    @commands.Cog.listener("on_guild_channel_delete")     
    async def channel_delete_log(self, channel):
        if not channel.guild.me.guild_permissions.view_audit_log:
            return
        
        if not isinstance(channel, (discord.TextChannel, discord.ForumChannel)):
            return
        
        try:
            finderr = self.log_cache[channel.guild.id]
        except KeyError:
            return

        try:
            log_channel = channel.guild.get_channel(finderr['server'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        chan_cat = channel.category.name if channel.category else 'None'
        chan_crea = discord.utils.format_dt(channel.created_at, style="R")
        channel_delete_log_embed = discord.Embed(
            title="Channel Deletion",
            description=f">>> **Channel name:** {channel.name}\n**Channel ID:** {channel.id}\n**Channel Category:** {chan_cat}\n**It was created** {chan_crea}",
            color=discord.Color.greyple()
        )
        if channel.guild.icon is not None:
            channel_delete_log_embed.set_author(name=channel.guild.name, icon_url=channel.guild.icon.url)
        channel_delete_log_embed.set_thumbnail(url=channel.guild.icon.url if channel.guild.icon else 'https://images-ext-1.discordapp.net/external/2efJYRelIlXZTiNy0smjaVTVNntTL55l3aWJnPhtkUk/%3Fsize%3D1024/https/cdn.discordapp.com/avatars/1403828562397761546/d3a96e9e764691c0fc1551f933b114b2.png?format=png&quality=lossless&width=960&height=960')
        channel_delete_log_embed.timestamp = datetime.datetime.now()
        try:
            await self.log(channel.guild, 'server', channel_delete_log_embed)
        except (discord.HTTPException, discord.Forbidden):
            return
        
    @commands.Cog.listener("on_guild_channel_create")     
    async def channel_create_log(self, channel):
        if not channel.guild.me.guild_permissions.view_audit_log:
            return
        
        if not isinstance(channel, (discord.TextChannel, discord.ForumChannel)):
            return
        
        try:
            finderr = self.log_cache[channel.guild.id]
        except KeyError:
            return

        try:
            log_channel = channel.guild.get_channel(finderr['server'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        async for entry in channel.guild.audit_logs(action=discord.AuditLogAction.channel_create, limit=1):
            creater = entry.user.name
            creater_id = entry.user.id
            creater_av_ = entry.user.avatar.url if entry.user.avatar.url else entry.user.default_avatar.url
        
        chan_cat = channel.category.name if channel.category else 'None'
        chan_crea = discord.utils.format_dt(channel.created_at, style="R")
        channel_delete_log_embed = discord.Embed(
            title="Channel Created",
            description=f">>> **Channel name:** {channel.name}\n**Channel ID:** {channel.id}\n**Channel Category:** {chan_cat}\n**It was created** {chan_crea}",
            color=discord.Color.greyple()
        )
        if channel.guild.icon is not None:
            channel_delete_log_embed.set_author(name=channel.guild.name, icon_url=channel.guild.icon.url)
        channel_delete_log_embed.set_thumbnail(url=channel.guild.icon.url if channel.guild.icon else 'https://images-ext-1.discordapp.net/external/2efJYRelIlXZTiNy0smjaVTVNntTL55l3aWJnPhtkUk/%3Fsize%3D1024/https/cdn.discordapp.com/avatars/1403828562397761546/d3a96e9e764691c0fc1551f933b114b2.png?format=png&quality=lossless&width=960&height=960')
        channel_delete_log_embed.timestamp = datetime.datetime.now()
        channel_delete_log_embed.set_footer(text=f"Done by @{creater} ({creater_id})", icon_url=creater_av_)
        try:
            await self.log(channel.guild, 'server', channel_delete_log_embed)
        except (discord.HTTPException, discord.Forbidden):
            return

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        hannel_rl = self.channel_cooldown(before)
        member_rl = self.member_cooldown(before)
        if member_rl or hannel_rl:
            return
        prefixes = ['-', ';', ':', '-', '--', '+', '.', ',', '!']
        if any(before.content.startswith(prefix) for prefix in prefixes) and len(after.attachments) > 0:
            return
        if any(after.content.startswith(prefix) for prefix in prefixes):
            ctx = await self.bot.get_context(after)
            if ctx and ctx.command.qualified_name in ["createembed", "play", "screenshot"] or '.png' in ctx.message.content:
                return
            try:
                await self.bot.invoke(ctx)
            except:pass;return
    
    @commands.Cog.listener("on_member_join")
    async def member_join_log(self, member):
        try:
            finderr = self.log_cache[member.guild.id]
        except KeyError:
            return

        try:
            log_channel = member.guild.get_channel(finderr['member'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        created = discord.utils.format_dt(member.created_at, style="F")
        created2 = discord.utils.format_dt(member.created_at, style="R")
        member_join_em = discord.Embed(
            description=f"**Created:** {created} ({created2})",
            color=discord.Color.dark_gray()
        )
        if member.guild.icon.url is not None:
            member_join_em.set_author(name=f"{member.name} joined the server", icon_url=member.avatar)
        member_join_em.set_footer(text=f"User ID: {member.id}")
        member_join_em.timestamp = datetime.datetime.now()
        try:
            await self.log(member.guild, 'member', member_join_em)
        except (discord.HTTPException, discord.Forbidden):
            return
        
    @commands.Cog.listener("on_member_remove")
    async def member_leave_log(self, member):
        try:
            finderr = self.log_cache[member.guild.id]
        except KeyError:
            return

        try:
            log_channel = member.guild.get_channel(finderr['member'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        created = discord.utils.format_dt(member.created_at, style="F")
        created2 = discord.utils.format_dt(member.created_at, style="R")
        created3 = discord.utils.format_dt(member.joined_at, style="F")
        created4 = discord.utils.format_dt(member.joined_at, style="R")
        member_join_em = discord.Embed(
            description=f"**Created:** {created} ({created2})\n**Joined:** {created3} ({created4})",
            color=discord.Color.dark_gray()
        )
        if member.guild.icon.url is not None:
            member_join_em.set_author(name=f"{member.name} left the server", icon_url=member.avatar)
        member_join_em.set_footer(text=f"User ID: {member.id}")
        member_join_em.timestamp = datetime.datetime.now()
        try:
            await self.log(member.guild, 'member', member_join_em)
        except (discord.HTTPException, discord.Forbidden):
            return

    @commands.Cog.listener("on_member_ban")
    async def member_unban_log(self, guild, user):
        if not guild.me.guild_permissions.view_audit_log:
            return
        
        try:
            finderr = self.log_cache[guild.id]
        except KeyError:
            return

        try:
            log_channel = guild.get_channel(finderr['member'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        async for entry in guild.audit_logs(action=discord.AuditLogAction.ban, limit=1):
            reason = entry.reason if entry.reason else 'None'
        
        created = discord.utils.format_dt(user.created_at, style="F")
        created2 = discord.utils.format_dt(user.created_at, style="R")
        member_ban_em = discord.Embed(
            description=f"**Created:** {created} ({created2})\n**Reason:** {reason}",
            color=discord.Color.dark_gray()
        )

        member_ban_em.set_author(name=f"{user.name} was banned from the server", icon_url=user.avatar)
        member_ban_em.set_footer(text=f"User ID: {user.id}")
        member_ban_em.timestamp = datetime.datetime.now()
        try:
            await self.log(guild, 'member', member_ban_em)
        except discord.HTTPException as e:
            return
        
    @commands.Cog.listener("on_member_unban")
    async def member_ban_log(self, guild, user):
        if not guild.me.guild_permissions.view_audit_log:
            return
        
        try:
            finderr = self.log_cache[guild.id]
        except KeyError:
            return

        try:
            log_channel = guild.get_channel(finderr['member'])
        except (discord.HTTPException, discord.Forbidden):
            return

        if log_channel is None:
            return
        
        created = discord.utils.format_dt(user.created_at, style="F")
        created2 = discord.utils.format_dt(user.created_at, style="R")
        member_ban_em = discord.Embed(
            description=f"**Created:** {created} ({created2})",
            color=discord.Color.dark_gray()
        )

        member_ban_em.set_author(name=f"{user.name} was unbanned from the server", icon_url=user.avatar)
        member_ban_em.set_footer(text=f"User ID: {user.id}")
        member_ban_em.timestamp = datetime.datetime.now()
        try:
            await self.log(guild, 'member', member_ban_em)
        except discord.HTTPException as e:
            return
        
    @commands.Cog.listener("on_guild_role_create")
    async def role_creation_log(self, role):
        if not role.guild.me.guild_permissions.view_audit_log:
            return
        
        try:
            finderr = self.log_cache[role.guild.id]
        except KeyError:
            return

        try:
            log_channel = role.guild.get_channel(finderr['server'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        member_ban_em = discord.Embed(
            description=f"Role {role.mention} has been **created** with color `{role.color}` ",
            color=discord.Color.greyple()
        )
        member_ban_em.set_author(name=f"Role Created", icon_url=role.guild.icon.url)
        member_ban_em.timestamp = datetime.datetime.now()
        try:
            await self.log(role.guild, 'server', member_ban_em)
        except discord.HTTPException:
            return
        
    @commands.Cog.listener("on_guild_role_delete")
    async def role_deletion_log(self, role):
        if not role.guild.me.guild_permissions.view_audit_log:
            return
        
        try:
            finderr = self.log_cache[role.guild.id]
        except KeyError:
            return

        try:
            log_channel = role.guild.get_channel(finderr['server'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        member_ban_em = discord.Embed(
            description=f"Role **{role.name}** has been **deleted** with color `{role.color}` ",
            color=discord.Color.greyple()
        )
        member_ban_em.set_author(name=f"Role Deleted", icon_url=role.guild.icon.url)
        member_ban_em.timestamp = datetime.datetime.now()
        try:
            await self.log(role.guild, 'server', member_ban_em)
        except discord.HTTPException:
            return
        
    @commands.Cog.listener("on_guild_role_update")
    async def role_update_log(self, before, after):
        if not before.guild.me.guild_permissions.view_audit_log:
            return
        
        try:
            finderr = self.log_cache[before.guild.id]
        except KeyError:
            return

        try:
            log_channel = before.guild.get_channel(finderr['server'])
        except (discord.HTTPException, discord.Forbidden):
            return
        
        if log_channel is None:
            return
        
        if before.name != after.name:
            name_change = discord.Embed(
                description=f"Role {before.mention} name updated from {before.name} to {after.name}",
                color=discord.Color.dark_gray()
            )
            name_change.set_author(name=f"Role Updated", icon_url=before.guild.icon.url)
            name_change.timestamp = datetime.datetime.now()
            try:
                await self.log(before.guild, 'server', name_change)
            except discord.HTTPException:
                return
        
        if before.permissions != after.permissions:
            all_perms = ""

            before_perms = {}
            after_perms = {}

            for b, B in before.permissions:
                before_perms.update({b: B})

            for a, A in after.permissions:
                after_perms.update({a: A})

            for g in before_perms:
                if before_perms[g] != after_perms[g]:
                    all_perms += f"**{' '.join(g.split('_')).title()}:** {before_perms[g]} ➜ {after_perms[g]}\n"
            
            role_perms_change = discord.Embed(
                description=f"Role {before.mention} has had it's permissions changed\n\n{all_perms}",
                color=discord.Color.dark_gray()
            )
            role_perms_change.set_author(name=f"Role Updated", icon_url=before.guild.icon.url)
            try:
                await self.log(before.guild, 'server', role_perms_change)
            except discord.HTTPException:
                return

async def setup(bot):
    await bot.add_cog(logging(bot))