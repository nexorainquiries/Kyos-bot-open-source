import discord
from http import client
from discord.ext import commands
import typing
from kyos import bot
import pytz
from helpers.ctxpaginator import Paginator 
import asyncio
import datetime
from kyos_core import utils as utils
from helpers.context import Context
from _db_initiator import db
from discord.ext import tasks
loading = "<a:kyos_loading:1221900467135582331>"
from funcs import *
from kyos_core.mod_utils import ModLogs

from kyos_core.mod_utils import to_object

def convert_params(mod, target, message):
    guild = mod.guild
    user = target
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
        '{moderator}': mod.name,
        '{moderator.avatar}': mod.avatar.url if mod.avatar else '',
        '{moderator.name}': mod.name,
        '{moderator.id}': str(mod.id)
    }
    
    for key, value in replacements.items():
        message = message.replace(key, value)
    
    return message

def shorten(value: str, length: int = 20) -> str:
    if len(value) > length:
        value = value[: length - 2] + (".." if len(value) > length else "").strip()

    return value

class FeatureSelect(discord.ui.Select):
    def __init__(self, ctx: Context):
        self.ctx = ctx
        options = [
            discord.SelectOption(emoji="<:hammer:1289662636413288569>", label="Jail System", description="Setup the jail system"),
            discord.SelectOption(emoji="<:hammer:1289662636413288569>", label="Mute Role", description="Setup the mute role"),
            discord.SelectOption(emoji="<:hammer:1289662636413288569>", label="Antinuke", description="Setup the antinuke system"),
            discord.SelectOption(emoji="<:hammer:1289662636413288569>", label="Antiraid", description="Setup the antiraid system")
        ]
        super().__init__(
            placeholder="Select features to setup",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="setup_features_select"
        )

    async def callback(self, interaction: discord.Interaction):
        selected_feature = self.values[0]

        if selected_feature == "Jail System":
            await interaction.response.send_message("Setting up the Jail System...", ephemeral=True)
            await interaction.message.edit(view=discord.ui.View())
            await self.ctx.invoke(self.ctx.bot.get_command('setupjail'))
        elif selected_feature == "Mute Role":
            await interaction.response.send_message("Setting up the Mute Role...", ephemeral=True)
            await interaction.message.edit(view=discord.ui.View())
            await self.ctx.invoke(self.ctx.bot.get_command('setupmute'))
        elif selected_feature == "Antinuke":
            if interaction.user.id != interaction.guild.owner_id:
                return await interaction.response.send_message("Only the **server owner** may select this option", ephemeral=True)
            await interaction.response.send_message("Setting up antinuke...", ephemeral=True)
            await interaction.message.edit(view=discord.ui.View())
            await self.ctx.invoke(self.ctx.bot.get_command('antinuke on'))
        elif selected_feature == "Antiraid":
            await interaction.response.send_message("Setting up the antiraid...", ephemeral=True)
            await interaction.message.edit(view=discord.ui.View())
            await self.ctx.invoke(self.ctx.bot.get_command('antiraid on'))
            
class SetupFeatures(discord.ui.View):
    def __init__(self, ctx: Context):
        super().__init__()
        self.add_item(FeatureSelect(ctx=ctx))
        
class jailing(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.userhistory_db = db['userhistory']
        self.modstats = db['modStats']
        self.jail_db = db['jail']
        self.twitches = db['twitch']
        self.restrict_cache = self.bot.restrict_cmds
        self.jail_cache = self.bot.jail_cache
        self.restrictcommand = db['commandRestrict']
        self.db11 = db['antiraid']
        self.guilds = db['guilds']
        self.mut_r = db['mute_r']
        self.restrict_cache = self.bot.restrict_cmds
        self.jailCache.start()
        self.jail_role_cache = self.bot.jail_role_cache

    @commands.hybrid_command(name='setup', description="Quickstart setup of kyos' features", aliases=['setp', 'stp'], brief='none', help='```Syntax: setup```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def setup(self, ctx: Context):
        await ctx.send(embed=discord.Embed(title='Feature Setup', color=discord.Color.dark_gray(), description='Please select your desired feature from the **dropdown** below'), view=SetupFeatures(ctx=ctx))

    @tasks.loop(minutes=15)
    async def jailCache(self):
        getDbs = self.jail_db.find({})
        
        async for i in getDbs:  
            guild_id = i['guild_id']
            log = i.get("log", None)
            role = i.get("role", None)
            channel = i.get("channel", None)
            toggle = i.get("toggle", None)
            message = i.get("message", "{user.mention}, you have been jailed! To be unjailed, please contact a server moderator.")
            
            self.jail_cache[guild_id] = {
                'log': log,
                'role': role,
                'channel': channel,
                'toggle': toggle,
                'message': message
            }
            
    @jailCache.before_loop
    async def before_jailCache(self):
        await self.bot.wait_until_ready()
        
    @commands.group(invoke_without_subcommand=True, name='settings', aliases=['setting', 'sttings', 'stt'], description='Edit your servers setting configuration with kyos.', usage='manage server, administrator', help='```Syntax: settings (subcommand) (argument)```', brief='subcommand')
    @utils.guild_perms(manage_guild=True)
    async def settings(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
    
    @settings.command(name='muterole', aliases=['mr', 'muter'],description='Set your servers mute role', usage='manage server, manage roles', brief='role', help='```Syntax: settings muterole (role)\nExample: settings muterole @muted```')
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    @commands.cooldown(1, 8, commands.BucketType.guild)
    async def settings_muterole(self, ctx: commands.Context, role: discord.Role) -> discord.Message:

        
        if utils.dangerous_role(role):
            return await utils.send_error(ctx, f"Roles with **elevated permissions** cannot be set.")
        
        await self.mut_r.update_one({"guild_id": ctx.guild.id}, {"$set": {"role": role.id}}, upsert=True)
        return await utils.send_blurple(ctx, f"**Mute role** has been updated. This may take up to **30 minutes** to update.")
    
    @settings.command(name='jailrole', aliases=['jr', 'jailr'],description='Set your servers jail role', usage='manage server, manage roles', brief='role', help='```Syntax: settings jailrole (role)\nExample: settings jailrole @locked up```')
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    @commands.cooldown(1, 8, commands.BucketType.guild)
    async def settings_jailrole(self, ctx: commands.Context, role: discord.Role) -> discord.Message:
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_error(ctx, f"**Jail system** hasn't been setup in this guild.")
        
        if utils.dangerous_role(role):
            return await utils.send_error(ctx, f"Roles with **elevated permissions** cannot be set.")
        
        await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"role": role.id}}, upsert=True)
        ss = self.jail_cache.get(ctx.guild.id)
        self.jail_cache[ctx.guild.id] = {
            **ss, 
            "role": role.id
        }
        return await utils.send_blurple(ctx, f"**Jail role** has been updated!")

    @settings.command(name='jaillog', aliases=['jlog', 'jl'], description='Set your servers jail log channel', usage='manage server, manage roles', brief='channel', help='```Syntax: settings jaillog (channel)```')
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    @commands.cooldown(1, 8, commands.BucketType.guild)
    async def settings_jaillog(self, ctx: commands.Context, channel: discord.TextChannel) -> discord.Message:
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_error(ctx, f"**Jail system** hasn't been setup in this guild.")
        
        await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"log": channel.id}}, upsert=True)
        ss = self.jail_cache.get(ctx.guild.id)
        self.jail_cache[ctx.guild.id] = {
            **ss, 
            "log": channel.id
        }
        return await utils.send_blurple(ctx, f"**Jail log channel** has been updated!")
    
    @settings.command(name='jailchannel', aliases=['jailchan', 'jc', 'jailchann'], description='Set your servers jail channel', usage='manage server, manage roles', brief='channel', help='```Syntax: settings jailchannel (channel)```')
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    @commands.cooldown(1, 8, commands.BucketType.guild)
    async def settings_jailchan(self, ctx: commands.Context, channel: discord.TextChannel) -> discord.Message:
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_error(ctx, f"**Jail system** hasn't been setup in this guild.")
        
        await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"channel": channel.id}}, upsert=True)
        ss = self.jail_cache.get(ctx.guild.id)
        self.jail_cache[ctx.guild.id] = {
            **ss, 
            "channel": channel.id
        }
        return await utils.send_blurple(ctx, f"**Jail channel** has been updated!")
    
    @settings.command(name='jailmessage', aliases=['jmsg', 'jailmsg', 'jm'], description='Set the jail message', usage='manage server, manage roles', brief='message', help='```Syntax: settings jailmessage (message)```')
    @utils.server_premium()
    @commands.cooldown(1, 9, commands.BucketType.user)
    async def settings_jailmsg(self, ctx: commands.Context, *, message: str) -> discord.Message:
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_error(ctx, f"**Jail system** hasn't been setup in this guild.")
        
        jail_info = self.jail_cache[ctx.guild.id]
        if message == 'view' or message == 'current':
            return await utils.send_blurple(ctx, f"The current **jail message** is set to:\n```{jail_info['message']}```")
        ss = self.jail_cache.get(ctx.guild.id)
        if message == 'reset':
            await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"message": "{user.mention}, you have been jailed! To be unjailed, please contact a server moderator."}}, upsert=True)
            self.jail_cache[ctx.guild.id] = {
                **ss, 
                "message": "{user.mention}, you have been jailed! To be unjailed, please contact a server moderator."
            }
            return await utils.send_blurple(ctx, f"**Jail message** successfully **reset** to default.")
        if len(message) > 300:
            return await utils.send_error(ctx, f"**Jail message** cannot exceed `300` characters (`{len(message)}/300`)")
        
        blacklists = ['giveaway', 'n1gger', 'nitro', 'discord nitro', 'n1gga', 'nigga', 'nigger', 'faggot', 'f4ggot']
        if any(word in message for word in blacklists):
            return await utils.send_error(ctx, f"Your **jail message** contains a **blacklisted word**.")
        
        await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"message": message}}, upsert=True)
        self.jail_cache[ctx.guild.id] = {
            **ss, 
            "message": message
        }
        return await utils.send_blurple(ctx, f"**Jail message** has been updated:\n```{message}```")
    
    @settings.command(name='jailstrip', aliases=['js', 'jailstri', 'stripjail'], description='Set whether jail strips roles or not', usage='manage server, manage roles', brief='on/off', help='```Syntax: settings jailstrip (on/off)```')
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    @commands.cooldown(1, 8, commands.BucketType.guild)
    async def settings_jailstrip(self, ctx: commands.Context, action: typing.Literal['on', 'off'] = 'off') -> discord.Message:
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_error(ctx, f"**Jail system** hasn't been setup in this guild.")
        
        ss = self.jail_cache.get(ctx.guild.id)
        
        if action == 'on':
            await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"toggle": 'on'}}, upsert=True)
            self.jail_cache[ctx.guild.id] = {
                **ss, 
                "toggle": 'on'
            }
            return await utils.send_blurple(ctx, f"**Jail strip** has been **enabled**, user roles **will** now be stripped upon being jailed.")
        else:
            await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"toggle": 'off'}}, upsert=True)
            self.jail_cache[ctx.guild.id] = {
                **ss, 
                "toggle": 'off'
            }
            return await utils.send_blurple(ctx, f"**Jail strip** has been **disabled**, user roles will **no longer** be stripped upon being jailed.")
    
    @settings.command(name='music', aliases=['msc', 'musicchannel'], description='Force the channel music can be played in', usage='administrator', brief='channel', help='```Syntax: settings music (channel)\nExample: settings music #music```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 8, commands.BucketType.guild)
    async def settings_musicchannel(self, ctx: Context, channel: discord.TextChannel):
        cog = self.bot.get_cog('music')
        if not cog:
            return await utils.send_issue(ctx, "Error fetching **music** cog, please [contact the developers](https://discord.gg/h3sUxstPJW)")
            
        commands_to_disable = [command.name for command in cog.get_commands()]
        if not commands_to_disable:
            return await utils.send_issue(ctx, "Error fetching **music** cog, please [contact the developers](https://discord.gg/h3sUxstPJW)")

        for command in commands_to_disable:
            
            await self.restrictcommand.update_one(
                    {'guild_id': ctx.guild.id, 'command_name': command},
                    {'$set': {'channel': channel.id, "role_id": None}}, upsert=True
                )

            
        await utils.send_blurple(ctx, f"Now restricting **music player** to {channel.jump_url}")
        
    
    @settings.command(
        name='configuration',
        aliases=['config', 'viewconfig', 'viewcfg'],
        description="View your server's configuration",
        usage='manage server',
        brief='none',
        help='```Syntax: settings configuration```'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 8, commands.BucketType.guild)
    async def settings_viewconfig(self, ctx: commands.Context) -> discord.Message:
        try:
            pref = self.bot.prefix_cache[ctx.guild.id]
        except KeyError:
            return await utils.send_error(ctx, f"No **prefix** found for this guild, aborting **settings configuration...**") 
        
        guild_id = ctx.guild.id
    

        an_status = (
            "<:check:1340315223055269909>"
            if guild_id in self.bot.an_cache
            else "<:cross:1340315221499187321>"
        )

        gg = await self.db11.find_one({"guild_id": ctx.guild.id})
        antiraid_status = (
            "<:check:1340315223055269909>"
            if gg is not None
            else "<:cross:1340315221499187321>"
        )

        premium_stat = (
            "<:check:1340315223055269909>"
            if ctx.guild.id in self.bot.prem_cache["premium_guilds"]
            else "<:cross:1340315221499187321>"
        )

        gids = await self.guilds.find_one({"guild_id": ctx.guild.id})
        servr = gids.get('server', None)
        membe = gids.get('member', None)
        modl = gids.get('modlogs', None)
        if servr is not None:
            slogs = f"<#{servr}>"
        else:
            slogs = "None"
        if modl is not None:
            mlogs = f"<#{modl}>"
        else:
            mlogs = "None"
        if membe is not None:
            memberlogs = f"<#{membe}>"
        else:
            memberlogs = "None"

        twitch_streams = await self.twitches.count_documents({"guild_id": ctx.guild.id})

        
        try:
            disabled_commands = len(self.bot.command_status[ctx.guild.id]['disabled'])
        except KeyError:
            disabled_commands = 0

        jail_info = self.jail_cache.get(ctx.guild.id)
        if jail_info:
            jmessage = jail_info.get("message")
            jail_log = jail_info['log']
        else:
            jmessage = "None"
            jail_log = "None"
            
        jail_status = (
            "<:check:1340315223055269909>"
            if jail_info
            else "<:cross:1340315221499187321>"
        )
        
    
        

        embed = discord.Embed(
            title=f"Settings",
            description=f"Current prefix inside **{ctx.guild.name}** is `{pref}`",
            color=discord.Color.dark_gray(),
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else '')
        embed.add_field(name='General', value=f"**Premium:** {premium_stat}\n**Antinuke:** {an_status}\n**Antiraid:** {antiraid_status}\n**Jail system:** {jail_status}\n**Twitch Streams:** `{twitch_streams}`\n**Disabled Commands:** `{disabled_commands}`")
        embed.add_field(name='Miscellaneous', value=f"**Jail Message:** {shorten(jmessage, 50)}\n**Jail log:** <#{jail_log}>\n**Server logs:** {slogs}\n**Mod-logs:** {mlogs}\n**Member logs:** {memberlogs}")
        return await ctx.send(embed=embed)
    
    
    @commands.Cog.listener("on_guild_channel_create")
    async def on_guild_channel_create(self, channel):
        if channel.guild.id not in self.jail_cache:
            return
        
        jail_info = self.jail_cache.get(channel.guild.id)
        jail_role = channel.guild.get_role(jail_info['role'])
        if jail_role:
            try:
                if isinstance(channel, discord.TextChannel):
                    jail_deny_text2 = discord.PermissionOverwrite(read_messages=False, send_messages=False, reason='jail sanitizing')
                    await channel.set_permissions(jail_role, overwrite=jail_deny_text2)
                elif isinstance(channel, discord.VoiceChannel):
                    jail_deny_voice2 = discord.PermissionOverwrite(connect=False)
                    await channel.set_permissions(jail_role, overwrite=jail_deny_voice2, reason='jail sanitizing')
            except Exception as e:
                return
        
    @commands.command(name='setupjail', aliases=['jailsetup', 'sjail', 'jstp'], description='Setup the jail system', usage='manage_guild', brief='none', help='```Syntax: setupjail```')
    @utils.guild_perms(manage_guild=True)
    @commands.bot_has_permissions(manage_channels=True, manage_roles=True)
    @commands.cooldown(1, 60, commands.BucketType.guild) 
    @commands.cooldown(1, 60, commands.BucketType.user)    
    async def kyos_jailsetup(self, ctx: commands.Context):
        async with ctx.typing():
            msg1 = await ctx.send(embed=discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Setting up **jail,** please wait...", color=discord.Color.green()))
            jrole = await ctx.guild.create_role(name='jailed', color=discord.Color.red(), reason=f"jail setup by: {ctx.author.display_name}")
            jlog = await ctx.guild.create_text_channel(name='jail-log',reason=f"jail setup by: {ctx.author.display_name}")

            overwrites_fjail = {
                ctx.guild.default_role: discord.PermissionOverwrite(view_channel=False),
                jrole: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True)
            }
            chan = await ctx.guild.create_text_channel(name='jail', position=0, reason=f"jail setup by: {ctx.author.display_name}", overwrites=overwrites_fjail)
                
            for channel in ctx.guild.text_channels:
                jail_deny_text2 = discord.PermissionOverwrite(view_channel=False)
                # if self.bot.is_ws_ratelimited():
                #     await asyncio.sleep(1)
                if isinstance(channel, discord.TextChannel):
                    await channel.set_permissions(jrole, overwrite=jail_deny_text2)
                    await asyncio.sleep(3)
                    
            await self.jail_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"role": jrole.id, "log": jlog.id, "channel": chan.id, "toggle": 'off'}}, upsert=True)
            await msg1.delete()
            self.jailCache.restart()
            return await utils.send_blurple(ctx, f"**Jail system** has been setup successfully.")
            
    @commands.command(
        name='jail',
        description='Jail a user',
        brief='member, reason',
        usage='moderate_members',
        help='```Syntax: jail (member) (reason)\nExample: jail @kap.v2 disrespecting mods```'
    )
    @utils.guild_perms(moderate_members=True, manage_roles=True)
    @commands.cooldown(2, 10, commands.BucketType.member)
    @commands.guild_only()
    async def jail(self, ctx, member: discord.Member, reason: str = 'None'):
        if member == ctx.author:
            return await utils.send_issue(ctx, "You **cannot** jail **yourself**.")

        if ctx.author.top_role.position <= member.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_issue(ctx, f"You cannot jail **{member.name}**.")
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_issue(ctx, f"**Jail system** hasn't been setup in this guild.")
        
        async with ctx.typing():
            jail_info = self.jail_cache.get(ctx.guild.id)
            if not jail_info:
                return await utils.send_issue(ctx, f"Jail has **not** been setup. Run **{ctx.prefix}setupjail** to set it up.")
            
            if jail_info.get("toggle") == 'on':
                if ctx.guild.id not in self.jail_role_cache:
                    self.jail_role_cache[ctx.guild.id] = {}

                self.jail_role_cache[ctx.guild.id][member.id] = [role for role in member.roles if role.is_assignable()]
                roles = [role for role in member.roles if not role.is_assignable()]
                try:
                    await member.edit(roles=roles, reason=f"jailed by: {ctx.author}")
                except:pass
                
            jail_role = ctx.guild.get_role(jail_info['role'])
            jail_log = ctx.guild.get_channel(jail_info['log'])
            jail_chan = ctx.guild.get_channel(jail_info['channel'])
            
            if jail_role and utils.dangerous_role(jail_role):
                return await utils.send_issue(ctx, f"Jail role has **elevated permissions**, please reset it.")

            if not jail_role or not jail_chan:
                return await utils.send_issue(ctx, f"Jail has **not** been setup properly. Run **{ctx.prefix}setupjail** to set it up again.")
            
            if jail_role in member.roles:
                return await utils.send_error(ctx, f"**{member.name}** is **already** jailed.")
            
            try:
                await member.add_roles(jail_role, reason=f"jailed by: {ctx.author}")
            except:
                return await utils.send_error(ctx, f"Error jailing **{member.name},** check the **role hierarchy**.")

            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            try:
                jail_user_embed = discord.Embed(title="You've been jailed!", color=discord.Color.dark_gray())
                jail_user_embed.add_field(name='Server', value=ctx.guild.name, inline=True)
                jail_user_embed.add_field(name='Moderator', value=ctx.author.display_name, inline=True)
                jail_user_embed.add_field(name='Reason', value=reason)
                jail_user_embed.set_thumbnail(url=ctx.guild.icon.url if ctx.guild.icon else None)
                jail_user_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar.url else None)
                jail_user_embed.timestamp = ctx.message.created_at
                await member.send(embed=jail_user_embed)
            except Exception:
                pass
            
            if jail_log:
                try:
                    jail_log_embed = discord.Embed(title='Member jailed', color=discord.Color.dark_gray())
                    jail_log_embed.timestamp = ctx.message.created_at
                    jail_log_embed.add_field(name='Moderator', value=ctx.author.display_name, inline=True)
                    jail_log_embed.add_field(name='Target', value=f"{member.name}\n`{member.id}`", inline=True)
                    jail_log_embed.add_field(name='Reason', value=reason, inline=True)
                    jail_log_embed.set_footer(text=f"Case ID: {case_id}")
                    jail_log_embed.set_thumbnail(url=ctx.guild.icon if ctx.guild.icon else None)
                    jail_log_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
                    await jail_log.send(embed=jail_log_embed)
                except:
                    pass
            

            await self.modstats.update_one({"guild_id": ctx.guild.id, "mod_id": ctx.author.id}, {"$inc": {"jails": 1}}, upsert=True)
            
            time = discord.utils.format_dt(datetime.datetime.now(), style='f')

            await self.userhistory_db.insert_one({"guild_id": ctx.guild.id, "user_id": member.id, "time": time, "mod": ctx.author.id, "action": "jailed", "reason": reason, "case_id": case_id})
            try:
                await jail_chan.send(**await to_object(convert_params(mod=ctx.author, target=member, message=jail_info['message'])))
            except:
                pass
            await ctx.send("👍")



    @commands.command(
        name='unjail', 
        description='Unjail a user',
        brief='member', 
        usage='moderate_members', 
        help='```Example: unjail @kapo```'
    )
    @utils.guild_perms(moderate_members=True, manage_roles=True)
    @commands.cooldown(2, 10, commands.BucketType.member)
    @commands.guild_only()
    async def unjail(self, ctx, member: discord.Member, reason: str = 'None'):
        if member == ctx.author:
            return await utils.send_error(ctx, "You **cannot** unjail **yourself**.")

        if ctx.author.top_role.position <= member.top_role.position and ctx.author.id != ctx.guild.owner_id:
            return await utils.send_error(ctx, f"You cannot unjail **{member.name}**.")
        
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_error(ctx, f"**Jail system** hasn't been setup in this guild.")
        
        async with ctx.typing():
            jail_info = self.jail_cache.get(ctx.guild.id)
            if not jail_info:
                return await utils.send_error(ctx, f"{ctx.author.mention}: jail has **not** been setup. Run **{ctx.prefix}setupjail** to set it up.")
            
            jail_role = ctx.guild.get_role(jail_info['role'])
            jail_log = ctx.guild.get_channel(jail_info['log'])

            if not jail_role:
                return await utils.send_error(ctx, f"{ctx.author.mention}: Jail has **not** been setup properly. Run **{ctx.prefix}setupjail** to set it up again.")
        
            
            if jail_role not in member.roles:
                return await utils.send_error(ctx, f"**{member.name}** is **not** jailed.")

            try:
                await member.remove_roles(jail_role, reason=f"unjailed by: {ctx.author}")
            except:
                return await utils.send_error(ctx, f"Error unjailing **{member.name},** check the **role hierarchy**.")

            case_id = utils.generate_unique_case_id(guild_id=ctx.guild.id)
            try:
                jail_user_embed = discord.Embed(title="You've been unjailed!", color=discord.Color.dark_gray())
                jail_user_embed.add_field(name='Server', value=ctx.guild.name, inline=True)
                jail_user_embed.add_field(name='Moderator', value=ctx.author.display_name, inline=True)
                jail_user_embed.add_field(name='Reason', value=reason)
                jail_log_embed.set_footer(text=f"Case ID: {case_id}")
                jail_user_embed.set_thumbnail(url=ctx.guild.icon.url if ctx.guild.icon else None)
                jail_user_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar.url else None)
                jail_user_embed.timestamp = ctx.message.created_at
                await member.send(embed=jail_user_embed)
            except Exception:
                pass

            if jail_log:
                try:
                    jail_log_embed = discord.Embed(title='Member unjailed', color=discord.Color.dark_gray())
                    jail_log_embed.timestamp = ctx.message.created_at
                    jail_log_embed.add_field(name='Moderator', value=ctx.author.display_name, inline=True)
                    jail_log_embed.add_field(name='Target', value=f"{member.name}\n`{member.id}`", inline=True)
                    jail_log_embed.add_field(name='Reason', value=reason, inline=True)
                    jail_log_embed.set_thumbnail(url=ctx.guild.icon if ctx.guild.icon else None)
                    jail_log_embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar.url else None)
                    await jail_log.send(embed=jail_log_embed)
                except:
                    pass

            time = discord.utils.format_dt(datetime.datetime.now(), style='f')
            await self.userhistory_db.insert_one({
                "guild_id": ctx.guild.id, 
                "user_id": member.id, 
                "time": time, 
                "mod": ctx.author.id, 
                "action": "unjailed", 
                "reason": reason, 
                "case_id": case_id 
            })
            try:
                role_ids = self.jail_role_cache.get(ctx.guild.id, {}).get(member.id)
                if role_ids:
                    roles = [ctx.guild.get_role(role_id) for role_id in role_ids if ctx.guild.get_role(role_id) and ctx.guild.get_role(role_id).is_assignable()]
                    await member.edit(roles=roles, reason=f"(giving roles back) unjailed by: {ctx.author}")
            except Exception as e:
                await ctx.send(e)
                pass

            
            if ctx.guild.id in self.jail_role_cache and member.id in self.jail_role_cache[ctx.guild.id]:
                del self.jail_role_cache[ctx.guild.id][member.id]
                if not self.jail_role_cache[ctx.guild.id]:  
                    del self.jail_role_cache[ctx.guild.id]
                    
            await ctx.send("👍")

            

    @commands.command(brief='none', usage='moderate_members', help='```Example: jailed```', description='View the currently jailed users.')
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    @commands.guild_only()
    async def jailed(self, ctx: Context):
        if ctx.guild.id not in self.jail_cache:
            return await utils.send_error(ctx, f"**Jail system** hasn't been setup in this guild.")
        jail_info = self.jail_cache.get(ctx.guild.id)
        jailrole = ctx.guild.get_role(jail_info['role'])
        if jailrole is None:
            return await utils.send_error(ctx, f"Jail **has not** been setup. Run **{ctx.prefix}setupjail** to begin the process.")
        
        if len(jailrole.members) == 0:
            return await utils.send_error(ctx, f"Nobody is **currently** jailed")
        async with ctx.typing():
            embed = discord.Embed(title='Jailed Members', color=discord.Color.dark_gray())
            embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar is not None else '')
            embed.timestamp = ctx.message.created_at
            if jailrole:
                jailed_members = jailrole.members
                rows = []
                for  member in jailed_members:
                    rows.append(f"**{member.name}** ({member.id})")
                embed.description = '\n'.join(rows)

                return await ctx.paginate(embed)
            else:
                await utils.send_issue(ctx, f"Jail has been improperly setup. please run **{ctx.prefix}setupjail** to fix it")
            
async def setup(bot):
    await bot.add_cog(jailing(bot))