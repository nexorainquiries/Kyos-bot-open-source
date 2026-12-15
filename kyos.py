
import discord
import asyncio
import sys
from helpers.context import Context
import datetime
import os
from discord import app_commands
from discord.ext import commands
from helpers.utilities.handler import ensure_future
import re
import pymongo
from discord.ui import Select
from dotenv import load_dotenv
import builtins
from typing import Any
import platform
import helpers.interaction
from discord.ext import tasks
from discord.gateway import DiscordWebSocket
from _db_initiator import *
from kyos_core.utils import *

load_dotenv()
import topgg
BOT_TOKEN = os.getenv("BOT_TOKEN")
collection = db["guilds"]
blacklist = db["blacklist"]
premium = db["premium"]
tempvc_db = db["temp_vc"]
warnings = db["warnings"]
nicknames_db = db['nicknames']
snipe_db = db["snipe"]
snipe_r_db = db["snipe_r"]
snipe_e_db = db["snipe_e"]
antiraid = db["antiraid"]
antiinvite = db["antiInvite"]
antiraidlogs = db["antiraidLogs"]
autorole = db["autorole"]
commands_status_db = db['commandStatus']
jail_1 = db['guildJail']
boosmsg = db['boostmsg']
cmdalia = db['cmdaliases']
jail_2 = db['userJail']
dbmain = db['antinukeServers']
db2 = db['antinukeSettings']
logs = db['antinukeLogs']
dbbackup = db['antinukeServersBackups']
joindm_db = db['joindm']
db2backup = db['antinukeSettingsBackups']
limitsbackup = db['antinukeLimitsBackup']
settings = db['antinukeSettings']
data = db["antinukeServers"]
limits = db['antinukeLimits']
channelFind = db['antinukeLogs']
image = db['imagefilter']
wordfilerr = db['wordfilter']
kickdm_db = db['kicks']
kick_df = db['kickdm']
banmsg_db = db['banMsg']
bandm_db = db['bandm']
hban = db['hardban']
imglock = db['imagelock']
mute_r_db = db['mute_r']
bureminder = db['breminder']
mutes_db = db['mutes']
give = db['giveaways']
links_db = db['links']
fakeperms_db = db['fakeperms']
twitch = db['twitch']
userhisto = db['userHistory']
namehistory_db = db['nameHistory']
import aiocache
commandrestrict = db['commandRestrict']

try:
    client.admin.command('ping')
    print("--- DATABASE IS WORKING")
except:
    pass
    pass 

async def mobile_identify(self):
    payload = {
        "op": self.IDENTIFY,
        "d": {
            "token": BOT_TOKEN,
            "properties": {
                "$os": "Discord iOS",
                "$browser": "Discord iOS",
                "$device": "iOS",
                "$referrer": "",
                "$referring_domain": "",
            },
            "compress": True,
            "large_threshold": 250,
        },
    }

    if self.shard_id is not None and self.shard_count is not None:
        payload["d"]["shard"] = [self.shard_id, self.shard_count]

    state = self._connection
    if state._activity is not None or state._status is not None:
        payload["d"]["presence"] = {
            "status": state._status,
            "game": state._activity,
            "since": 0,
            "afk": True,
        }
        if state._intents is not None:
            payload["d"]["intents"] = state._intents.value
    await self.call_hooks("before_identify", self.shard_id, initial=self._initial_identify)
    await self.send_as_json(payload)

discord.gateway.DiscordWebSocket.identify = mobile_identify

cache = aiocache.SimpleMemoryCache()

os.environ["JISHAKU_NO_UNDERSCORE"] = "True"
os.environ["JISHAKU_NO_DM_TRACEBACK"] = "True"
os.environ["JISHAKU_HIDE"] = "True"
os.environ["JISHAKU_FORCE_PAGINATOR"] = "True"
os.environ["JISHAKU_RETAIN"] = "True"
from discord.ext.commands import Command
import typing

intents = discord.Intents.default()
intents.members = True
intents.guilds = True   
intents.message_content = True
intents.reactions = True
intents.presences = True
intents.voice_states = True  


self_prefix = db['selfprefix']



import logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s %(levelname)s: %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S')

logger = logging.getLogger('discord')
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
file_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))
logger.addHandler(file_handler)
class kyosStart(commands.AutoShardedBot):
    def __init__(self):
        self.global_cd = commands.CooldownMapping.from_cooldown(7, 18, commands.BucketType.member)
        self.an_events = {}
        self.an_cache = {}
        self.an_penalty = {}
        self.alias_cache = {}
        self.restrict_cmds = {}
        self.prefix_cache = {}
        self.ignore_cache = {}
        self.command_status = {}
        self.jail_cache = {}
        self.jail_role_cache = {}
        self.log_caching = {}
        self.snipe_filter = {}
        self.prem_cache = {
            'premium_users_tier_3': set(), 
            'premium_users_tier_2': set(), # Cache premium tier 2 user IDs
            'premium_users_tier_1': set(), # Cache premium tier 1 user IDs
            'premium_guilds': {} # Existing premium guild cache
        }
        super().__init__(
            command_prefix=self.get_prefix,
            intents=intents,
            shard_count=3,
            shard_ids=[0, 1, 2],
            help_command=None,
            allowed_mentions=discord.AllowedMentions(everyone=False, users=True, roles=True, replied_user=False),
            case_insensitive=True,
            member_cache_flags=discord.MemberCacheFlags.all(),
            chunk_guilds_at_startup=False,
            owner_ids=[1402736751633498314, 954588920203595796, 1213192205758504970],
            activity=discord.CustomActivity(name="🔗 https://kyosbot.xyz")
        )

   
    async def get_context(self, origin: discord.Message, *, cls=None) -> Context:
        return await super().get_context(
            origin,
            cls=cls or Context,
        )
    
    async def command_restrictions(self, ctx: commands.Context) -> bool:
        command_name = str(ctx.command.qualified_name)
        if ctx.guild.id in self.restrict_cmds:
            restrictions = self.restrict_cmds[ctx.guild.id]
            if command_name in restrictions:
                restriction = restrictions[command_name]
                role_id = restriction.get("role_id")
                channel_id = restriction.get("channel_id")

                if role_id and ctx.author.get_role(role_id) is None:
                    await ctx.send(embed=discord.Embed(color=discord.Color.yellow(), description=f"<:kyos_warning:1242604690852679741 {ctx.author.mention}: You don't have the **required role** to use: `{ctx.command.qualified_name}`"))
                    return False
                
                if channel_id and ctx.channel.id != channel_id:
                    await ctx.send(embed=discord.Embed(color=discord.Color.yellow(), description=f"<:kyos_warning:1242604690852679741 {ctx.author.mention}: This command **may only** be used in <#{channel_id}>"))
                    return False
            return True

        return True

    async def disabled_cmd_check(self, ctx: commands.Context) -> bool:
        if ctx.author.guild_permissions.administrator:
            return True
        cmd_status = self.command_status.get(ctx.guild.id, {}).get('disabled', {})
        disabled = cmd_status.get(ctx.command.name)

        if disabled == "all":
            await ctx.send(embed=discord.Embed(description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: Command `{ctx.command.qualified_name}` is **disabled** in {ctx.channel.mention}", color=discord.Color.yellow()), delete_after=25)
            return False
        if isinstance(disabled, list) and str(ctx.channel.id) in disabled:
            await ctx.send(embed=discord.Embed(description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: Command `{ctx.command.qualified_name}` is **disabled** in {ctx.channel.mention}", color=discord.Color.yellow()), delete_after=25)
            return False

        return True
    
    def check_message(self, message: discord.Message) -> bool:
        if not self.is_ready() or message.author.bot or not message.guild:
            return False

        return True
    
    async def load_prefix_cache(self):
        async for record in collection.find({}):
            guild_id = record['guild_id']
            prefix = record.get('prefix', ',') 
            self.prefix_cache[guild_id] = prefix

    async def get_prefix(self, message: discord.Message) -> Any:
        guild_id = message.guild.id if message.guild else None
        user_id = message.author.id
        
        self_pre = await self_prefix.find_one({"user_id": user_id})
        
        prefixes = set()
        default_prefix = ","

        if self_pre is not None:
            prefixes.add(self_pre['prefix'])

        if guild_id in self.prefix_cache:
            prefixes.add(self.prefix_cache[guild_id])
        else:
            prefixes.add(default_prefix) 
   
        return commands.when_mentioned_or(*prefixes)(self, message)

    # async def get_prefix(self, message: discord.Message) -> Any:
    #     guild_id = message.guild.id if message.guild else None
    #     user_id = message.author.id

    #     # Fetch user-specific prefix
    #     self_pre = await self_prefix.find_one({"user_id": user_id})
    #     prefixes = set()
    #     default_prefix = ";"

    #     if self_pre is not None:
    #         prefixes.add(self_pre['prefix'])

    #     # Fetch guild-specific prefix
    #     if guild_id in self.prefix_cache:
    #         prefixes.add(self.prefix_cache[guild_id])
    #     else:
    #         prefixes.add(default_prefix)

    #     # Ensure the default prefix is always included
    #     return commands.when_mentioned_or(*prefixes)

    async def update_prefix_cache(self, guild_id: int, new_prefix: str):
        self.prefix_cache[guild_id] = new_prefix  
        await collection.update_one({"guild_id": guild_id}, {"$set": {"prefix": new_prefix}}, upsert=True)

    @property
    def members(self):
        return list(self.get_all_members())

    @property
    def channels(self):
        return list(self.get_all_channels())

    @property
    def text_channels(self):
        return list(
            filter(
                lambda channel: isinstance(channel, discord.TextChannel),
                self.get_all_channels(),
            )
        )

    @property
    def voice_channels(self):
        return list(
            filter(
                lambda channel: isinstance(channel, discord.VoiceChannel),
                self.get_all_channels(),
            )
        )
      
    async def on_message(self, message: discord.Message) -> None:
        if not self.check_message(message):
            return

        if (
            message.guild.system_channel_flags.premium_subscriptions
            and message.type
            in (
                discord.MessageType.premium_guild_subscription,
                discord.MessageType.premium_guild_tier_1,
                discord.MessageType.premium_guild_tier_2,
                discord.MessageType.premium_guild_tier_3,
            )
        ):
            self.dispatch(
                "member_boost",
                message.author,
            )

        await self.process_commands(message)

    async def refresh_blacklist_cache(self):
        while True:
            try:
                blacklisted_users = await blacklist.find({}, {"user_id": 1}).to_list(None)
                user_ids = {entry.get("user_id") for entry in blacklisted_users}  

                await cache.set("blacklisted_users", user_ids, ttl=1200)  

            except Exception as e:
                print(f"Error updating blacklist cache: {e}")

            await asyncio.sleep(150)

    async def is_blacklisted(self, user_id: int) -> bool:
        blacklisted_users = await cache.get("blacklisted_users") or set()
        return user_id in blacklisted_users
    

    async def setup_hook(self):
        for file in os.listdir("./cogs"):
            if file.endswith(".py"):
                try:
                    await self.load_extension("cogs." + file[:-3])
                    print(f"Loaded cog: {file[:-3]}")
                except Exception as e:
                    print(f"Failed to load cog {file[:-3]}: {e}")

        try:
            await self.load_extension("jishaku")
        except Exception as e:
            print(f"Failed to load jishaku: {e}")

        await main(os.getenv("dbl_token")) 
        update_stats.start()
        await self.load_prefix_cache()
        self.loop.create_task(self.refresh_blacklist_cache())
        self.add_check(self.command_restrictions)
        self.add_check(self.disabled_cmd_check)


builtins.bot = kyosStart()
bot = builtins.bot


def __init__(self, bot):
    self.bot = bot

@bot.check
async def ignore_check(ctx):
    global bot
    guild_id = ctx.guild.id
    if (guild_id not in bot.ignore_cache 
        or ctx.author.id == ctx.guild.owner_id 
        or ctx.author.guild_permissions.administrator):
        return True

    ignore_data = bot.ignore_cache[guild_id]


    author_roles = [role.id for role in ctx.author.roles]
    author_id = ctx.author.id
    channel_id = ctx.channel.id
    
    if ctx.command.qualified_name in ignore_data.get("whitelisted", []):
        return True

 
    if any(role_id in ignore_data.get('roles', []) for role_id in author_roles):
        return False
    
    if author_id in ignore_data.get('members', []):
        return False

    if channel_id in ignore_data.get('channels', []):
        return False

    return True 






chunked_guilds = set()

@bot.before_invoke
async def chunk_guild(ctx: commands.Context) -> None: #// chunking function, edited to reduce slowness
    
    if ctx.guild and not ctx.guild.chunked and ctx.guild.id not in chunked_guilds:
        chunked_guilds.add(ctx.guild.id)  
        asyncio.create_task(ctx.guild.chunk(cache=True))  



async def main(dbl_token):
    bot.topggpy = topgg.DBLClient(bot, dbl_token)

@tasks.loop(hours=12)
async def update_stats():
    try:
        await bot.topggpy.post_guild_count()
        print('Top.gg API | Posted server count, WOOP WOOP!!!')
    except Exception as e:
        print(f'Top.gg API | Failed to post server count: {e}')

@bot.check
async def userbl(ctx):
    found = await blacklist.find_one({"user_id": ctx.author.id})
    if found is not None:
        await ctx.send("Well... seems you've been blacklisted from **using kyos,** please contact us [here](https://discord.gg/kyos)")
        return False
    else: return True
    
@bot.check
async def cooldown_check(ctx):
	if str(ctx.invoked_with).lower() == "help":
		return True
	bucket = bot.global_cd.get_bucket(ctx.message)
	retry_after = bucket.update_rate_limit()
	if retry_after:
		raise commands.CommandOnCooldown(bucket, retry_after, commands.BucketType.member)
	return True

@bot.event
async def on_ready():
    py_ver = platform.python_version()
    print(f"|| Kyos successfully booted.\n-///\nRunning Discord v{discord.__version__}\nPython version: v{py_ver}\n///-")

        
@bot.event
async def on_socket_event_type(event_type):
    if event_type == "GUILD_MEMBERS_CHUNK":
        print("chunking a guild rn")

@bot.event
async def on_guild_join(guild: discord.Guild): 
    
    # if len(guild.members) < 30:
    #     await guild.leave()
    #     return
    
    is_blacklisted = await blacklist.find_one({"_id": guild.id})

    if is_blacklisted:
        await guild.leave()
        return
    
    guild_find = await collection.find_one({"guild_id": guild.id})
    
    if guild_find:
        return

    
    await ensure_future(guild.chunk(cache=True))

    await collection.update_one(
        {"guild_id": guild.id},
        {
            "$setOnInsert": {
                "guild_id": guild.id,
                "log_channel_id": None,
                "snipe_wl": [],
                "snipe": False,
                "prefix": ",",
                "mod": None,
                "server": None,
                "member": None,
                "messages": None,
                "modlogs": None,
                "premium_tier": 0,
                "premium_guild": False,
            }
        },
        upsert=True,
    )

    embed = discord.Embed(
        color=discord.Color.dark_gray(),
    )
    embed.set_thumbnail(url=guild.me.avatar)
    embed.set_author(name='Welcome to kyos!', icon_url=guild.me.avatar.url)

    embed.add_field(
        name="",
        value=(
            "The core of using a bot is its prefix."
            " It is set to `,` by **default** but it is also customizable, "
            "so if you don't like this prefix, you can always change it with the `prefix set (prefix)` command!"
        ),
        inline=False,
    )
    embed.add_field(
        name="**Moderation, Protections, Server 🛡️**",
        value=(
            "If you would like to customize the protections, moderation, or server management"
            " please follow [this](https://docs.kyosbot.xyz/moderation/systems) page."
        ),
        inline=False,
    )
    embed.add_field(
        name="**Documentation, commands, help 📚**",
        value=(
            "You can always visit our [documentation](https://docs.kyosbot.xyz) "
            "and view the list of commands that are available [here](https://kyosbot.xyz/commands/)"
            "\n- Need more help? Feel free to join our [Support Server](https://discord.gg/kyos)!"
        ),
            )
    embed.timestamp = datetime.datetime.now()
    embed.set_footer(text='Want the premium kyos? We are running a sale right now, dont miss out!')
    view = discord.ui.View()
    item = discord.ui.Button(style=discord.ButtonStyle.url, label="Server", url="https://discord.gg/kyos")
    item2 = discord.ui.Button(style=discord.ButtonStyle.url, label="Website", url="https://kyosbot.xyz")
    item3 = discord.ui.Button(style=discord.ButtonStyle.url, label="Documentation", url="https://docs.kyosbot.xyz")
    view.add_item(item=item)
    view.add_item(item=item2)
    view.add_item(item=item3)
    
    try:
        if channel := discord.utils.find(
            lambda c: c.permissions_for(guild.me).embed_links, guild.text_channels
        ):
            await channel.send(embed=embed, view=view)
    except discord.HTTPException:
        pass;return

async def delete_from_all_collections(query):
    
    collections = await db.list_collection_names()

    for collection_name in collections:
        if collection_name in ['premium', 'premium_servers']:
            continue
        collection = db[collection_name]
        await collection.delete_many(query)


@bot.event
async def on_command(ctx):
    if ctx.command and ctx.command.qualified_name.startswith("jishaku"):
        
        raw = ctx.message.content  

        log_channel = bot.get_channel(1404842747235401809)
        if log_channel:

            embed = discord.Embed(
                color=discord.Color.dark_blue()
            )
            embed.add_field(name="User", value=f"{ctx.author}", inline=False)
            embed.add_field(name="Guild", value=f"{ctx.guild.name}", inline=False)
            embed.add_field(name="Channel", value=f"<#{ctx.channel.id}>", inline=False)
            embed.add_field(name="Raw Input", value=f"```\n{raw}\n```", inline=False)
            embed.timestamp = discord.utils.utcnow()

            await log_channel.send(embed=embed)




@bot.event 
async def on_guild_remove(guild):
    q = {"guild_id": guild.id}
    await delete_from_all_collections(q)

async def run() -> None:
    await bot.start(BOT_TOKEN, reconnect=True)

if __name__ == '__main__':
    asyncio.run(run())