import json
import typing
from helpers.context import Context
import discord, datetime, asyncio, time, string, random, os
from discord.ext import commands, tasks
from colorama import Fore as f
from humanfriendly import format_timespan
from typing import Literal
from discord.ext.commands import Flag, Range
import kyos_core.utils as utils
from helpers.antinuke.flags import Status
from discord import app_commands
import copy 
from helpers import ctxpaginator as Paginator
from _db_initiator import db
# from kyos_core.jail_util import self.do_jail
import kyos_core.confirm as cop_is_gae
checkmoji = "<:check:1340315223055269909>"
xmoji = "<:kyos_denied:1242605543114408027>"
today = datetime.date.today()
from helpers.antinuke.limiter import ratelimiter
d2 = today.strftime("%B %d, %Y") 
developers = [954588920203595796, 1230715330733805609, 1402736751633498314, 987654321098765432]

def strip_codeblock(content):
	if content.startswith('```') and content.endswith('```'):
		return content.strip('```')
	return content.strip('` \n')

class Parameters(commands.FlagConverter, prefix='--', delimiter=' ', case_insensitive=True):
    punishment: Literal["ban", "kick", "stripstaff", "jail"] = Flag(
        aliases=["action", "do"],
        default="kick",
    )
    threshold: Range[int, 0, 6] = 3
    command: Status = False

## ///////////////////////////////////////////////////////////


async def codeGen(size=8, chars=string.ascii_uppercase + string.digits):
    return ''.join(random.choice(chars) for _ in range(size))

async def AntinukeSuccessEmbed(member, action, punishment, thumbnail, limit):
    start = datetime.datetime.now() 
    embed = discord.Embed(description=f">>> Trigger: **{action}**\n**Limit:** `{limit}/{limit}` in **10 seconds**", color=discord.Color.dark_gray())
    embed.set_author(name=f'antinuke action: {punishment}', icon_url="https://images-ext-1.discordapp.net/external/2efJYRelIlXZTiNy0smjaVTVNntTL55l3aWJnPhtkUk/%3Fsize%3D1024/https/cdn.discordapp.com/avatars/1403828562397761546/d3a96e9e764691c0fc1551f933b114b2.png?format=png&quality=lossless&width=960&height=960", url='https://discord.gg/h3sUxstPJW')
    embed.add_field(name="Member:", value=f"> {member.name} ({member.id})", inline=True)
    t = time.localtime()
    current_time = time.strftime("%H:%M:%S", t)
    embed.set_thumbnail(url=thumbnail)
    end = datetime.datetime.now()
    dif = end - start
    dif_micro = dif.microseconds
    dif_millis = dif.microseconds / 1000
    embed.add_field(name="Overview:", value=f"```ruby\n📁 kyos antinuke protection\n - Time of action: {current_time}\n - Responded in: {dif_millis}ms\n```", inline=False)
    embed.timestamp = datetime.datetime.now()
    return embed

from builtins import bot
from typing import Dict
from helpers.antinuke import *
def an_admin():
    async def predicate(ctx: commands.Context):
        global bot
        dataa = bot.an_penalty.get(ctx.guild.id, {})
        admins = dataa.get("admins", [])
        if ctx.author.id == ctx.guild.owner_id or ctx.author.id in admins:
            return True
        await utils.send_issue(ctx, f"Only **antinuke admins** may use this command.")
        return False
    return commands.check(predicate)

class antinuke(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.settings = db['antinukeSettings']
        self.config_data = db["antinukeServers"]
        self.limits = db['antinukeSettings']
        self.channelFind = db['antinukeLogs']
        self.penalty = self.bot.an_penalty 
        self.cache = self.bot.an_cache
        self.events = self.bot.an_events 
        self.clearEvents.start()
        self.cacheSettings.start()
        self.cacheConfig.start()
        self.dbmain = db['antinukeServers']
        self.db2 = db['antinukeSettings']
        self.logs = db['antinukeLogs']
        self.errorcol = discord.Color.red() 
        self.urgecolor = discord.Color.yellow() 
        self.success = discord.Colour.dark_gray()
        self.checkmoji = "<:check:1340315223055269909>"
        self.xmoji = "<:kyos_denied:1242605543114408027>" 
        self.urgentmoji = "⚠️"
        self.jail_cache = self.bot.jail_cache
        self.jail_role_cache = self.bot.jail_role_cache

    async def do_jail(self, guild: discord.Guild, member: discord.Member):
        try:
            jail_info = self.jail_cache.get(guild.id)
            if not jail_info:
                #print('no jail info')
                return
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
    
    @tasks.loop(minutes=55)
    async def cacheConfig(self): 
        async for record in self.config_data.find({}, {'guild_id': 1, 'whitelisted': 1, 'owners': 1}):
            guild_id = record['guild_id']
            whitelisted = record.get('whitelisted', [])
            admins = record.get('owners', [])
            
            self.penalty[guild_id] = {
                'admins': admins,
                'whitelisted': whitelisted,
            }

    @cacheConfig.before_loop
    async def before_cacheConfig(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=60)
    async def cacheSettings(self):
        getAntinukes = self.limits.find({})
        

        for entry in await getAntinukes.to_list(length=999):
            guild_id = entry['guild_id'] 
            self.cache[guild_id] = {}  

            for key, value in entry.items():
                if key == 'guild_id':  
                    continue

                self.cache[guild_id][key] = value
        
                
    @cacheSettings.before_loop
    async def before_cacheSettings(self):
        await self.bot.wait_until_ready()

    @tasks.loop(seconds=20)
    async def clearEvents(self):
        self.events.clear()
        
    
    def antinuke_cmd_enabled(self, trigger: str, guild: discord.Guild):
        fetch_data = self.an_settings.find_one({"guild_id": guild.id})
        if fetch_data is None:
            return False
        check = fetch_data.get(f'{trigger}')
        if check and check.get("command", False) == True:
            return True
        return False

    async def get_config(self, guild_id):
        config = self.cache.get(guild_id)
        return config

   
    async def get_guild_penalty(self, guild_id):
        data = self.penalty.get(guild_id)
        return data
    
    @clearEvents.before_loop
    async def before_clearEvents(self):
        await self.bot.wait_until_ready()
        print(f"Antinuke event cache clear initiated")
    
    async def handle_webhook_action(self, guild, logs, check, reason):
        sss = await self.get_config(guild.id)
        whitelisted = sss.get('whitelisted', [])
        admins = sss.get('admins', [])

        if logs.user.id in whitelisted or logs.user.id in admins:
            return

        threshold = int(check.get("threshold", 1))  
        penalty = check.get("punishment", 'ban')

        retry_after = ratelimiter(
            bucket=f"antinuke:webhooks:{logs.guild.id}",
            key=logs.user.id,
            rate=threshold if threshold != 1 else threshold + 1,
            per=10,
        )
        if retry_after:
            try:
                if "ban" in penalty:
                    await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **{reason.lower()}** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='Anti-Nuke Alert', icon_url=guild.me.avatar.url))
                    await logs.user.ban(reason=reason)
                elif "kick" in penalty:
                    await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **{reason.lower()}** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='Anti-Nuke Alert', icon_url=guild.me.avatar.url))
                    await logs.user.kick(reason=reason)
                elif "stripstaff" in penalty:
                    await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **{reason.lower()}** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='Anti-Nuke Alert', icon_url=guild.me.avatar.url))
                    roles = [role for role in logs.user.roles if not role.is_assignable()]
                    await logs.user.edit(roles=roles, reason=reason)
                elif "jail" in penalty:
                    await self.do_jail(guild, logs.user)
            except Exception as e:
                print(e)
                return

                
    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: discord.AuditLogEntry):

        if not entry.guild.me.guild_permissions.view_audit_log:
            return
        
        fetch_data = await self.get_config(entry.guild.id)
        if not fetch_data:
            return
        
        check = fetch_data.get('webhooks')

        if entry.action == discord.AuditLogAction.webhook_create:
            await self.handle_webhook_action(
                entry.guild,
                entry,
                check,
                "Mass webhook creation"
            )

        if entry.action == discord.AuditLogAction.webhook_delete:
            await self.handle_webhook_action(
                entry.guild,
                entry,
                check,
                "Mass webhook deletion"
            )


    


    
    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        guild = channel.guild
        if not guild.me.guild_permissions.view_audit_log:
            return

        fetch_data = self.cache.get(guild.id)
        if fetch_data is not None:
            check = fetch_data.get('channelcreation')
            if check and check.get("status", False) == True:
                logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.channel_create, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
                if not logs:
                    return
                logs = logs[0]

                reason = "antinuke: mass channel creation"

                whitelisted = self.penalty[guild.id]['whitelisted']
                admins = self.penalty[guild.id]['admins']

                if logs.user.id in whitelisted or logs.user.id in admins:
                    return

                threshold = int(check.get("threshold", 3))  
                retry_after = ratelimiter(
                    bucket=f"antinuke:channelcreation:{logs.guild.id}",
                    key=logs.user.id,
                    rate=threshold,
                    per=10,
                )
                penalty = check.get("punishment", 'ban')

                if retry_after:
                    try:
                        if "ban" in penalty:
                            await logs.user.ban(reason=reason)
                        elif "kick" in penalty:
                            await logs.user.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            roles = [role for role in logs.user.roles if not role.is_assignable()]
                            await logs.user.edit(roles=roles, reason=reason)
                        elif "jail" in penalty:
                            await self.do_jail(guild, logs.user)

                        logChannel = await self.channelFind.find_one({"guild_id": guild.id})
                        if logChannel:
                            channels = logChannel['channel']
                            channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                            if channel:
                                await channel.send(embed=await AntinukeSuccessEmbed(
                                    member=logs.user, 
                                    action="Mass channel creation", 
                                    punishment=str(penalty), 
                                    thumbnail=guild.icon if guild.icon else '', 
                                    limit=str(threshold)
                                ))
                    except Exception as e:
                        print(e)
                        return
                else:
                    return
            else:
                return
        else:
            return
        
    @commands.Cog.listener()
    async def on_guild_role_update(self, before: discord.Role, after: discord.Role):
        guild = before.guild
        if not guild.me.guild_permissions.view_audit_log:
            return

        fetch_data = self.cache.get(guild.id)
        if fetch_data is not None:
            check = fetch_data.get('permissions')
            if check and check.get("status", False) == True:
                reason='antinuke: dangerous role editing'
                whitelisted = self.penalty[guild.id]['whitelisted']
                admins = self.penalty[guild.id]['admins']


                dangerous_permissions = [
                    "ban_members",
                    "administrator",
                    "manage_guild",
                    "manage_channels",
                    "manage_roles",
                    "mention_everyone",
                    "manage_webhooks"
                ]
                
                dangerous_permissions_added = any(
                    getattr(after.permissions, perm) and not getattr(before.permissions, perm)
                    for perm in dangerous_permissions
                )
                

                if dangerous_permissions_added or not before.mentionable and after.mentionable:
                    logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.role_update, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
                    if not logs:
                        return
                    logs = logs[0]
                    if logs.user.id in whitelisted or logs.user.id in admins or logs.user.id == logs.target.id:
                        return
                    
                    penalty = check.get("punishment", 'ban')

                    try:
                        await after.edit( mentionable=False, permissions=discord.Permissions(),reason='antinuke: dangerous role editing')
                        if "ban" in penalty:
                            await logs.user.ban(reason=reason)
                        elif "kick" in penalty:
                            await logs.user.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            roles = [role for role in logs.user.roles if not role.is_assignable()]
                            await logs.user.remove_roles(after, reason=reason)
                            await logs.user.edit(roles=roles, reason=reason)

                        logChannel = await self.channelFind.find_one({"guild_id": guild.id})
                        if logChannel:
                            channels = logChannel['channel']
                            channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                            if channel:
                                await channel.send(embed=await AntinukeSuccessEmbed(
                                    member=f"{logs.user} (`{logs.user.id}`)",
                                    action="Dangerous permissions granted",
                                    punishment=str(penalty),
                                    thumbnail=guild.icon,
                                    limit='1'
                                ))
                    except Exception as e:
                        print(e)
                        pass
            else:
                return
        else:
            return

        
    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role):
        guild = role.guild
        if not guild.me.guild_permissions.view_audit_log:
            return

        fetch_data = self.cache.get(guild.id)
        if fetch_data is not None:
            check = fetch_data.get('roledeletion')
            if check and check.get("status", False) == True:
                logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.role_delete, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
                if not logs:
                    return
                logs = logs[0]

                reason = "antinuke: mass role deletion"

                whitelisted = self.penalty[guild.id]['whitelisted']
                admins = self.penalty[guild.id]['admins']

                if logs.user.id in whitelisted or logs.user.id in admins:
                    return

                threshold = int(check.get("threshold", 3))
                retry_after = ratelimiter(
                    bucket=f"antinuke:roledeletion:{logs.guild.id}",
                    key=logs.user.id,
                    rate=threshold,
                    per=15,
                )
                penalty = check.get("punishment", 'ban')

                if retry_after:
                    try:
                        await guild.create_role(
                            name=role.name,
                            permissions=role.permissions,
                            color=role.color,
                            hoist=role.hoist,
                            display_icon=role.display_icon,
                            mentionable=role.mentionable,
                            reason='antinuke: mass role deletion recovery'
                        )

                        if "ban" in penalty:
                            await logs.user.ban(reason=reason)
                        elif "kick" in penalty:
                            await logs.user.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            roles = [r for r in logs.user.roles if not r.is_assignable()]
                            await logs.user.edit(roles=roles, reason=reason)
                        elif "jail" in penalty:
                            await self.do_jail(guild, logs.user)

                        logChannel = await self.channelFind.find_one({"guild_id": guild.id})
                        if logChannel:
                            channels = logChannel['channel']
                            channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                            if channel:
                                await channel.send(embed=await AntinukeSuccessEmbed(
                                    member=logs.user,
                                    action="Mass role deletion",
                                    punishment=str(penalty),
                                    thumbnail=guild.icon,
                                    limit=str(threshold)
                                ))
                    except Exception as e:
                        print(e)
                else:
                    return
            else:
                return
        else:
            return


    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        guild = role.guild
        if not guild.me.guild_permissions.view_audit_log:
            return

        fetch_data = self.cache.get(guild.id)
        if fetch_data is not None:
            check = fetch_data.get('rolecreation')
            if check and check.get("status", False) == True:
                logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.role_create, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
                if not logs:
                    return
                logs = logs[0]

                reason = "antinuke: mass role creation"

                whitelisted = self.penalty[guild.id]['whitelisted']
                admins = self.penalty[guild.id]['admins']

                if logs.user.id in whitelisted or logs.user.id in admins:
                    return

                threshold = int(check.get("threshold", 3))
                retry_after = ratelimiter(
                    bucket=f"antinuke:rolecreation:{logs.guild.id}",
                    key=logs.user.id,
                    rate=threshold,
                    per=15,
                )
                penalty = check.get("punishment", 'ban')

                if retry_after:
                    try:

                        if "ban" in penalty:
                            await logs.user.ban(reason=reason)
                        elif "kick" in penalty:
                            await logs.user.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            roles = [r for r in logs.user.roles if not r.is_assignable()]
                            await logs.user.edit(roles=roles, reason=reason)
                        elif "jail" in penalty:
                            await self.do_jail(guild, logs.user)
                            
                        logChannel = await self.channelFind.find_one({"guild_id": guild.id})
                        if logChannel:
                            channels = logChannel['channel']
                            channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                            if channel:
                                await channel.send(embed=await AntinukeSuccessEmbed(
                                    member=logs.user,
                                    action="Mass role creation",
                                    punishment=str(penalty),
                                    thumbnail=guild.icon,
                                    limit=str(threshold)
                                ))
                    except Exception as e:
                        print(e)
                else:
                    return
            else:
                return
        else:
            return
    
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if not member.bot:
            return

        guild = member.guild

        if not guild.me.guild_permissions.view_audit_log:
            return

        fetch_data = self.cache.get(guild.id)
        if not fetch_data:
            return

        check = fetch_data.get('botadd')
        if not check.get("status", False):
            return

        try:
            logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.bot_add, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
            if not logs:
                return
            logs = logs[0]
            inviter = logs.user

            whitelisted = self.penalty[guild.id]['whitelisted']
            admins = self.penalty[guild.id]['admins']
            penalty = check.get("punishment", 'ban')
            def is_whitelisted(user):
                return user.id in whitelisted or user.id in admins


            reason = 'antinuke: bot added'
            threshold = int(check.get("threshold", 3))

            retry_after = ratelimiter(
                bucket=f"antinuke:botadd:{guild.id}",
                key=logs.user.id,
                rate=threshold,
                per=10 
            )

            if retry_after:
                try:
                    if "ban" in penalty:
                        if not is_whitelisted(logs.user):
                            await inviter.ban(reason=reason)
                        if not is_whitelisted(member):
                            await member.ban(reason=reason)
                    elif "kick" in penalty:
                        if not is_whitelisted(logs.user):
                            await inviter.kick(reason=reason)
                        if not is_whitelisted(member):
                            await member.kick(reason=reason)
                    elif "stripstaff" in penalty:
                        roles = [role for role in logs.user.roles if not role.is_assignable()]
                        if not is_whitelisted(logs.user):
                            await member.ban(reason=reason)
                        if not is_whitelisted(member):
                            await inviter.edit(roles=roles, reason=reason)
                    
                    logChannel = await self.channelFind.find_one({"guild_id": guild.id})
                    if logChannel:
                        channels = logChannel['channel']
                        channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                        if channel:
                            await channel.send(embed=await AntinukeSuccessEmbed(
                                member=f"{logs.user} ({logs.user.id})", 
                                action="Bot adding", 
                                punishment=str(penalty), 
                                thumbnail=guild.icon, 
                                limit=str(threshold)
                            ))
                except Exception as e:
                    print(e)
        except Exception as e:
            print(e)

                

                
    @commands.Cog.listener()
    async def on_member_remove(self, member):
        guild = member.guild
        if not guild.me.guild_permissions.view_audit_log:
            return

        fetch_data = self.cache.get(guild.id)
        if fetch_data:
            check = fetch_data.get('kick')
            if check and check.get("status", False) == True:
                logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.kick, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
                if not logs:
                    return
                logs = logs[0]

                reason = "antinuke: mass kick prevented"
                whitelisted = self.penalty[guild.id]['whitelisted']
                admins = self.penalty[guild.id]['admins']
                if logs.user.id in whitelisted or logs.user.id in admins:
                    return

                threshold = int(check.get("threshold", 3))

                retry_after = ratelimiter(
                    bucket=f"antinuke:kick:{guild.id}",
                    key=logs.user.id,
                    rate=threshold,
                    per=10 
                )

                if retry_after:
                    penalty = check.get("punishment", 'ban')
                    try:
                        if "ban" in penalty:
                            try:
                                await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass kick** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                            except Exception as e:
                                pass
                            await logs.user.ban(reason=reason)
                        elif "kick" in penalty:
                            try:
                                await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass kick** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                            except Exception as e:
                                pass
                            await logs.user.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            try:
                                await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass kick** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                            except Exception as e:
                                pass
                            roles = [role for role in logs.user.roles if not role.is_assignable()]
                            await logs.user.edit(roles=roles, reason=reason)
                        
        
              

                    except Exception as e:
                        pass
                return

            else:
                return
        else:
            return
  


    @commands.Cog.listener()
    async def on_member_ban(self, guild, member):
        if not guild.me.guild_permissions.view_audit_log:
            return
        
        fetch_data = self.cache.get(guild.id)
        if fetch_data is not None:
            check = fetch_data.get('ban')
            if check and check.get("status", False) == True:
                logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.ban, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
                if not logs:
                    return
                logs = logs[0]

                reason = "antinuke: mass ban prevention"

                threshold = int(check.get("threshold", 3))  

                whitelisted = self.penalty[guild.id]['whitelisted']
                admins = self.penalty[guild.id]['admins']

                if logs.user.id in whitelisted or logs.user.id in admins or logs.user.id == guild.owner_id:
                    return
                
                retry_after = ratelimiter(
                    bucket=f"antinuke:ban:{logs.guild.id}",
                    key=logs.user.id,
                    rate=threshold,
                    per=10,
                )
                penalty = check.get("punishment", 'ban')

                if retry_after:
                    if "ban" in penalty:
                        try:
                            await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass ban** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                        except Exception as e:
                            pass
                        await logs.user.ban(reason=reason)
                    elif "kick" in penalty:
                        try:
                            await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass ban** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                        except Exception as e:
                            pass
                        await logs.user.kick(reason=reason)
                    elif "stripstaff" in penalty:
                        try:
                            await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass ban** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                        except Exception as e:
                            pass
                        roles = [role for role in logs.user.roles if not role.is_assignable()]
                        await logs.user.edit(roles=roles, reason=reason)

                    try:
                        await guild.unban(logs.target, reason='antinuke: mass ban prevention unban')
                    except:
                        pass
  


    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        guild = channel.guild
        if not guild.me.guild_permissions.view_audit_log:
            return

        fetch_data = self.cache.get(guild.id)
        if fetch_data is not None:
            check = fetch_data.get('channeldeletion')
            if check and check.get("status", False) == True:
                logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.channel_delete, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
                if not logs:
                    return
                logs = logs[0]

                reason = "antinuke: mass channel deletion"

                whitelisted = self.penalty[guild.id]['whitelisted']
                admins = self.penalty[guild.id]['admins']

                if logs.user.id in whitelisted or logs.user.id in admins:
                    return

                threshold = int(check.get("threshold", 3))  
                retry_after = ratelimiter(
                    bucket=f"antinuke:channeldeletion:{logs.guild.id}",
                    key=logs.user.id,
                    rate=threshold,
                    per=10,
                )
                penalty = check.get("punishment", 'ban')

                if retry_after:
                    try:
                        if "ban" in penalty:
                            try:
                                await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass channel deletion** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                            except Exception as e:
                                pass
                            await logs.user.ban(reason=reason)
                        elif "kick" in penalty:
                            try:
                                await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass channel deletion** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                            except Exception as e:
                                pass
                            await logs.user.kick(reason=reason)
                        elif "stripstaff" in penalty:
                            try:
                                await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{logs.user.name}** triggered **mass channel deletion** with `{threshold}/{threshold}`", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                            except Exception as e:
                                pass
                            roles = [role for role in logs.user.roles if not role.is_assignable()]
                            await logs.user.edit(roles=roles, reason=reason)

                        
                    except Exception as e:
                        print(e)
                        return
                else:
                    return
            else:
                return
        else:
            return



    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: discord.AuditLogEntry):
        try:
            if entry.action != discord.AuditLogAction.member_role_update:
                return

            guild = entry.guild
            if not guild.me.guild_permissions.view_audit_log:
                return

            fetch_data = self.cache.get(guild.id)
            if not fetch_data:
                return

            check = fetch_data.get('permissions')
            if not check.get("status", False):
                return

            reason = "antinuke: dangerous permissions granted"
            whitelisted = self.penalty[entry.guild.id]['whitelisted']
            admins = self.penalty[entry.guild.id]['admins']

            if entry.user.id in whitelisted or entry.user.id in admins:
                return

            target = entry.target
            if not isinstance(target, discord.Member):
                return

            added_roles = entry.after.roles

            if not added_roles:
                return

            for new_role in added_roles:
                if await utils.an_dangerous_role(new_role):
                    penalty = check.get("punishment", 'ban')

                    if "ban" in penalty:
                        try:
                            await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{entry.user.name}** triggered **dangerous permissions grant**, they granted **{entry.target.name}** the `{new_role.name}` role", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                        except Exception as e:
                            pass
                        await target.remove_roles(new_role, reason=reason)
                        await entry.user.ban(reason=reason)

                    elif "kick" in penalty:
                        try:
                            await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{entry.user.name}** triggered **dangerous permissions grant**, they granted **{entry.target.name}** the `{new_role.name}` role", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                        except Exception as e:
                            pass
                        await target.remove_roles(new_role, reason=reason)
                        await entry.user.kick(reason=reason)

                    elif "stripstaff" in penalty:
                        try:
                            await guild.owner.send(embed=discord.Embed(description=f"**<a:alert:1485407726753546460>:** A potential nuke was detected in your server **{guild.name}**\n> **{entry.user.name}** triggered **dangerous permissions grant**, they granted **{entry.target.name}** the `{new_role.name}` role", color=discord.Color.dark_gray()).set_author(name='antinuke alert', icon_url=guild.me.avatar.url))
                        except Exception as e:
                            pass
                        roles = [role for role in target.roles if not role.is_assignable()]
                        await target.remove_roles(new_role, reason=reason)
                        await entry.user.edit(roles=roles, reason=reason)

        except Exception as e:
            print(e)
            return


    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not message.guild or message.author.bot:
            return
        
        if not message.guild.me.guild_permissions.ban_members or not message.guild.me.guild_permissions.kick_members or not message.guild.me.guild_permissions.manage_roles:
            return
        try:
            guild = message.guild
            whitelisted = self.penalty[guild.id]['whitelisted']
            admins = self.penalty[guild.id]['admins']

            if message.author.id in whitelisted or message.author.id in admins:
                return
            if "@everyone" in message.content.lower() or "@here" in message.content.lower():
                fetch_data = self.cache.get(guild.id)
                reason = 'antinuke: attempted to ping @everyone'
                if fetch_data:
                    check = fetch_data.get("mentions")
                    if check and check.get("status", False) == True:
                        penalty = check.get("punishment", 'ban')
                        try:
                            if "ban" in penalty:
                                await message.author.ban(reason=reason)
                                

                            elif "kick" in penalty:
                                await message.author.kick(reason=reason)

                            elif "stripstaff" in penalty:
                                roles = [role for role in message.author.roles if not role.is_assignable()]
                                await message.author.edit(roles=roles, reason=reason)
                                
                            logChannel = await self.channelFind.find_one({"guild_id": guild.id})
                            if logChannel:
                                channels = logChannel['channel']
                                channel = self.bot.get_channel(channels) or self.bot.get_user(channels)
                                if channel:
                                    await channel.send(embed=await AntinukeSuccessEmbed(
                                        member=message.author, 
                                        action="Mass mentioning", 
                                        punishment=str(penalty), 
                                        thumbnail=guild.icon, 
                                        limit='1'
                                    ))
                        except Exception as e:
                            print(e)
                            return
                else:
                    return
            else:
                return
        except:
            pass; return


    @commands.Cog.listener()
    async def on_guild_update(self, before, after):
        guild = before

        if not guild.me.guild_permissions.view_audit_log:
            return

        self.events[guild.id] = self.events.get(guild.id, 0) + 1
        fetch_data = self.cache.get(guild.id)
        
        if not fetch_data or self.events[guild.id] >= 10:
            return

        whitelisted = self.penalty[guild.id]['whitelisted']
        admins = self.penalty[guild.id]['admins']
        checker = fetch_data.get("server")
        penalty = checker.get("punishment", 'ban')
            
        async def handle_change(condition, reason, revert_func=None):
            """Handles guild updates based on specific conditions and applies penalties."""
            if not condition:
                return
      
            logs = [entry async for entry in guild.audit_logs(action=discord.AuditLogAction.guild_update, limit=1, after=datetime.datetime.now() - datetime.timedelta(seconds=3))]
            logs = logs[0]
            if not logs:
                return

            if logs.user.id in whitelisted or logs.user.id in admins:
                return
            
            try:
                if "ban" in penalty:
                    if revert_func:
                        await revert_func()
                    await guild.ban(logs.user, reason=reason.lower())
                elif "kick" in penalty:
                    if revert_func:
                        await revert_func()
                    await logs.user.kick(reason=reason.lower())
                elif "stripstaff" in penalty:
                    if revert_func:
                        await revert_func()
                    roles = [role for role in logs.user.roles if not role.is_assignable()]
                    await logs.user.edit(roles=roles, reason=reason.lower())
            except Exception as e:
                print(e)

        try:
            if before.banner and after.banner:
                await handle_change(
                    before.banner.url != after.banner.url,
                    "antinuke: Server banner changed"
                )

            if before.icon and after.icon:
                await handle_change(
                    before.icon.url != after.icon.url,
                    "antinuke: Server icon changed"
                )

            await handle_change(
                before.name != after.name,
                "antinuke: Server name changed",
                revert_func=lambda: guild.edit(name=before.name, reason='antinuke: reverting server change')
            )

            await handle_change(
                before.verification_level != after.verification_level,
                "antinuke: Server verification level changed"
            )

            if before.rules_channel and after.rules_channel:
                await handle_change(
                    before.rules_channel.id != after.rules_channel.id,
                    "antinuke: Server rules changed"
                )

            if before.vanity_invite and after.vanity_invite:
                await handle_change(
                    before.vanity_invite != after.vanity_invite,
                    "antinuke: Server vanity URL changed"
                )
        except Exception as e:
            print(e)



    @commands.group(
        aliases = ["automod", "an"],
        description='Antinuke configuration commands',
        usage='server owner // antinuke admins',
        brief='subcommand',
        help='```Syntax: antinuke (subcommand) (argument)\nExample: antinuke massban on --action ban --threshold 4 --command on```'
    )
    @commands.guild_only()
    @commands.bot_has_permissions(ban_members=True, kick_members=True, manage_roles=True)
    async def antinuke(self, ctx: Context): 
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx,  command=ctx.command.name)
        except Exception as e:
            print(e)

    @antinuke.command(
        aliases=["enable", 'true', 'en', 'onn', 'turnon'],
        usage = "Server owner",
        description = "Enable the antinuke protection system",
        brief = "none",
        help = "```Syntax: antinuke on```"
    )
    @utils.server_owner()
    @commands.cooldown(1, 60, commands.BucketType.member)
    async def on(self, ctx: Context):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data:
            return await utils.send_error(ctx, f"**Antinuke** is already setup in this guild.")
        async with ctx.typing():
            msg = await ctx.send(embed = discord.Embed(
                description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Setting up **antinuke modules**...", 
                colour=discord.Color.dark_gray()
            ))
            try:
                await self.dbmain.insert_one({
                    "guild_id": ctx.guild.id,
                    "whitelisted": [1402736751633498314, ctx.guild.owner_id],
                    "owners": [1402736751633498314, ctx.guild.owner_id],
                    "time": str(d2),
                    "vanity": None
                })
                await self.db2.insert_one({ 
                    "guild_id": ctx.guild.id,
                    "ban": {
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '4',
                        "command": 'true',
                    },
                    "kick": {
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '4',
                        "command": 'true',
                    },
                    "channels": {
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '4',
                        "command": 'true',
                    },
                    "botadd": { 
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '1',
                        "command": 'true',
                    },
                    "rolecreation": { 
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '2',
                        "command": 'true',
                    },
                    "roledeletion": { 
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '2',
                        "command": 'true',
                    },
                    "channelcreation": {  
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '3',
                        "command": 'true',
                    },
                    "channeldeletion": {  
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '3',
                        "command": 'true',
                    },
                    "webhooks": {  
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '1',
                        "command": 'true',
                    },
                    "vanity": {  
                        "status": True,
                    },
                    "mention": {  
                        "status": True,
                        "punishment": 'ban',
                        "threshold": '1',
                        "command": 'true',
                    }, 
                    "permissions": {  
                        "status": True,
                        "punishment": 'ban',
                        "command": 'true',
                    }, 
                    "server": {  
                        "status": True,
                        "punishment": 'ban',
                    }, 
                })
                try:
                    await asyncio.sleep(1)
                    theinv = await ctx.guild.vanity_invite()
                    await self.dbmain.update_one({ "guild_id": ctx.guild.id }, { "$set": { "vanity": (str(theinv)[19:45])}})
                except Exception as e:
                    pass
                
                self.cacheSettings.restart()
                self.cacheConfig.restart()
                try:
                    await msg.delete()
                except:pass
                return await utils.send_blurple(ctx, f"**Enabled** the antinuke with the **default configuration** - `{ctx.prefix}antinuke configuration` to view the configuration")
            except Exception as e:
                return await utils.send_error(ctx, f"Error setting up the **antinuke**, contact us **[here](https://discord.gg/h3sUxstPJW)")

    @antinuke.command(
        aliases = ['disable'],
        usage = "Server owner",
        description = "Disables the antinuke.",
        brief = "None",
        help = "```Syntax: antinuke disable```")
    @utils.server_owner()
    @commands.cooldown(1, 60, commands.BucketType.member)
    async def off(self, ctx: Context):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is None:
            return await utils.send_error(ctx, f"**Antinuke** is not setup in this guild.")
        msg = await ctx.send(embed=discord.Embed(description=f"{checkmoji} {ctx.author.mention}: Are you **absolutely sure** you'd like to disable the antinuke protection?", color=discord.Color.yellow()))
        async def confirm():
            await self.db2.delete_one({ "guild_id": ctx.guild.id })
            await self.dbmain.delete_many({ "guild_id": ctx.guild.id })
            await self.limits.delete_many({ "guild_id": ctx.guild.id })
            await self.settings.delete_many({ "guild_id": ctx.guild.id })
            await self.channelFind.delete_many({ "guild_id": ctx.guild.id })
            await self.logs.delete_many({ "guild_id": ctx.guild.id })
            self.cache.pop(ctx.guild.id)
            self.penalty.pop(ctx.guild.id)
            self.cacheSettings.restart()
            self.cacheConfig.restart()
            await msg.edit(view=None, embed=discord.Embed(description=f"{checkmoji} {ctx.author.mention}: **Antinuke** has been **disabled** - You may re-enable it at anytime using `{ctx.prefix}antinuke on`", color=discord.Color.green()))
        async def cancel():
            await msg.edit(view=None, embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: Cancelled the process", color=discord.Color.green()))
            pass
        confirmed:bool = await cop_is_gae.confirm(self, ctx,  msg)
        if confirmed:
            await confirm()
        else:
            await cancel()



    @antinuke.command(
        usage = "Server owner",
        description = "Add/remove someone's antinuke admin permissions.",
        brief = "member",
        aliases=['adm', 'superadmin', 'editor'],
        help = "```Syntax: antinuke admin (member)\nExample: antinuke admin @kapo```"
    )
    @utils.server_owner()
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def admin(self, ctx: Context,  member: discord.Member):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is None:
            return await utils.send_error(ctx, f"**Antinuke** is not setup in this guild.")
        
        if member.bot:
            return await utils.send_error(ctx, f"**Bots** cannot become **antinuke admins.**")
        
        admins = self.penalty[ctx.guild.id]['admins']
        if member.id in admins:
            await self.dbmain.update_one({ "guild_id": ctx.guild.id }, { "$pull": { "owners": member.id}}) 
            self.cacheConfig.restart()
            return await utils.send_blurple(ctx, f"**{member.name}** is no longer an **antinuke admin**")
        await self.dbmain.update_one({ "guild_id": ctx.guild.id }, { "$push": { "owners": member.id}}) 
        self.cacheConfig.restart()
        return await utils.send_blurple(ctx, f"**{member.name}** is now an **antinuke admin** and can **edit the antinuke's settings**")
        


    @antinuke.command(
        usage = "Server owner",
        description = "View the current antinuke admins.",
        brief = "None",
        help = "```Syntax: antinuke admins\nExample: antinuke admins```"
    )
    @utils.server_owner()
    @commands.cooldown(2, 20, commands.BucketType.member)
    async def admins(self, ctx: Context):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is None:
            return await utils.send_error(ctx, f"**Antinuke** is not setup in this guild.")
        
        admins = self.penalty[ctx.guild.id]['admins']
        rows = []
        for i in admins:
            rows.append(f"<@{i}>")
        if len(rows) == 0:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **antinuke admins** have been added.", color=discord.Color.dark_gray()))
        embed = discord.Embed(color=discord.Color.dark_gray(), description="\n".join(rows), title='Antinuke Admins')
        return await ctx.paginate(embed) 
        


    @antinuke.command(
        aliases = ['whl', 'whit', 'wl', 'bypass'],
        usage = "Server owner // antinuke admins",
        description = "Exempts a user from antinuke action.",
        brief = "user",
        help = "```Syntax: antinuke whitelist (user)\nExample: antinuke whitelist @kapo```"
    )
    @an_admin()
    @commands.cooldown(1,4, commands.BucketType.member)
    async def whitelist(self, ctx: Context,  user: discord.User):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is None:
            return await utils.send_error(ctx, f"**Antinuke** is not setup in this guild.")
        
        whitelisted = self.penalty[ctx.guild.id]['whitelisted']
        if user.id in whitelisted: 
            return await utils.send_error(ctx, f"**{user.name}** is already **antinuke whitelisted**")
        else:
            await self.dbmain.update_one({ "guild_id": ctx.guild.id }, { "$push": { "whitelisted": user.id}}) 
            self.cacheConfig.restart()
            return await utils.send_blurple(ctx, f"**{user.name}** is now **antinuke whitelisted** and **will bypass the antinuke**")

    @antinuke.command(
        aliases = ['unwl', 'uwl', 'unwhl', 'uwhl'],
        usage = "Server owner // antinuke admins",
        description = "Removes a user from the whitelist",
        brief = "user",
        help = "```Syntax: antinuke unwhitelist (user)\nExample: antinuke unwhitelist @kap.v2```"
    )
    @an_admin()
    @commands.cooldown(1,4, commands.BucketType.member)
    async def unwhitelist(self, ctx: Context,  user: discord.User):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is None:
            return await utils.send_error(ctx, f"**Antinuke** is not setup in this guild.")
        
        whitelisted = self.penalty[ctx.guild.id]['whitelisted']
        if user.id not in whitelisted:
            return await utils.send_error(ctx, f"**{user.name}** is not **antinuke whitelisted**")
        try:
            await self.dbmain.update_one({ "guild_id": ctx.guild.id }, { "$pull": { "whitelisted": user.id }})
            self.cacheConfig.restart()
            return await utils.send_blurple(ctx, f"**{user.name}** is no longer **antinuke whitelisted**")
        except Exception as e:
            return

    @antinuke.command(
        usage = "Server owner // antinuke admins",
        description = "View the current antinuke whitelisted users.",
        brief = "None",
        help = "```Example: antinuke whitelisted```"
    )
    @an_admin()
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def whitelisted(self, ctx: Context):
        fetch_data = self.cache.get(ctx.guild.id)
        if fetch_data is None:
            return await utils.send_error(ctx, f"**Antinuke** is not setup in this guild.")
        whitelisted = self.penalty[ctx.guild.id]['whitelisted']
        rows = []
        for i in whitelisted:
            rows.append(f"<@{i}>")
        if len(rows) == 0:
            return await utils.send_error(ctx, f"Nobody is currently **antinuke whitelisted.**")
        embed = discord.Embed(title='Antinuke Whitelisted', description="\n".join(rows), color=discord.Color.dark_gray())
        return await ctx.paginate(embed)
            
    
    @antinuke.command(
        aliases=['settings', 'config', 'cfg', 'confg'],
        usage="Server owner, antinuke admins",
        description="View the current antinuke configuration",
        brief="None",
        help="```Syntax: antinuke configuration```",
    )
    @an_admin()
    @commands.cooldown(2, 5, commands.BucketType.member)
    async def configuration(self, ctx: Context):
        cache_data = await self.get_config(ctx.guild.id)
        penalty_data = await self.get_guild_penalty(ctx.guild.id)

        if not cache_data or not penalty_data:
            return await utils.send_error(ctx, f"The **antinuke** is not set up or enabled.")

        joined_wl = [f'<@{uid}>' for uid in penalty_data.get("whitelisted", [])]
        an_admins = [f'<@{uid}>' for uid in penalty_data.get("admins", [])]

  
        triggers = []
        disabled = []
        enabled = []

        def add_trigger(name, key):
            item = cache_data.get(key)
            if item: 
                if not item.get("status", False):
                    disabled.append(f"{name}")
                    triggers.append(f"**{name}** <:cross:1340315221499187321>")
                else:
                    parts = []
                    if 'punishment' in item:
                        parts.append(f"action: {item['punishment']}")
                    if 'threshold' in item:
                        parts.append(f"threshold: {item['threshold']}")
                    if 'command' in item:
                        parts.append(f"command: {item['command']}")
                    enabled.append(f"{name}")
                    triggers.append(f"**{name}** <:check:1340315223055269909>")

        add_trigger("Dangerous permissions", "permissions")
        add_trigger("Channel Creation", "channelcreation")
        add_trigger("Channel Deletion", "channeldeletion")
        add_trigger("Mass role deletion", "roledeletion")
        add_trigger("Mass banning", "ban")
        add_trigger("Mass kick", "kick")
        add_trigger("Bot Add", "botadd")
        add_trigger("Mass mention", "mention")
        add_trigger("Webhooks", "webhooks")
        add_trigger("Server changes", "server")

        embed = discord.Embed(title="Antinuke Settings", color=discord.Color.dark_gray())
        embed.add_field(name="Modules", value="\n".join(triggers), inline=True)
        embed.add_field(
            name="General",
            value=f"**Status:** <:check:1340315223055269909>\n**Admins:** `{len(an_admins)}`\n**Whitelisted**: `{len(joined_wl)}`\n**Enabled modules**: `{len(enabled)}`\n**Disabled modules**: `{len(disabled)}`",
            inline=True,
        )
        embed.timestamp = ctx.message.created_at

        return await ctx.send(embed=embed)

    @antinuke.command(
        name='modules',
        aliases=['mdles', 'list', 'modulelist'],
        description='View the configured antinuke modules',
        brief='none',
        usage='antinuke admin // server owner',
        help="```Syntax: antinuke modules```"
    )
    @an_admin()
    @commands.cooldown(1, 3, commands.BucketType.member)
    async def an_modules(self, ctx: Context):
        cache_data = await self.get_config(ctx.guild.id)
        penalty_data = await self.get_guild_penalty(ctx.guild.id)


        if not cache_data or not penalty_data:
            return await utils.send_error(ctx, f"The **antinuke** is not set up or enabled.")

        triggers = []
        enabled = []

        def add_trigger(name, key):
            item = cache_data.get(key)
            if item:  
                if not item.get("status", False):
                    triggers.append(f"**{name.lower()}** <:cross:1340315221499187321>")
                else:
                    parts = []
                    if 'punishment' in item:
                        parts.append(f"action: {item['punishment']}")
                    if 'threshold' in item:
                        parts.append(f"threshold: {item['threshold']}")
                    if 'command' in item:
                        parts.append(f"command: {item['command']}")
                    enabled.append(f"{name}")
                    triggers.append(f"**{name.lower()}** <:check:1340315223055269909> ({', '.join(parts)})")

        add_trigger("Permissions", "permissions")
        add_trigger("Channel Creation", "channelcreation")
        add_trigger("Channel Deletion", "channeldeletion")
        add_trigger("Role deletion", "roledeletion")
        add_trigger("Mass ban", "ban")
        add_trigger("Mass kick", "kick")
        add_trigger("Bot Add", "botadd")
        add_trigger("Mentions", "mention")
        add_trigger("Webhooks", "webhooks")
        add_trigger("Server", "server")
        
        
        embed = discord.Embed(color=discord.Color.dark_gray(), description="\n".join(triggers), title='Antinuke Modules')
         
        await ctx.paginate(embed)
    
    
    
    
    @antinuke.command(
        usage="Server owner // antinuke admins",
        description="Enables/disables unwhitelisted bots being added trigger.",
        brief = 'status, parameters',
        help="```Syntax: antinuke botadd (on/off) (parameters)\nExample: antinuke botadd on --threshold 1 --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def botadd(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "botadd": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **bot add** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "botadd": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **bot add** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}\nCommand detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            print(e)
            return await utils.send_error(ctx, "The antinuke is not enabled, we HIGHLY recommend you enable this.")



    @antinuke.command(
        aliases=['roledeletion', 'roledelete', 'rd'],
        usage = "Server owner // antinuke admins",
        description = "Enables/disables the role deletions trigger.",
        brief = 'status, parameters',
        help = "```Syntax: antinuke roledeletion (on/off) (parameters)\nExample: antinuke roledeletion on --threshold 4 --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def deleterole(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "roledeletion": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **role deletion** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "roledeletion": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **role deletion** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}\nCommand detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            return 
        
    @antinuke.command(
        aliases=['rolecreation', 'rolecreated', 'rc'],
        usage = "Server owner // antinuke admins",
        description = "Configure the role creation trigger",
        brief = 'status, parameters',
        help = "```Syntax: antinuke rolecreation (on/off) (parameters)\nExample: antinuke rolecreation on --threshold 4 --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def createrole(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "rolecreation": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **role creation** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "rolecreation": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **role creation** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}\nCommand detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            return  

    @antinuke.command(
        aliases = ['cc', 'crchannels', 'ch'],
        usage = "Server owner // antinuke admins",
        description = "Configure the channel creations trigger.",
        brief = 'status, parameters',
        help = "```Syntax: antinuke channelcreation (on/off) (parameters)\nExample: antinuke channelcreation on --threshold 3 --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def channelcreation(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "channelcreation": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **channel creation** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "channelcreation": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **channel creation** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}\nCommand detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            return 
        
    @antinuke.command(
        aliases = ['dc', 'deletechannels', 'channeldelete', 'delchannels'],
        usage = "Server owner // antinuke admins",
        description = "Configure the channel deletions trigger.",
        brief = 'status, parameters',
        help = "```Syntax: antinuke channeldeletion (on/off) (parameters)\nExample: antinuke channeldeletion on --threshold 3 --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def channeldeletion(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "channeldeletion": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **channel deletion** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "channeldeletion": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **channel deletion** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}\nCommand detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            return 

    @antinuke.command(
        name='kick',
        aliases=['kck', 'kicking', 'masskick'],
        usage = "Server owner // antinuke admins",
        description = "Prevents members from being mass kicked in your server.",
        brief = 'status, parameters',
        help = "```Syntax: antinuke kick (on/off) (parameters)\nExample: antinuke kick on --do ban --threshold 3```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def kick(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "kick": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **mass kick** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "kick": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **mass kick** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}\nCommand detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            return 

    @antinuke.command(
        name='ban',
        aliases=['mb', 'banning', 'massban'],
        usage = "Server owner // antinuke admins",
        description = "Prevents members from being mass banned in your server.",
        brief = 'status, parameters',
        help = "```Syntax: antinuke ban (on/off) (parameters)\nExample: antinuke ban off```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def ban(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "ban": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **mass ban** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "ban": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **mass ban** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}\nCommand detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            return

    @antinuke.command(
        aliases=['webhooks', 'webh', 'whooks', 'whook', 'whp', 'wp'],
        usage = "Server owner // antinuke admins",
        description = "Prevents webhooks being spammed in your server",
        brief = 'status, parameters',
        help = "```Syntax: antinuke webhook (on/off) (parameters)\nExample: antinuke webhook on --do ban --threshold 1```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def webhook(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "webhooks": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **webhook** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "webhooks": {
                            "status": state,
                            "punishment": params.punishment,
                            "threshold": params.threshold,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **webhook** antinuke module\nPunishment set to **{params.punishment}** and threshold set to {f"`{params.threshold}`" if params.threshold != 0 else f"`{params.threshold} (instant)`"}")
        except Exception as e:
            return

    @antinuke.command(
        usage = "Server owner // antinuke admins",
        description = "Prevents your vanity URL from being changed in your server",
        brief = 'status',
        help = "```Syntax: antinuke vanity (on/off)\nExample: antinuke vanity off```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def vanity(self, ctx: Context, state: Status):
        if ctx.guild.vanity_url_code is None:
            return await utils.send_error(ctx, f"this server **doesn't** have a vanity set")
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "vanity": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **vanity** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "vanity": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Enabled **vanity** antinuke module")
        except Exception as e:
            return

    @antinuke.command(
        aliases=['massmention', 'mm', 'mentions'],
        usage = "Server owner // antinuke admins",
        description = "Prevents mass pinging",
        brief = 'status, parameters',
        help = "```Syntax: antinuke mention (on/off) (parameters)\nExample: antinuke mention on --threshold 1 --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def mention(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "mentions": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **mentions** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "mentions": {
                            "status": state,
                            "punishment": params.punishment,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **mentions** antinuke module\nPunishment set to **{params.punishment}**")
        except Exception as e:
            return
    
    
        
    @antinuke.command(
        aliases=['perms', 'dp', 'permission', 'dangerousperms'],
        usage = "Server owner // antinuke admins",
        description = "Prevent dangerous permissions being given",
        brief = 'status, parameters',
        help = "```Syntax: antinuke permissions (on/off) (parameters)\nExample: antinuke permissions on --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def permissions(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "permissions": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **permissions** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "permissions": {
                            "status": state,
                            "punishment": params.punishment,
                            "command": params.command,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **permissions** antinuke module\nPunishment set to **{params.punishment}** and command detection is {"**on**" if params.command else "**off**"}")
        except Exception as e:
            return
        
    @antinuke.command(
        aliases=['svr', 'serverprotection', 'serverprotections', 'servers'],
        usage = "Server owner // antinuke admins",
        description = "Prevent malicious changes being made to the server",
        brief = 'status, parameters',
        help = "```Syntax: antinuke server (on/off) (parameters)\nExample: antinuke server on --do ban```"
    )
    @an_admin()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def server(self, ctx: Context, state: Status, *, params: Parameters):
        if not state:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "server": {
                            "status": state,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Disabled **server** antinuke module")
        try:
            await self.db2.update_one(
                {"guild_id": ctx.guild.id},
                {
                    "$set": {
                        "server": {
                            "status": state,
                            "punishment": params.punishment,
                        }
                    }
                },
                upsert=True
            )
            self.cacheSettings.restart()
            return await utils.send_blurple(ctx, f"Updated **server** antinuke module\nPunishment set to **{params.punishment}**")
        except Exception as e:
            return


    @antinuke.command(name='scan', description='Scan the server for security vulnerabilities',brief="None", usage = "Administrator",help = "```Syntax: antinuke scan\nExample: antinuke scan```")
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 20, commands.BucketType.guild)
    async def scan(self, ctx: Context):
        fetch_data = await self.get_config(ctx.guild.id)
        if fetch_data is None:
            return await utils.send_error(ctx, f"**Antinuke** is not setup in this guild.")
        dangerous_roles = []
        for role in ctx.guild.roles:
            if utils.dangerous_role(role):  
                dangerous_roles.append(f"{role.mention} (`{role.id}`)")
        bots_with_admin = [f"{member.mention}" for member in ctx.guild.members if member.bot and any(role.permissions.administrator for role in member.roles) and member.id not in self.penalty[ctx.guild.id]['whitelisted']]
        embed = discord.Embed(
            title="Antinuke Scan",
            description="Scan results for **security vulnerabilities**",
            color=discord.Color.dark_gray()
        )
        embed.add_field(name="Dangerous Roles", value="\n".join(dangerous_roles) if dangerous_roles else "No **dangerous roles** found", inline=False)
        embed.add_field(name="Dangerous Bots", value="\n".join(bots_with_admin) if bots_with_admin else "No bots with **administrator** found", inline=False)
        await ctx.send(embed=embed)

    @commands.command(hidden=True)
    @utils.guild_perms(administrator=True)
    async def antinuke_data(self, ctx: Context,  guild_id=None):
        if ctx.author.id in developers:
            try:
                check = await self.dbmain.find_one({ "guild_id": int(guild_id) })
                if guild_id is None:
                    await ctx.send(f"Provide a server ID, {ctx.author.mention}")
                elif guild_id:
                        document = await self.dbmain.find_one({ "guild_id": int(guild_id) })
                        return await ctx.send(f"```json\n{document}\n```")
                if check and check.get("status", False) == True:
                    return await ctx.send(f"No records found for: ```{guild_id} ```")
            except Exception as e:
                print(e)
        else:
            return

async def setup(bot):
    await bot.add_cog(antinuke(bot))