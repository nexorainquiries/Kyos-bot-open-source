import discord, kyos_core.utils as utils, re
from discord.utils import as_chunks, cached_property
from discord.ext import commands, tasks
from _db_initiator import db 
from typing import List, Iterable, Union, TYPE_CHECKING, Dict, Optional
import aiohttp
import datetime
from helpers.utilities.handler import ensure_future
from kyos import bot
from datetime import timedelta
import io
import typing
from PIL import Image
from helpers.paginator import Paginator
def strip_codeblock(content):
    if content.startswith('```') and content.endswith('```'):
        return content.strip('```')
    return content.strip('` \n')

class Flags(commands.FlagConverter, prefix='--', delimiter=' ', case_insensitive=True):
    @classmethod
    async def convert(cls, ctx, argument: str):
        argument = strip_codeblock(argument).replace(' —', ' --')
        return await super().convert(ctx, argument)
    do: str 
    limit: int
    

from typing import List, Optional, Sequence
from typing import Optional
from typing import Any, Dict
from collections import defaultdict, deque
from helpers.context import *
import asyncio
from typing import Literal
from discord.ext.commands import Flag, Range


class Parameters(commands.FlagConverter, prefix='--', delimiter=' ', case_insensitive=True):
    punishment: Literal["ban", "kick", "mute", "jail"] = Flag(
        aliases=["action", "do"],
        default="mute",
    )
    threshold: Range[int, 0, 10] = Flag(
        aliases=["thres", "limit"],
        default=3,
    )
    
class filtering(commands.Cog):
    def __init__(self, bot):
        self.bot = bot  
        self.image = db['imagefilter']
        self.imglock = db['imagelock']
        self.urgecolor = discord.Color.yellow()
        self.errorcol = discord.Color.red() 
        self.success = discord.Colour.blurple() 
        self.checkmoji = "<:check:1340315223055269909>" 
        self.xmoji = "<:cross:1340315221499187321> " 
        self.urgentmoji = "⚠️" 
        self.imagecache = {}
        self.imagelockcache = {}
        self.cache = {}
        self.filt_inv = db['invitefilter']
        self.filtered_words_cache = {}
        self.word_filter_db = db['wordfilter']
        self.ratelimit_c = []
        self.snipe_filter_cache = bot.snipe_filter
        self.dbb = db['guilds']
        self.exe_lock_db = db['exe_lock']
        self.bot.loop.create_task(self.load_snipe_filter_cache())
        self.mcd = commands.CooldownMapping.from_cooldown(
            4, 6, commands.BucketType.user
        )
        self.ccd = commands.CooldownMapping.from_cooldown(
            5, 7, commands.BucketType.channel
        )
        self.message_cache = defaultdict(lambda: deque(maxlen=100))
        self.mention_cache = defaultdict(lambda: deque(maxlen=100))
        self.mention_threshold = 2
        self.delete_queue = defaultdict(list) 
        self.delete_interval = 2  
        self.bot.loop.create_task(self.batch_message_deleter())
        self.guild_filter_settings = {}
        self.jail_cache = self.bot.jail_cache
        self.jail_role_cache = self.bot.jail_role_cache
        self.exe_lock_cache = {}              


    async def cog_load(self):
        self.filter_settings_cache.start()
        self.exe_lock_loop.start()
        self.cacheImages.start()
        self.cacheImageLock.start()
        self.wordfilterCache.start()
        self.clear_rl.start()
    
    async def cog_unload(self):
        self.filter_settings_cache.stop()
        self.exe_lock_loop.stop()
        self.cacheImages.stop()
        self.cacheImageLock.stop()
        self.wordfilterCache.stop()
        self.clear_rl.stop()

    @tasks.loop(minutes=10)
    async def cacheImageLock(self):
        getImageLocks = self.imglock.find({})
        print("(Kyos | Filter cache) Image lock cache listening...")
        
        # Initialize an empty dictionary to hold the cache
        self.imagelockcache = {}

        # Iterate through all the documents fetched from the database
        for i in await getImageLocks.to_list(length=999):
            guild_id = i['guild_id']
            channels = i.get('channel', [])  # Use an empty list as a fallback in case 'channel' is missing
            
            # Update the cache with the guild_id and its associated channels
            self.imagelockcache[guild_id] = {'channel': channels}

        print("(Kyos | Filter cache) Image lock cache updated.")

    @tasks.loop(minutes=5)
    async def exe_lock_loop(self):
        await self.bot.wait_until_ready()
        data = await self.exe_lock_db.find({}).to_list(length=None)
        self.exe_lock_cache = {
            entry['guild_id']: entry.get('channels', [])
            for entry in data
        }


    async def do_jail(self, guild: discord.Guild, member: discord.Member):
        try:
            jail_info = self.jail_cache.get(guild.id)
            # if not jail_info:
            #     print('no jail info')
            #     return
            jail_role = guild.get_role(jail_info['role'])
            if not jail_role:
                return
            if guild.id not in self.jail_role_cache:
                self.jail_role_cache[guild.id] = {}

            if jail_info.get("toggle") == 'on':
                assignable_roles = [role for role in member.roles if role.is_assignable()]
                self.jail_role_cache[guild.id][member.id] = assignable_roles

                

                try:
                    return await member.edit(roles=[jail_role], reason="jailed (roles stripped)")
                except Exception as e:
                    return
            new_roles = list({role.id: role for role in [jail_role] + member.roles}.values())
            return await member.edit(roles=new_roles, reason="jailed")
        except Exception as e:
            print(e)
            return
    
    async def batch_message_deleter(self):
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            try:
                for guild_id, messages in list(self.delete_queue.items()):
                    if not messages:
                        continue

                    channel_message_map = defaultdict(list)
                    for message in messages:
                        channel_message_map[message.channel].append(message)

                    for channel, msgs in channel_message_map.items():
                        if not msgs:
                            continue
                        try:
                            if len(msgs) > 1:
                                await channel.delete_messages(msgs)
                            else:
                                await msgs[0].delete()

                        except Exception as e:
                            print(f"Failed to delete messages in {channel}: {e}")

                    self.delete_queue[guild_id] = []
            except Exception as e:
                pass 
            
            await asyncio.sleep(self.delete_interval)
            
    @tasks.loop(minutes=30)
    async def filter_settings_cache(self):
        await self.bot.wait_until_ready()
        async for guild in self.dbb.find({}):
            settings = self.guild_filter_settings.get(guild["guild_id"], {})

            if "m_threshold" in guild:
                settings["m_threshold"] = guild["m_threshold"]
            if "m_punishment" in guild:
                settings["m_punishment"] = guild["m_punishment"]
            if "m_channels" in guild:
                settings["m_channels"] = guild["m_channels"]
            if "m_exempt_roles" in guild:
                settings["m_exempt_roles"] = guild["m_exempt_roles"]

            if "threshold" in guild:
                settings["threshold"] = guild["threshold"]
            if "punishment" in guild:
                settings["punishment"] = guild["punishment"]
            if "channels" in guild:
                settings["channels"] = guild["channels"]
            if "exempt_roles" in guild:
                settings["exempt_roles"] = guild["exempt_roles"]

            if settings:
                self.guild_filter_settings[guild["guild_id"]] = settings


    async def slow_deletion(messages: Iterable[discord.Message]):
        for message in messages:
            try:
                await message.delete()
            except discord.HTTPException:
                pass


    async def punish_user(self, message: discord.Message, punishment: str, type):
        if type == 'spam':
            reason = 'filtering: antispam threshold exceeded'
        else:
            reason = 'filtering: mentions threshold exceeded'
        try:
            if punishment == "ban":
                await message.guild.ban(message.author, reason=reason)
            elif punishment == "mute":
                await message.author.timeout(timedelta(minutes=10),reason=reason)
            elif punishment == "kick":
                await message.guild.kick(message.author,reason=reason)
            elif punishment == "jail":
                await self.do_jail(message.guild, message.author)
            else:
                # Default to mute if the punishment is not recognized
                await message.author.timeout(timedelta(minutes=10), reason=reason)
        except discord.HTTPException as e:
            print(f"Failed to punish user: {e}")


    @commands.Cog.listener("on_message")
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        if message.author.guild_permissions.administrator:
            return
        # --- .exe lock and image-lock logic unchanged ---
        blocked = self.exe_lock_cache.get(message.guild.id, [])
        if message.attachments and message.channel.id in blocked:
            try:
                for attachment in message.attachments:
                    if attachment.filename.lower().endswith(".exe"):
                        await message.delete()
                        return await message.author.timeout(
                            timedelta(minutes=10),
                            reason="filtering: .exe file blocked"
                        )
            except Exception as e:
                await message.channel.send(f"Error: {e}")

        check4 = self.imagelockcache.get(message.guild.id, {})
        channels = check4.get("channel", [])
        if message.channel.id in channels \
           and not message.author.guild_permissions.manage_messages \
           and not message.attachments:
            return await message.delete()

        if self.member_cooldown or self.channel_cooldown:
            await asyncio.sleep(2)

        if message.attachments:
            check3 = self.imagecache.get(message.guild.id, {})
            channels2 = check3.get("channel", [])
            if message.channel.id in channels2 \
               and not message.author.guild_permissions.manage_messages:
                return await message.delete()

        # --- end of unchanged pre-filter logic ---

        guild_settings = self.guild_filter_settings.get(message.guild.id, {})
        if not guild_settings:
            return

        # Build our exempt-role lists
        spam_exempt_roles = set(guild_settings.get("exempt_roles", []))
        mention_exempt_roles = set(guild_settings.get("m_exempt_roles", []))

        def is_spam_whitelisted(msg: discord.Message) -> bool:
            return any(role.id in spam_exempt_roles for role in msg.author.roles)

        def is_mentions_whitelisted(msg: discord.Message) -> bool:
            return any(role.id in mention_exempt_roles for role in msg.author.roles)

        # ─── Anti-spam logic ─────────────────────────────────────────
        author_cache = self.message_cache.get(message.author.id, [])
        current_time = asyncio.get_event_loop().time()
        author_cache.append(current_time)

        # Clean up old timestamps
        author_cache = deque(
            [ts for ts in author_cache if current_time - ts <= 8],
            maxlen=100
        )
        self.message_cache[message.author.id] = author_cache

        threshold = guild_settings.get("threshold", 5)
        punishment = guild_settings.get("punishment", "mute")

        if len(author_cache) >= threshold \
           and message.channel.id in guild_settings.get("channels", []) \
           and not is_spam_whitelisted(message):
            self.delete_queue[message.guild.id].append(message)
            return await ensure_future(
                self.punish_user(message, punishment, 'spam')
            )

        # ─── Mentions logic ───────────────────────────────────────────
        mention_count = (
            len(message.mentions)
            + len(message.role_mentions)
            + (1 if message.mention_everyone else 0)
        )
        if mention_count > 0:
            mention_cache = self.mention_cache.get(message.author.id, [])
            mention_cache.append((mention_count, current_time))
            self.mention_cache[message.author.id] = mention_cache

            total_mentions = sum(
                m[0] for m in mention_cache
                if (current_time - m[1]) <= 5
            )
            m_threshold = guild_settings.get("m_threshold", 3)

            if total_mentions >= m_threshold \
               and message.channel.id in guild_settings.get("m_channels", []) \
               and not is_mentions_whitelisted(message):
                self.delete_queue[message.guild.id].append(message)
                return await ensure_future(
                    self.punish_user(message, punishment, 'mentions')
                )
        
        


                
    
    async def load_snipe_filter_cache(self):
        await self.bot.wait_until_ready()
        async for guild in self.dbb.find({}):
            self.snipe_filter_cache[guild["guild_id"]] = {
                "images": guild.get("images", "off"),
                "mp4": guild.get("mp4", "off"),
                "links": guild.get("links", "off"),
                "invites": guild.get("invites", "off"),
            }
    
    async def update_cache(self, guild_id, filter_type, value):
        if guild_id not in self.snipe_filter_cache:
            self.snipe_filter_cache[guild_id] = {}

        self.snipe_filter_cache[guild_id][filter_type] = value
        await self.dbb.update_one({"guild_id": guild_id}, {"$set": {filter_type: value}}, upsert=True)
        
    def member_cooldown(self, message: discord.Message) -> Optional[int]:
        bucket = self.mcd.get_bucket(message)
        return bucket.update_rate_limit()

    def channel_cooldown(self, message: discord.Message) -> Optional[int]:
        bucket = self.ccd.get_bucket(message)
        return bucket.update_rate_limit()
        
    @tasks.loop(minutes=25)
    async def wordfilterCache(self):
        get_servers = self.word_filter_db.find({})
        cache = {}
        for i in await get_servers.to_list(length=999):
            guild_id = i.get('guild_id')
            if guild_id is None:
                continue

            doc_words = i.get('words', [])
            if isinstance(doc_words, str):
                normalized_words = [doc_words] if doc_words.strip() else []
            elif isinstance(doc_words, list):
                normalized_words = [w for w in doc_words if isinstance(w, str) and w.strip()]
            else:
                normalized_words = []

            cache[guild_id] = {'words': normalized_words}

        self.filtered_words_cache = cache
        
    @wordfilterCache.before_loop
    async def before_wordfilterCache(self):
        await self.bot.wait_until_ready()

    @tasks.loop(seconds=2.5)
    async def clear_rl(self):
        self.ratelimit_c.clear()

    
        
    @commands.command(name='quickpoll', usage='manage messages', description='Start a poll', brief='description', aliases=['poll', 'qp'], help='```Syntax: quickpoll (description)\nExample: quickpoll movie night or not?```')
    @commands.cooldown(2, 11, commands.BucketType.user)
    @utils.guild_perms(manage_messages=True)
    async def quickpoll(self, ctx, *, text = None):  
        p = discord.Embed(description=f"{text}", color=discord.Color.dark_gray())
        p.set_author(name=f"{ctx.author.display_name}'s poll", icon_url=f"{ctx.author.avatar}")
        p.timestamp = ctx.message.created_at
        p.set_footer(text="kyos", icon_url=ctx.guild.me.avatar)
        p = await ctx.send(embed=p)
        await p.add_reaction(f"👍")
        await p.add_reaction(f"👎")




    @cacheImageLock.before_loop
    async def before_cacheImageLock(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=100)
    async def cacheImages(self):
        getImages=  self.image.find({})
        print("(Kyos | Filter cache) Images cache listening...")
        guild_ids = []
        channels = []
        for i in await getImages.to_list(length=999):
            get_guilds = i['guild_id']
            get_channels = i['channel']
            guild_ids.append(get_guilds)
            channels.append(get_channels)
        self.imagecache = {guild_ids: {'channel': channels} for (guild_ids, channels) in zip(guild_ids, channels)}

    @cacheImages.before_loop
    async def before_cacheImages(self):
        await self.bot.wait_until_ready()
    
    @commands.group(
        usage = 'manage_messages',
        description = 'Filter out words, mentions, images and more',
        brief = 'subcommand, argument',
        help = "```Syntax: filter (subcommand)\nExample: filter add reddit```"
    )
    async def filter(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            return
    
    @filter.group(name='exe', description='Filter out .exe files from being sent inside your server', aliases=['exefilter', 'exefilters'], usage='manage server', brief='subcommand', help='```Syntax: filter exe (subcommand)\nExample: filter exe on```')
    async def filterexe(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            return
            
    @filterexe.command(name='on', aliases=['enable', 'turnon', 'yes', 'activate'], description='Enable the filter', usage='manage server', brief='none', help='```Syntax: filter exe on (channel)\nExample: filter exe on #general```')
    @utils.server_premium()
    async def filterexe_on(self, ctx, channel: discord.TextChannel = None):
        guild_id = ctx.guild.id
        current = self.exe_lock_cache.get(guild_id, [])
        if not channel:
            channel = ctx.channel
        if channel.id in current:
            return await utils.send_issue(ctx, f"{channel.mention} is already blocking .exe files")
        await self.exe_lock_db.update_one(
            {'guild_id': guild_id},
            {'$push': {'channels': channel.id}},
            upsert=True
        )
        self.exe_lock_cache.setdefault(guild_id, []).append(channel.id)
        await utils.send_blurple(ctx, f"Now blocking .exe files in {channel.mention}")

    @filterexe.command(name='off', description='Disable the exe filter', usage='manage server', brief='none', help='```Syntax: filter exe off (channel)```')
    @utils.server_premium()
    async def filterexe_off(self, ctx, channel: discord.TextChannel = None):
        guild_id = ctx.guild.id
        current = self.exe_lock_cache.get(guild_id, [])
        if not channel:
            channel = ctx.channel
        if channel.id not in current:
            return await utils.send_issue(ctx, f"{channel.mention} is not currently blocking .exe files.")
        await self.exe_lock_db.update_one(
            {'guild_id': guild_id},
            {'$pull': {'channels': channel.id}}
        )
        self.exe_lock_loop.restart()
        self.exe_lock_cache[guild_id].remove(channel.id)
        await utils.send_blurple(ctx, f"Stopped blocking .exe files in {channel.mention}")
    
    @filterexe.command(name='list', aliases=['channels'], description='List all channels blocking .exe files', usage='manage server', brief='none', help='```Syntax: filter exe list```')
    @utils.server_premium()
    async def filterexe_list(self, ctx: commands.Context):
        guild_id = ctx.guild.id
        current = self.exe_lock_cache.get(guild_id, [])
        if not current:
            return await utils.send_issue(ctx, f"No channels are currently blocking .exe files.")
        
        channels = [ctx.guild.get_channel(cid) for cid in current if ctx.guild.get_channel(cid)]
        if not channels:
            return await utils.send_issue(ctx, f"No valid channels found blocking .exe files.")
        
        embed = discord.Embed(
            title="Channels Blocking .exe Files",
            description="\n".join(channel.mention for channel in channels),
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        return await ctx.paginate(embed)
    
    @filter.group(invoke_without_command=True, name='mention', aliases=['mentions', 'mm', 'massmention', 'massmentions'], description='Enable mention filtering', usage='manage server', brief='none', help='```Syntax: filter mention (channel/all) (on/off) (parameters)```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filtermentions_on(self, ctx: commands.Context, channel: typing.Union[discord.TextChannel, str], toggle: typing.Literal['on', 'off'] = 'on', *, parameters: Parameters = None):
        guild_id = ctx.guild.id
        current_settings = self.guild_filter_settings.get(guild_id) or {}
        current_channels = current_settings.get("m_channels") or []
        channels = []

        if toggle == 'off':
            if channel == 'all':
                await self.dbb.update_one(
                    {"guild_id": guild_id}, 
                    {"$unset": {"m_threshold": "", "m_punishment": "", "m_channels": ""}}
                )
                self.guild_filter_settings.pop(guild_id, None)
                return await utils.send_blurple(ctx, f"Disabled **mentions** filtering for this server")

            elif isinstance(channel, discord.TextChannel):
                if channel.id in current_channels:
                    current_channels.remove(channel.id)  
                    
                    if current_channels:
                        await self.dbb.update_one(
                            {"guild_id": guild_id}, 
                            {"$set": {"m_channels": current_channels}}
                        )
                        self.guild_filter_settings[guild_id] = {
                            **current_settings,
                            "m_channels": current_channels
                        }
                    else:
                        await self.dbb.update_one(
                            {"guild_id": guild_id}, 
                            {"$unset": {"m_threshold": "", "m_punishment": "", "m_channels": ""}}
                        )
                        self.guild_filter_settings.pop(guild_id, None)

                return await utils.send_blurple(ctx, f"Disabled **mentions** filtering for {channel.mention}")

        try:
            if isinstance(channel, str) and channel.lower() == 'all':
                channels = [c.id for c in ctx.guild.text_channels]
            elif isinstance(channel, discord.TextChannel):
                if channel.id not in current_channels:
                    channels = current_channels + [channel.id]
                else:
                    channels = current_channels
            else:
                return await utils.send_issue(ctx, f"Invalid **channel** provided")

            await self.dbb.update_one(
                {"guild_id": guild_id}, 
                {
                    "$set": {
                        "m_threshold": parameters.threshold if parameters else 3, 
                        "m_channels": channels, 
                        "m_punishment": parameters.punishment if parameters else "mute"
                    }
                },
                upsert=True
            )

            self.guild_filter_settings[guild_id] = {
                **current_settings,
                "m_channels": channels,  
                "m_threshold": parameters.threshold if parameters else 2, 
                "m_punishment": parameters.punishment if parameters else "ban"
            }
            return await utils.send_blurple(
                ctx, 
                f"Enabled **mentions** filter in **{len(channels)} channels**\n"
                f"Punishment set to **{parameters.punishment if parameters else "ban"}**\n"
                f"Threshold is set to **{parameters.threshold if parameters else 2}**"
            )
        except Exception as e:
            return await utils.send_error(ctx, f"An error occurred: {e}")
        
    @filtermentions_on.group(invoke_without_command=True,name='exempt', description='Exempt a role from the mentions filter', usage='manage server', brief='role', help='```Syntax: filter mention exempt (role)\nExample: filter mention exempt @Moderator```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filtermentions_exempt(self, ctx: commands.Context, role: discord.Role):
        gg = self.guild_filter_settings.get(ctx.guild.id)
        if not gg:
            return await utils.send_issue(ctx, f"Filtering for **mentions** does not exist")
        
        
        current_eroles = gg.get("m_exempt_roles") or []
        if role.id in gg.get("m_exempt_roles", []):
            current_eroles.remove(role.id)
            self.guild_filter_settings[ctx.guild.id] = {
                **gg,
                "m_exempt_roles": current_eroles
            }
            await self.dbb.update_one({"guild_id": ctx.guild.id}, {"$set": {"m_exempt_roles": current_eroles}})
            return await utils.send_blurple(ctx, f"No longer ignoring **mention spam** from members with {role.mention}")
        
        current_eroles = current_eroles + [role.id]
        await self.dbb.update_one({"guild_id": ctx.guild.id}, {"$set": {"m_exempt_roles": current_eroles}})
        
        self.guild_filter_settings[ctx.guild.id] = {
            **gg,
            "m_exempt_roles": current_eroles
        }
        return await utils.send_blurple(ctx, f"Now ignoring **mention spam** from members with {role.mention}")
    
    @filtermentions_exempt.command(name='list', aliases=['exempts'], description='View the exempted roles from the mention filter', usage='manage server', brief='none', help='```Syntax: filter mention exempt list```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filtermentions_exempt_list(self, ctx: Context):
        gg = self.guild_filter_settings.get(ctx.guild.id)
        if not gg:
            return await utils.send_issue(ctx, f"Filtering for **mentions** does not exist")
        
        if len(gg.get("m_exempt_roles")) == 0:
            return await utils.send_issue(ctx, f"No roles are exempted from the **mentions** filter")
        
        roles = [f"<@&{r}>" for r in gg.get("m_exempt_roles")]
        embed = discord.Embed(title='Exempt Roles for mentions', description='\n'.join(roles), color=discord.Color.dark_gray())
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        return await ctx.paginate(embed)

    @filter.group(
        invoke_without_command=True,
        name='spam',
        aliases=['mass', 'massspam', 'spamming'],
        description='Enable spam filtering',
        usage='manage server',
        brief='none',
        help='```Syntax: filter spam (channel/all) (on/off) (parameters)```'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filterspam_on(
        self, 
        ctx: commands.Context, 
        channel: typing.Union[discord.TextChannel, str], 
        toggle: typing.Literal['on', 'off'] = 'on', 
        *, 
        parameters: Parameters = None
    ):
        guild_id = ctx.guild.id
        current_settings = self.guild_filter_settings.get(guild_id) or {}
        current_channels = current_settings.get("channels") or []
        channels = []

        if toggle == 'off':
            if channel == 'all':
                await self.dbb.update_one(
                    {"guild_id": guild_id}, 
                    {"$unset": {"threshold": "", "punishment": "", "channels": ""}}
                )
                self.guild_filter_settings.pop(guild_id, None)
                return await utils.send_blurple(ctx, f"Disabled **spam** filtering for this server")

            elif isinstance(channel, discord.TextChannel):
                if channel.id in current_channels:
                    current_channels.remove(channel.id)  
                    
                    if current_channels:
                        await self.dbb.update_one(
                            {"guild_id": guild_id}, 
                            {"$set": {"channels": current_channels}}
                        )
                        self.guild_filter_settings[guild_id] = {
                            **current_settings,
                            "channels": current_channels
                        }
                    else:
                        await self.dbb.update_one(
                            {"guild_id": guild_id}, 
                            {"$unset": {"threshold": "", "punishment": "", "channels": ""}}
                        )
                        self.guild_filter_settings.pop(guild_id, None)

                return await utils.send_blurple(ctx, f"Disabled **spam** filtering for {channel.mention}")

        try:
            if isinstance(channel, str) and channel.lower() == 'all':
                channels = [c.id for c in ctx.guild.text_channels]
            elif isinstance(channel, discord.TextChannel):
                if channel.id not in current_channels:
                    channels = current_channels + [channel.id]
                else:
                    channels = current_channels
            else:
                return await utils.send_issue(ctx, f"Invalid **channel** provided")

            await self.dbb.update_one(
                {"guild_id": guild_id}, 
                {
                    "$set": {
                        "threshold": parameters.threshold if parameters else 3, 
                        "channels": channels, 
                        "punishment": parameters.punishment if parameters else "mute"
                    }
                },
                upsert=True
            )

            self.guild_filter_settings[guild_id] = {
                **current_settings,
                "channels": channels,  
                "threshold": parameters.threshold if parameters else 3, 
                "punishment": parameters.punishment if parameters else "mute"
            }
            return await utils.send_blurple(
                ctx, 
                f"Enabled **spam** filter in **{len(channels)} channels**\n"
                f"Punishment set to **{parameters.punishment if parameters else "mute"}**\n"
                f"Threshold is set to **{parameters.threshold if parameters else 3}**"
            )
        except Exception as e:
            return await utils.send_error(ctx, f"An error occurred: {e}")


    @filterspam_on.group(invoke_without_command=True, name='exempt', description='Exempt a role from the spam filter', usage='manage server', brief='role', help='```Syntax: filter spam exempt (role)\nExample: filter spam exempt @Moderator```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filterspam_exempt(self, ctx: commands.Context, role: discord.Role):
        gg = self.guild_filter_settings.get(ctx.guild.id)
        if not gg:
            return await utils.send_issue(ctx, f"Filtering for **spam** does not exist")
        
        
        current_eroles = gg.get("exempt_roles") or []
        if role.id in gg.get("exempt_roles", []):
            current_eroles.remove(role.id)
            self.guild_filter_settings[ctx.guild.id] = {
                **gg,
                "exempt_roles": current_eroles
            }
            await self.dbb.update_one({"guild_id": ctx.guild.id}, {"$set": {"exempt_roles": current_eroles}})
            return await utils.send_blurple(ctx, f"No longer ignoring **spam** from members with {role.mention}")
        
        current_eroles = current_eroles + [role.id]
        await self.dbb.update_one({"guild_id": ctx.guild.id}, {"$set": {"exempt_roles": current_eroles}})
        
        self.guild_filter_settings[ctx.guild.id] = {
            **gg,
            "exempt_roles": current_eroles
        }
        return await utils.send_blurple(ctx, f"Now ignoring **spam** from members with {role.mention}")


    
    @filterspam_exempt.command(name='list', aliases=['exempts'], description='View the exempted roles from the spam filter', usage='manage server', brief='none', help='```Syntax: filter spam exempt list```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filterspam_exempt_list(self, ctx: Context):
        gg = self.guild_filter_settings.get(ctx.guild.id)
        if not gg:
            return await utils.send_issue(ctx, f"Filtering for **spam** does not exist")
        
        if len(gg.get("exempt_roles")) == 0:
            return await utils.send_issue(ctx, f"No roles are exempted from the **spam** filter")
        
        roles = [f"<@&{r}>" for r in gg.get("exempt_roles")]
        embed = discord.Embed(title='Exempt Roles for spam', description='\n'.join(roles), color=discord.Color.dark_gray())
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        return await ctx.paginate(embed)
    
    
        
    @filter.group(name='invites', description='Filter invites from being sent inside your server', aliases=['invs', 'inv','invite'], usage='manage server', brief='subcommand', help='```Syntax: filter invites (subcommand)\nExample: filter invites on```')
    async def filterinvites(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            return
    
    @filterinvites.command(name='on', aliases=['enable', 'turnon', 'yes', 'activate'], description='Enable invite filtering', usage='manage server', brief='none', help='```Syntax: filter invites on```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filterinvites_on(self, ctx: commands.Context):
        finder = await self.filt_inv.find_one({"guild_id": ctx.guild.id})
        if finder is None:
            trigger = discord.AutoModTrigger(
                type=discord.AutoModRuleTriggerType.keyword,
                regex_patterns=[
                    r"(https?://)?(www.)?(discord.(gg|io|me|li)|discordapp.com/invite|discord.com/invite)/.+[a-z]"
                ],
            )
            mod = await ctx.guild.create_automod_rule(
                name=f"kyos-noinvites",
                event_type=discord.AutoModRuleEventType.message_send,
                trigger=trigger,
                enabled=True,
                actions=[
                    discord.AutoModRuleAction(
                        custom_message=f"kyos filtering // invite blocked"
                    )
                ],
                reason=f"filtering setup by: {ctx.author.display_name}",
            )
            await self.filt_inv.insert_one({"guild_id": ctx.guild.id, "rule_id": mod.id})
            return await utils.send_blurple(ctx, f"**invite filtering** has now been **enabled**")
        else:
            return await utils.send_error(ctx, f"**invite filtering** has already been enabled")
    
    
    @filterinvites.command(name='off', aliases=['disable', 'deactivate', 'turnoff', 'of', 'no'], description='Disable invite filtering', usage='manage server', brief='none', help='```Syntax: filter invites off```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def filterinvites_off(self, ctx: commands.Context):
        finderr = await self.filt_inv.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**invite filtering** has not been setup")
        
        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            return await utils.send_error(ctx, f"invalid **automod rule,** please setup **invite filtering** again")
        await mod.delete(reason=f"invite filtering reset by: {ctx.author.display_name}")
        await self.filt_inv.delete_many({"guild_id": ctx.guild.id})
        return await utils.send_blurple(ctx, f"**invite filtering** has been reset")
    
    @filterinvites.command(name='exempt', aliases=['wl', 'whitelist', 'bypass', 'allow'], description='Bypass a channel from invite filtering',  usage='manage server', brief='channel', help='```Syntax: filter invites (channel)\nExample: filter invites #self-promo```')        
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(3, 9, commands.BucketType.member)
    async def filterinvites_exem(self, ctx: commands.Context, channel: discord.TextChannel):
        finderr = await self.filt_inv.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**invite filtering** has not been setup")

        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            return await utils.send_error(ctx, f"invalid **automod rule,** please setup **invite filtering** again")

        if channel.id in mod.exempt_channel_ids:
            channels = mod.exempt_channels
            channels.remove(channel)
            await mod.edit(
                exempt_channels=channels, reason=f"exempt channels edited by: {ctx.author.display_name}"
            )
            return await utils.send_blurple(ctx, f"{channel.jump_url} is **no longer** exempt from **invite filtering**")

        channels = mod.exempt_channels
        channels.append(channel)
        await mod.edit(
            exempt_channels=channels, reason=f"exempt channels edited by: {ctx.author.display_name}"
        )
        await utils.send_blurple(ctx, 
            f"{channel.mention} is now **exempt** from **invite filtering**"
        )
    
    @filter.group(name='snipe', aliases=['snp', 'snpe'], description='Configure the snipe filtering', help='```Syntax: filter snipe (subcommand)```', usage='premium', brief='subcomamnd')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 11, commands.BucketType.member)
    async def filtersnipe(self, ctx: Context) -> discord.Message:
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, comman=ctx.command.qualified_name)
    
    @filtersnipe.command(name='images', aliases=['imgs', 'img'], description='Filter images from being shown in snipe', usage='premium', brief='on/off', help='```Syntax: filter snipe images (on/off)\nfilter snipe images on```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 11, commands.BucketType.member)
    async def filtersnipeimages(self, ctx: Context, toggle: typing.Literal["on", "off"]):
        await self.update_cache(ctx.guild.id, "images", toggle)
        await utils.send_blurple(ctx, f"{'Added' if toggle == 'on' else 'Removed'} **images** filter for the `snipe` command")
        
    @filtersnipe.command(name='invites', aliases=['invs', 'inv'], description='Filter invites from being shown in snipe', usage='premium', brief='on/off', help='```Syntax: filter snipe invites (on/off)\nfilter snipe invites on```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 11, commands.BucketType.member)
    async def filtersnipeinvites(self, ctx: Context, toggle: typing.Literal["on", "off"]):
        await self.update_cache(ctx.guild.id, "invites", toggle)
        await utils.send_blurple(ctx, f"{'Added' if toggle == 'on' else 'Removed'} **invite** filter for the `snipe` command")
    
    @filtersnipe.command(name='links', aliases=['lnks', 'link'], description='Filter links from being shown in snipe', usage='premium', brief='on/off', help='```Syntax: filter snipe links (on/off)\nfilter snipe links on```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 11, commands.BucketType.member)
    async def filtersnipelinks(self, ctx: Context, toggle: typing.Literal["on", "off"]):
        await self.update_cache(ctx.guild.id, "links", toggle)
        await utils.send_blurple(ctx, f"{'Added' if toggle == 'on' else 'Removed'} **links** filter for the `snipe` command")
    
    @filtersnipe.command(name='music', aliases=['mp4', 'mp3'], description='Filter music files from being shown in snipe', usage='premium', brief='on/off', help='```Syntax: filter snipe music (on/off)\nfilter snipe music on```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 11, commands.BucketType.member)
    async def filtersnipemusic(self, ctx: Context, toggle: typing.Literal["on", "off"]):
        await self.update_cache(ctx.guild.id, "mp4", toggle)
        await utils.send_blurple(ctx, f"{'Added' if toggle == 'on' else 'Removed'} **MP4/video** filter for the `snipe` command")
        
    @filterinvites.command(name='whitelisted', aliases=['exempted'], description='View the whitelisted invite filter channels', usage='manage server', brief='none', help='```Syntax: filter invites whitelisted```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(3, 15, commands.BucketType.member)
    async def filterinvites_wled(self, ctx: Context):
        finderr = await self.filt_inv.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**invite filtering** has not been setup")

        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            return await utils.send_error(ctx, f"invalid **automod rule,** please setup **invite filtering** again")
        
        if len(mod.exempt_channel_ids) == 0:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **exempt** channels have been setup", color=discord.Color.dark_gray()))
        
        list_ = [f"<#{c}>" for c in mod.exempt_channel_ids]
        embed = discord.Embed(description='\n'.join(list_), color=discord.Color.dark_gray(), title='Invite Filter Whitelist')
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        return await ctx.paginate(embed)
    
    @filter.command(
        aliases = ['img', 'settings'],
        usage = 'manage_messages',
        description = 'Filter images from being sent in specified channels.',
        brief = 'channel',
        help = "```Syntax: filter images <channel>\nExample: filter images #general```"
    )
    @utils.guild_perms(manage_channels=True)
    @commands.cooldown(2, 5, commands.BucketType.member)
    async def images(self, ctx, channel: discord.TextChannel, flags: Flags=None):
        check = await self.image.find_one({'guild_id': ctx.guild.id})
        if check and channel.id in check['channel']:
            await self.image.update_one({'guild_id': ctx.guild.id}, {"$pull": {"channel": channel.id}})
            self.cacheImages.restart()
            return await utils.send_blurple(ctx, f"**image filtering** is no longer setup in {channel.jump_url}")
        elif check and channel.id not in check['channel']:
            await self.image.update_one({'guild_id': ctx.guild.id}, {"$push": {"channel": channel.id}})
            self.cacheImages.restart()
            return await utils.send_blurple(ctx, f"**image filtering** is now setup in {channel.jump_url}")
        else:
            await utils.send_blurple(ctx, f"**image filtering** is now setup in {channel.jump_url}")
            await self.image.insert_one({'guild_id': ctx.guild.id, 'channel': [channel.id], 'settings': 'enabled', 'punishment': 'mute'})
            self.cacheImages.restart()
    
    @commands.command(
        aliases=['imglocked'],
        description="View all of the image-locked channels",
        brief='none',
        help="```Syntax: imglocked```",
        usage='manage_guild'
    )
    @commands.guild_only()
    @utils.guild_perms(manage_channels=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def imagelocked(self, ctx: Context):
        try:
            # Fetch the guild settings for image-locking
            find = await self.imglock.find_one({'guild_id': ctx.guild.id})
            
            if not find or not find.get("channel"):
                return await utils.send_error(ctx, "No **image locked** channels")

            channels_ = find.get("channel")

            # Prepare the embed for displaying image-locked channels
            content = discord.Embed(title=f"Image Locked Channels", color=discord.Color.dark_gray())
            content.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
            ls = [f"<#{str(channel)}>" for channel in channels_]
            
     
            if len(channels_) == 0:
                return await utils.send_issue(ctx, f"No **image locked** channels.")
            
            content.timestamp = ctx.message.created_at
            content.description = "\n".join(ls)
            
            # Use pagination for long lists
            await ctx.paginate(content)

        except Exception as e:
            # Log the exception if something goes wrong
            return await utils.send_error(ctx, f"An error occurred: {str(e)}")

    
    @commands.command(
        aliases=['imgfiltered'],
        description="View all of the image filtered channels  ",
        brief='user',
        help="```Syntax: imglocked```",
        usage='manage_guild'
    )
    @commands.guild_only()
    @utils.guild_perms(manage_channels=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def imagefiltered(self, ctx: Context):
        try:
            find = await self.image.find_one({'guild_id': ctx.guild.id})
            if not find or find and not find.get("channel"):
                return await utils.send_error(ctx, "No **image filtered** channels found.")
            
            channels_ = find.get("channel")
            
            content = discord.Embed(title=f"Image Filtered Channels", color=discord.Color.dark_gray())
            content.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
            rows = []
            for index, chan_id in enumerate(await channels_.to_list(length=30), start=1):
                rows.append(f"**``{index}.``** <#{chan_id}>")
            if len(rows) == 0:
                return await utils.send_issue(ctx, f"No **image filtered** channels.")
            content.set_footer(text=f"{len(rows)} entries", icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
            content.timestamp = ctx.message.created_at
            content.description = "\n".join(rows)
            await ctx.paginate(content)
        except Exception as e:
            return
        
    @filter.command(
        usage = 'manage_messages',
        description = 'Lock a channel to post images only.',
        aliases=['imglock', 'imglck'],
        brief = 'channel',
        help = "```Syntax: filter imagelock <channel>\nExample: filter imagelock #media```"
    )
    @utils.guild_perms(manage_channels=True)
    @commands.cooldown(2, 5, commands.BucketType.member)
    async def imagelock(self, ctx, channel: discord.TextChannel, flags: Flags=None):
        check = await self.imglock.find_one({'guild_id': ctx.guild.id})
        if check and channel.id in check['channel']:
            await self.imglock.update_one({'guild_id': ctx.guild.id}, {"$pull": {"channel": channel.id}})
            self.cacheImageLock.restart()
            return await utils.send_blurple(ctx, f"**image lock** is no longer setup in {channel.jump_url}")
        elif check and channel.id not in check['channel']:
            await self.imglock.update_one({'guild_id': ctx.guild.id}, {"$push": {"channel": channel.id}})
            self.cacheImageLock.restart()
            return await utils.send_blurple(ctx, f"**image lock** is now setup in {channel.jump_url}")
        else:
            await utils.send_blurple(ctx, f"**image lock** is now setup in {channel.jump_url}")
            await self.imglock.insert_one({'guild_id': ctx.guild.id, 'channel': [channel.id], 'settings': 'enabled', 'punishment': 'mute'})
            self.cacheImageLock.restart()
    
    @filter.command(name='add', description='Add a word for kyos to filter', aliases=['new', 'allow'], brief='word', help='```Syntax: filter add (word)\nExample: filter add hoe```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(3, 15, commands.BucketType.member)
    async def fadd(self, ctx: commands.Context, *, word: str):
        if len(word) > 25:
            return await utils.send_error(ctx, f"**word length** cannot exceed **25 characters**")
        asa__ = await self.word_filter_db.find_one({"guild_id": ctx.guild.id})
        if asa__ is None:
            trigger = discord.AutoModTrigger(
                type=discord.AutoModRuleTriggerType.keyword, keyword_filter=["*" + word + "*"]
            )
            mod = await ctx.guild.create_automod_rule(
                name=f"kyos-wordfilter",
                event_type=discord.AutoModRuleEventType.message_send,
                trigger=trigger,
                enabled=True,
                actions=[
                    discord.AutoModRuleAction(
                        custom_message=f"kyos filtering // message blocked"
                    )
                ],
                reason=f"filtering setup by: {ctx.author.display_name}",
            )
            await self.word_filter_db.insert_one({"guild_id": ctx.guild.id, "rule_id": mod.id})
            return await utils.send_blurple(ctx, f"The word `{word}` is now being **filtered**")
        else:
            try:
                mod = await ctx.guild.fetch_automod_rule(asa__.get("rule_id"))
            except:
                return await utils.send_error(ctx, f"invalid **automod rule,** please setup **word filtering** again")
            filters = mod.trigger.keyword_filter
            filters.append("*" + word + "*")
            await mod.edit(
                trigger=discord.AutoModTrigger(
                    type=discord.AutoModRuleTriggerType.keyword, keyword_filter=filters
                ),
                reason=f"word filtering edited by: {ctx.author.display_name}",
            )
            return await utils.send_blurple(ctx, f"The word `{word}` is now being **filtered**")
        
    @filter.command(name='exempt', aliases=['whitelist', 'wl', 'bypass'], description='Exempt a channel from word filtering', usage='manage server', help='```Syntax: filter wl (channel)\nExample: filter wl #admins```', brief='channel')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(3, 15, commands.BucketType.member)
    async def fexempt(self, ctx: commands.Context, channel: discord.TextChannel):
        finderr = await self.word_filter_db.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**Word filtering** has not been setup")

        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            return await utils.send_error(ctx, f"Invalid **automod rule,** please setup **word filtering** again")

        if channel.id in mod.exempt_channel_ids:
            channels = mod.exempt_channels
            channels.remove(channel)
            await mod.edit(
                exempt_channels=channels, reason=f"exempt channels edited by: {ctx.author.display_name}"
            )
            return await utils.send_blurple(ctx, f"{channel.jump_url} is **no longer** exempt from **word filtering**")

        channels = mod.exempt_channels
        channels.append(channel)
        await mod.edit(
            exempt_channels=channels, reason=f"exempt channels edited by: {ctx.author.display_name}"
        )
        await utils.send_blurple(ctx, 
            f"{channel.mention} is now **exempt** from **word filtering**"
        )
        
    @filter.command(name='whitelisted', aliases=['exempted'], description='View the whitelisted word filter channels', usage='manage server', brief='none', help='```Syntax: filter whitelisted```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(3, 15, commands.BucketType.member)
    async def fwled(self, ctx: Context):
        finderr = await self.word_filter_db.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**word filtering** has not been setup")

        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            return await utils.send_error(ctx, f"invalid **automod rule,** please setup **word filtering** again")
        
        if len(mod.exempt_channel_ids) == 0:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **exempt** channels have been setup", color=discord.Color.dark_gray()))
        
        list_ = [f"<#{c}>" for c in mod.exempt_channel_ids]
        embed = discord.Embed(description='\n'.join(list_), color=discord.Color.dark_gray(), title='Word Filter Whitelist')
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        await ctx.paginate(embed)
        
    @filter.command(name='remove', aliases=['disallow'], brief='word', help='```Syntax: filter remove (word)\nExample: filter remove hoe```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def fremove(self, ctx, *, word: str):
        if len(word) > 25:
            return await utils.send_error(ctx, f"**Character length** cannot exceed **25 characters**")
        finderr = await self.word_filter_db.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            await self.word_filter_db.delete_many({"guild_id": ctx.guild.id})
            return await utils.send_error(ctx, f"**Word filtering** has not been setup. Add a **new** filtered word to setup.")
        
        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            return await utils.send_error(ctx, f"**Automod rule** is **invalid**, please reset word filtering.")

        filters = mod.trigger.keyword_filter

        if not "*" + word + "*" in filters:
            return await utils.send_error(ctx, f"The word `{word}` is not a filtered word")
        
        filters.remove("*" + word + "*")
        await mod.edit(
            trigger=discord.AutoModTrigger(
                type=discord.AutoModRuleTriggerType.keyword, keyword_filter=filters
            ),
             reason=f"word filtering edited by: {ctx.author.display_name}",
        )
        return await utils.send_blurple(ctx, f"The word `{word}` has been **removed** from filtering")
    
    @filter.command(name='clear', aliases=['delall', 'remall', 'wipe'], description='Remove all filtered words', usage='manage server', brief='none', help='```Syntax: filter remall```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(1, 30,  commands.BucketType.member)
    async def fclear(self, ctx: commands.Context):
        finderr = await self.word_filter_db.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**word filtering** has not been setup")
        
        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            return await utils.send_error(ctx, f"invalid **automod rule,** please setup **word filtering** again")
        await mod.delete(reason=f"word filtering reset by: {ctx.author.display_name}")
        await self.word_filter_db.delete_many({"guild_id": ctx.guild.id})
        return await utils.send_blurple(ctx, f"**word filtering** has been reset")
    
    @filter.command(
        name='list',
        aliases=['view'],
        description='View the filtered words',
        brief='none',
        usage='manage server',
        help='```Syntax: filter list```'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_guild=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def flist(self, ctx: Context):
        finderr = await self.word_filter_db.find_one({"guild_id": ctx.guild.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**Word filtering** has not been setup")
        
        try:
            mod = await ctx.guild.fetch_automod_rule(finderr.get("rule_id"))
        except:
            await self.word_filter_db.delete_many({"guild_id": ctx.guild.id})
            return await utils.send_error(ctx, f"Invalid **automod rule.** Please setup **word filtering** again")

        filters = [f"{w[1:][:-1]}" for w in mod.trigger.keyword_filter]
        if len(filters) == 0:
            return await utils.send_error(ctx, f"Filtering **AutoMod** rule has been created, but no words are being filtered.")

        words = [word.strip("[]'") for word in filters]
        embed = discord.Embed(
            title='Filtered Words',
            description="\n".join(words),  
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.set_footer(text=f"{len(words)} entries")
        embed.timestamp = ctx.message.created_at

        return await ctx.paginate(embed)

    
async def setup(bot):
    await bot.add_cog(filtering(bot))         