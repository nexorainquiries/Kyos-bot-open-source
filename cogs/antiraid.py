import discord
import humanfriendly
from discord.ext import commands
import kyos_core.confirm as cop_is_gae
from kyos import bot
import pytz
import asyncio
import datetime
from datetime import timedelta
from discord.ext import tasks
import time
from _db_initiator import db
import kyos_core.utils as utils
from discord import Object
import aiohttp
from collections import defaultdict
import os

tok = os.getenv("BOT_TOKEN")
errorcol = discord.Color.brand_red()
urgecolor = discord.Color.brand_red()
success = discord.Colour.blue()
checkmoji = "<:check:1340315223055269909>"
xmoji = "<:cross:1340315221499187321> "
urgentmoji = "<:cross:1340315221499187321> "
from helpers.context import Context

def strip_codeblock(content):
	if content.startswith('```') and content.endswith('```'):
		return content.strip('```')
	return content.strip('` \n')

class antiraid(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db11 = db['antiraid']
        self.logs = db['antiraidLogs']
        self.cache = {}
        self.joins_cache = {}
        self.locks = defaultdict(asyncio.Lock)
        self.cacheAntiraid.start()

    def get_joins(self, member: discord.Member) -> int:
        if self.joins_cache.get(member.guild.id):
            self.joins_cache[member.guild.id].append(
                (datetime.datetime.now(), member.id)
            )
            to_remove = [
                m
                for m in self.joins_cache[member.guild.id]
                if (datetime.datetime.now() - m[0]).total_seconds() > 5
            ]

            for r in to_remove:
                self.joins_cache[member.guild.id].remove(r)

        else:
            self.joins_cache[member.guild.id] = [(datetime.datetime.now(), member.id)]

        return len(self.joins_cache[member.guild.id])
    
    @commands.Cog.listener("on_member_join")
    async def mass_join_event(self, member: discord.Member):
        if member.guild.me.guild_permissions.administrator:
            check = self.cache.get(member.guild.id)
            if check and check.get("massjoin", False):
                rate = check.get("rate")
                if rate:
                    joins = self.get_joins(member)
                    if joins > rate:
                        async with self.locks[member.guild.id]:
                            tasks = [
                                member.guild.ban(
                                    user=Object(m[1]),
                                    reason="antiraid: mass join prevention",
                                )
                                for m in self.joins_cache[member.guild.id]
                            ]
                            await asyncio.gather(*tasks)
                            self.joins_cache = []

                            url = f"https://discord.com/api/v9/guilds/{member.guild.id}/incident-actions"
                            until = (
                                discord.utils.utcnow() + datetime.timedelta(minutes=30)
                            ).isoformat()

                            headers = {
                                "Authorization": f"Bot {tok}",
                                "Content-Type": "application/json",
                            }

                            data = {
                                "dms_disabled_until": until,
                                "invites_disabled_until": until,
                            }

                            async with aiohttp.ClientSession(headers=headers) as cs:
                                async with cs.put(url, json=data) as r:
                                    print(r.status)

    @tasks.loop(minutes=75) 
    async def cacheAntiraid(self):
        guild_ids = []
        ages = []
        antiraids = []
        ignored = []
        defaultpfps = []
        penaltys = []
        rates = []
        massjoin = []
        
        for i in await self.db11.find({}).to_list(length=999):
            get_guilds = i['guild_id']
            get_ages = i['age']
            get_antiraids = i['antiraid']
            get_ignored = i['ignored']
            get_defaultpfp = i.get('defaultpfp')
            get_penaltys = i['penalty']
            get_rates = i.get("rate")
            get_massjoin = i.get("massjoin")
            
            guild_ids.append(get_guilds)
            ages.append(get_ages)
            antiraids.append(get_antiraids)
            ignored.append(get_ignored)
            defaultpfps.append(get_defaultpfp)
            penaltys.append(get_penaltys)
            rates.append(get_rates)
            massjoin.append(get_massjoin)
        
        self.cache = {get_guilds: {'age': age, 'rate': rates, 'massjoin': massjoin, 'antiraid': antiraid, 'ignored': ignore, 'penalty': penalty, 'defaultpfp': defaultpfp} for (get_guilds, age, antiraid, ignore, penalty, defaultpfp, rates, massjoin) in zip(guild_ids, ages, antiraids, ignored, penaltys, defaultpfps, rates, massjoin)}
        
    @cacheAntiraid.before_loop
    async def before_cacheAntiraid(self):
        await self.bot.wait_until_ready()

    @commands.group(
        usage = 'manage_guild',
        description = 'Keep your server protected from those attempting to mass raid with new accounts or instant joins.',
        brief = 'subcommand',
        help = f'```Syntax: antiraid (subcommand)\nExample: antiraid enable```'
    )
    @commands.guild_only()
    @utils.guild_perms(manage_guild=True)
    async def antiraid(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            print(e) 
            
    @antiraid.command(
        aliases = ['nopfp'],
        usage = "Manage_guild",
        description = "Toggle the antiraids profile picture module.",
        brief = "arg",
        name='pfp',
        help = "```Syntax: antiraid defaultpfp (on/off)\nExample: antiraid defaultpfp on```"
    )
    @utils.guild_perms(manage_guild=True)
    async def antiraid_defaultpfp(self, ctx, arg): 
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")
        if arg not in ['on', 'off', 'disable', 'enable']:
            return await utils.send_error(ctx, f"Invalid argument, toggle must be **on or off**")
        if arg == "on" or arg == "enable":
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$set": { "defaultpfp": "on"}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"Enabled **profile picture** protection")
        if arg == "off" or arg == "disable":
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$set": { "defaultpfp": "off"}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"Disabled **profile picture** protection")
    
    @antiraid.command(
        usage = "administrator",
        description = "Ban any users that joned your server in a specific timeframe",
        brief = 'minutes',
        help = "```Syntax: antiraid massban (time)\nExample: antiraid massban 50m```"
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 120, commands.BucketType.member)
    async def massban(self, ctx: Context, time: str):
        ids = []
        try:
            seconds = humanfriendly.parse_timespan(time)
        except humanfriendly.InvalidTimespan:
            return await utils.send_error(ctx, f"Invalid **duration**, please use a valid format like `1h`, `30m`, `2d`, etc.")
        if seconds > 3600:
            return await utils.send_error(ctx, f"Duration cannot **exceed** `2 hours`")
        else:
            d = discord.utils.utcnow() - timedelta(seconds=seconds)
            for mem in ctx.guild.members:
                sti = mem.joined_at
                if sti > d:
                    ids.append(mem.id)

            if not ids:
                return await utils.send_error(ctx, f"No accounts have joined in the past ``{humanfriendly.format_timespan(seconds)}``")
            else:
                yes = discord.Embed(description=f"{urgentmoji} Are you sure you want to ban ``{len(ids)}`` **member(s)** who joined in the past ``{humanfriendly.format_timespan(seconds)}`?", color=urgecolor)
                msg = await ctx.send(embed=yes)
                yes2 = discord.Embed(description=f"<a:kyos_loading:1221900467135582331>: Initiating...", color=discord.Color.dark_gray())
                async def confirm():
                    await msg.edit(view=None, embed=yes2)
                    rows = []
                    content = discord.Embed(description = "", color=discord.Color.blue())
                    for  i in rows:
                        await i.ban()
                        rows.append(f"{i}")
    
                    content.description = "\n".join(rows)
                    return await ctx.paginate(content)

                async def cancel():
                    no = discord.Embed(description=f"{xmoji} Antiraid **joined massban** process cancelled.", color=errorcol)
                    await msg.edit(view=None, embed=no)
                    pass

                confirmed:bool = await cop_is_gae.confirm(self, ctx, msg)
                if confirmed:
                    await confirm()
                else:
                    await cancel()

    @antiraid.command(
        aliases = ['punishment', 'do', 'action'],
        name='penalty',
        description = "Set the antiraid punishment.",
        brief = 'penalty',
        help = "```Syntax: antiraid penalty (ban/kick)\nExample: antiraid penalty ban```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def antiraid_penalty(self, ctx, penalty):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")
        if penalty == "ban":
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$set": { "penalty": "ban"}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"Punishment now set to **ban**")
        if penalty == "kick":
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$set": { "penalty": "kick"}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"Punishment now set to **kick**")

    @antiraid.command(
        aliases=['mj', 'massj', 'joinspam'],
        description='Configure the antiraids mass join prevention',
        brief='parameters',
        name='massjoin',
        help='```Syntax: antiraid massjoin (state) (rate)\nExample: antiraid massjoin on  3```'
    )
    @commands.cooldown(1,5, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True)
    async def antiraid_massjoin(self, ctx: commands.Context, status: str, rate: int = 3):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")
        if status not in ['off', 'disable', 'enable', 'on']:
            return await utils.send_error(ctx, f"Invalid toggle, must be **on or off**")
        
        if status in ['enable', 'on']:
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$set": {"rate": rate, "massjoin": True}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"Mass join prevention now **active** with a rate of `{rate}/5s`")
        else:
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$set": {"rate": None, "massjoin": False}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, "Mass join prevention is now **disabled**")
    
    @antiraid.command(
        aliases = ['logger', 'log'],
        description = "Set a channel that all antiraid detections will send to",
        brief = 'channel',
        name='logging',
        help = "```Syntax: antiraid channel (channel)\nExample: antiraid channel #security-logs```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1,5, commands.BucketType.member)
    async def antiraid_logs(self, ctx, channel: discord.TextChannel):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")
        await self.logs.update_one({"guild_id": ctx.guild.id}, {"$set": {"channel": channel.id}}, upsert=True)
        return await utils.send_blurple(ctx, f"Log channel for **antiraid events** now set to {channel.jump_url}")
    

    @antiraid.command(
        aliases = ["config", "configure", 'settings', 'status', 'cfg'],
        usage = "Manage_guild",
        description = "View the current antiraid settings within your server",
        brief = "None",
        name='configuration',
        help = "```Syntax: antiraid status```"
        )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1,5, commands.BucketType.member)
    async def antiraid_status(self, ctx):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")
        try:
            whens = fetchdata
            when = whens.get('time', "N/A")
            who = whens.get('author', "N/A")
            find = whens.get('age', "N/A")
            defaultpfp = whens.get('defaultpfp', "N/A")
            if "on" in defaultpfp:
                defaultpfp = checkmoji
            else:
                defaultpfp = xmoji
            massjoin = whens.get("massjoin", False)
            if massjoin:
                massjoin = checkmoji
            else:
                massjoin = xmoji
            penalty = whens.get('penalty', "N/A")
            log_find = await self.logs.find_one({"guild_id": ctx.guild.id})
            log_chan = 'N/A'
            if log_find is not None:
                iddd = log_find['channel']
                log_chan = f"<#{iddd}>" if iddd else 'N/A'
            embed2 = discord.Embed(title=f"Antiraid Configuration", color=discord.Color.dark_gray())
            embed2.add_field(name="Setup", value=f">>> **Minimum account age:** `{find}` days\n**Punishment:** {penalty}\n**Log channel:** {log_chan if log_chan else 'None'}")
            embed2.add_field(name='Protections', value=f">>> **Minimum Account Age:** {checkmoji if find else xmoji}\n**Default Profile Picture:** {defaultpfp}\n**Mass Join:** {massjoin} (`{whens.get("rate", 0)}/5s`)")
            embed2.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
            embed2.timestamp = ctx.message.created_at
            await ctx.send(embed=embed2)

        except Exception as e:
            print(e)

    @antiraid.command(
        aliases = ['accage', 'accountage'],
        usage = 'Manage_guild',
        description = "Sets the antiraid minimum account age",
        brief = "days",
        name='age',
        help = "```Syntax: antiraid accountage (days)\nExample: antiraid accountage 3```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 14, commands.BucketType.user)
    async def min_account_age(self, ctx, age: int):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")
        
        if age < 1:
            return await utils.send_error(ctx, f"Minimum age cannot be lower than **1 day**")
        await self.db11.update_one({"guild_id": ctx.guild.id}, {"$set": {"age": age}})
        self.cacheAntiraid.restart()
        return await utils.send_blurple(ctx, f"**Antiraid minimum age** now set to: `{age} day(s)`")
        
        
    @antiraid.command(
        aliases = ['on'],
        usage = 'Manage_guild',
        description = "Enable the antiraid",
        brief = "none",
        name='enable',
        help = "```Syntax: antiraid enable```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 20, commands.BucketType.member)
    async def antiraid_enable(self, ctx):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is not None:
            return await utils.send_error(ctx, f"**Antiraid** has already been setup.")
        else:
            time_current = discord.utils.format_dt(datetime.datetime.now(tz=pytz.timezone('Europe/London'),), style='R')
            author_current = f"<@{ctx.author.id}>"
            await self.db11.insert_one({
                "guild_id": ctx.guild.id,
                "age": 3,
                "time": time_current,
                "author": author_current,
                "antiraid": "Enabled",
                "ignored": [],
                "penalty": "ban",
                "defaultpfp": "on"
            })
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"**Antiraid** is now **enabled**")

    @antiraid.command(
        aliases = ['turnoff', 'disable'],
        usage = 'Manage_guild',
        description = "Disable the antiraid",
        brief = "None",
        name='off',
        help = "```Syntax: antiraid off```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 20, commands.BucketType.member)
    async def antiraid_disabled(self, ctx):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")
        await self.db11.delete_one({ "guild_id": ctx.guild.id})
        await self.logs.delete_one({"guild_id": ctx.guild.id})
        self.cacheAntiraid.restart()
        return await utils.send_blurple(ctx, f"Successfully **disabled** the antiraid")
    

    @commands.command(name='rj', aliases=['rjoins', 'recentjoins', 'newmembers', 'nj', 'newjoins'], description='Receive a list of the recently joined members', help='```Syntax: recentjoins```', usage='manage messages', brief='none')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def joins(self, ctx: Context):
        msg = await utils.send_blurple(ctx, f"Gathering **statistical data...**")

        members = sorted(
            [
                m
                for m in ctx.guild.members
                if (
                    datetime.datetime.now() - m.joined_at.replace(tzinfo=None)
                ).total_seconds()
                < 3600 * 24
            ],
            key=lambda m: m.joined_at,
            reverse=True,
        )
        list = [
                f"**{m}** ({discord.utils.format_dt(m.joined_at, style='R')})"
                for m in members
            ]
        await msg.edit(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Appending to **lists...**", color=discord.Color.dark_gray()))
        
        if len(list) == 0:
            return await utils.send_error(ctx, f"No **recent joins** in the past `24 hours`")
        
        emn = discord.Embed(title='Recent Joins', description="", color=discord.Color.dark_gray())
        emn.timestamp = ctx.message.created_at
        emn.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        emn.set_footer(text=f"{len(list)} new member(s) in the past 24 hours")

        emn.description = '\n'.join(list)
        await msg.delete()
        return await ctx.paginate(emn)

    @antiraid.command(
        name='ignore',
        aliases=['bypass', 'whitelist', 'wl'],
        usage='Manage_guild',
        description="Allow a user to bypass the antiraid",
        brief="user",
        help="```Syntax: antiraid ignore (user)\nExample: antiraid ignore @kyos```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 14, commands.BucketType.user)
    async def antiraid_ignore(self, ctx, toignore: discord.User):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")

        oop = fetchdata['ignored']
        if toignore.id not in oop:
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$push": {"ignored": toignore.id}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"**{toignore.name}** is now **ignored** from the **antiraid** and will **not be affected**")
        else:
            await self.db11.update_one({"guild_id": ctx.guild.id}, {"$pull": {"ignored": toignore.id}})
            self.cacheAntiraid.restart()
            return await utils.send_blurple(ctx, f"**{toignore.name}** is no longer **ignored** from the antiraid and **will be affected**")
            
    @antiraid.command(name='whitelisted', aliases=['bypassers', 'exempt'], description='View the users able to bypass the antiraid', usage='manage server', brief='none', help='```Syntax: antiraid whitelisted```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 14, commands.BucketType.user)
    async def antiraid_whitelisted(self, ctx: Context):
        fetchdata = self.cache.get(ctx.guild.id)
        if fetchdata is None:
            return await utils.send_error(ctx, f"**Antiraid** has not been setup.")

        oop = fetchdata['ignored']
        rows = []
        for index, i in enumerate(oop, start=1):
            rows.append(f"<@{i}>")
        
        if len(rows) == 0:
            return await utils.send_error(ctx, f"Nobody is currently whitelisted from the **antiraid**")
        embed = discord.Embed(title='Antiraid Whitelisted', description='\n'.join(rows), color=discord.Color.dark_gray())
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        return await ctx.paginate(embed)
        

        
        
    @commands.Cog.listener()
    async def on_member_join(self, member):
        try:
            guild = member.guild
            
            try:
                oopp = self.cache[guild.id]
            except KeyError:
                return
            oop= oopp['age']
            check = oopp['antiraid']
            ignored = oopp['ignored']
            penalty = oopp['penalty']
            avatarcheck = oopp['defaultpfp']
            
            log_chan_id = await self.logs.find_one({"guild_id": member.guild.id})
            
            try:
                anti_raid_log_channel = member.guild.get_channel(log_chan_id['channel'])
            except:
                pass

            if "Enabled" in check:
                    if member.id in ignored:
                        return
                    else:  
                        if oop:
                            now = timedelta(days=oop).days
                            seconds = now * 24 * 60 * 60
                            if time.time() - member.created_at.timestamp() < seconds: 
                                if penalty == "kick":
                                    try:
                                        embed=discord.Embed(description=f"You've been **kicked** from {member.guild.name}\n>The minimum account age to join this server is **{now} days**", color=discord.Color.dark_gray())
                                        embed.set_author(text='kyos antiraid', icon_url=member.guild.me.avatar.url if member.guild.me.avatar else None)
                                        embed.timestamp = datetime.datetime.today()
                                        await member.send(embed=embed)
                                    except:
                                        pass
                                    return await member.kick(reason=f"antiraid: account younger than {now} days")
                                if penalty == "ban":
                                    try:
                                        embed=discord.Embed(description=f"You've been **banned** from {member.guild.name}\n>The minimum account age to join this server is **{now} days**", color=discord.Color.dark_gray())
                                        embed.set_author(text='kyos antiraid', icon_url=member.guild.me.avatar.url if member.guild.me.avatar else None)
                                        embed.timestamp = datetime.datetime.today()
                                        await member.send(embed=embed)
                                    except:
                                        pass

                                    return await member.ban(reason=f"antiraid: account younger than {now} days")
                                
                        if avatarcheck == "on":
                            try:
                                if member.avatar is None:
                                    if penalty == "kick":
                                        try:
                                            embed=discord.Embed(description=f"You've been **kicked** from {member.guild.name}\n>Your account must not have a **default profile picture**", color=discord.Color.dark_gray())
                                            embed.set_author(text='kyos antiraid', icon_url=member.guild.me.avatar.url if member.guild.me.avatar else None)
                                            embed.timestamp = datetime.datetime.today()
                                            await member.send(embed=embed)
                                        except:
                                            pass
                                        return await member.kick(reason=f"antiraid: account doesn't have a profile picture")
                                    if penalty == "ban":
                                        try:
                                            embed=discord.Embed(description=f"You've been **banned** from {member.guild.name}\n>Your account must not have a **default profile picture**", color=discord.Color.dark_gray())
                                            embed.set_author(text='kyos antiraid', icon_url=member.guild.me.avatar.url if member.guild.me.avatar else None)
                                            embed.timestamp = datetime.datetime.today()
                                            await member.send(embed=embed)
                                        except:
                                            pass
                                        return await member.ban(reason=f"antiraid: account doesn't have a profile picture")
                            except Exception as e:
                                print(e)
                        else:
                            pass
            else:
                return
        except: pass; return

async def setup(bot):
    await bot.add_cog(antiraid(bot)) 