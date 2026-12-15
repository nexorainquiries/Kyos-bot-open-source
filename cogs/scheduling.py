import discord
from discord.ext import commands

from builtins import bot
import os
import pytz
import asyncio
from _db_initiator import db
import kyos_core.utils as utils
from discord.ext.commands import CooldownMapping
import typing
import humanfriendly
from helpers.context import Context
import datetime
from discord.ext import commands, tasks

def an_admin():
    async def predicate(ctx: commands.Context):
        global bot
        dataa = bot.an_penalty.get(ctx.guild.id, {})
        admins = dataa.get("admins", [])
        if ctx.author.id == ctx.guild.owner_id or ctx.author.id in admins:
            return True
        await utils.send_error(ctx, f"Only **antinuke admins** may use this command.")
        return False
    return commands.check(predicate)

class nukes(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cooldown = CooldownMapping.from_cooldown(2, 6, commands.BucketType.user)
        self.db = db['scheduling']
        self.cache = {}
        self.cacheSchedules.start()
        self.processScheduledTasks.start()
        
    
        
    @tasks.loop(seconds=30)
    async def processScheduledTasks(self):
        current_time = datetime.datetime.now()
        
        for guild_id, nukes in self.cache.items():
            guild = self.bot.get_guild(guild_id)
            if not guild:
                continue
            
            for channel_id, nuke in list(nukes.items()):
                if not isinstance(nuke, dict):
                    continue
                
                nuke_time = nuke.get("time")
                if not isinstance(nuke_time, datetime.datetime):
                    nuke_time = datetime.datetime.fromtimestamp(nuke_time)
                
                if nuke_time > current_time:
                    continue
                
                channel = guild.get_channel(int(channel_id))
                if not channel:
                    await self.db.update_one({"guild_id": guild_id}, {"$unset": {channel_id: ""}})
                    del self.cache[guild_id][f"{channel_id}"]
                    continue
                
                action_type = nuke.get("type")
                is_permanent = nuke.get("permanent", False)
                
                if action_type == "delete":
                    await channel.delete(reason='scheduled nuke: channel deletion nuke action')
                    
                elif action_type == "clone":
                    await channel.clone(name=f"{channel.name}", reason='scheduled nuke: channel cloning nuke action')
                
                if not is_permanent:
                    await self.db.update_one({"guild_id": guild_id}, {"$unset": {channel_id: ""}})
                    del self.cache[guild_id][channel_id]
                else:
                    nuke_interval = (nuke_time - current_time).total_seconds() 
                    new_nuke_time = current_time + datetime.timedelta(seconds=nuke_interval)
      
                    await self.db.update_one(
                        {"guild_id": channel.guild.id}, 
                        {
                            "$set": {
                                f"{channel.id}": {  
                                    "time": new_nuke_time
                                }
                            }
                        }, upsert=True
                    )
                    self.cache[guild_id][channel_id]["time"] = new_nuke_time

            self.cache[guild_id] = {key: value for key, value in self.cache[guild_id].items() if isinstance(value, dict) and value.get("time") > current_time}

    @processScheduledTasks.before_loop
    async def before_shedulesAction(self):
        await self.bot.wait_until_ready()
        
    @tasks.loop(minutes=60)
    async def cacheSchedules(self):
        getEntries = self.db.find({})
        

        for entry in await getEntries.to_list(length=200):
            guild_id = entry['guild_id'] 
            self.cache[guild_id] = {}  

            for key, value in entry.items():
                if key == 'guild_id':  
                    continue

                self.cache[guild_id][key] = value
                
    @cacheSchedules.before_loop
    async def before_schCaching(self):
        await self.bot.wait_until_ready()
                
    @commands.group(name='nuke', brief='subcommand', help='```Syntax: nuke (subcommand) (arguments)\nExample: nuke add #general 2h delete```', aliases=['nk', 'nuk', 'nukee'], description='Clone/delete channels on a nuked time', usage='administrator')
    @utils.guild_perms(administrator=True)
    @utils.server_premium()
    @an_admin()
    async def nuke(self, ctx: commands.Context) -> discord.Message:
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
    
    @nuke.command(name='add', description='Schedule a channels deletion or clone it later on', aliases=['new', 'chl', 'chan'], help='```Syntax: nuke add (channel) (time) (clone/delete)\nExample: nuke add #general 3d delete```', usage='administrator', brief='subcommand')
    @commands.cooldown(1,10,commands.BucketType.user)
    @utils.guild_perms(administrator=True)
    @utils.server_premium()
    @an_admin()
    async def nuke_ch(self, ctx: commands.Context, channel: typing.Union[discord.TextChannel, discord.VoiceChannel], time: str = '5d', type: typing.Literal['clone', 'delete'] = 'delete', permanent: str = '') -> discord.Message:
        try:
            seconds = humanfriendly.parse_timespan(time)
        except:
            return await utils.send_error(ctx, f"Invalid** nuke time.")
        
        if seconds > 604800:
            return await utils.send_error(ctx, f"**Nuke length** can only be a maximum of **7 days**")
        
        cheduled_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
        timestamp = int(cheduled_time.timestamp())
    
        timee = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
        await self.db.update_one(
            {"guild_id": ctx.guild.id}, 
            {
                "$set": {
                    f"{channel.id}": {  
                        "time": timee,
                        "type": type,
                        "permanent": True if '--perm' in permanent else False
                    }
                }
            }, upsert=True
        )
        self.cacheSchedules.restart()
        
        return await utils.send_blurple(ctx, f"New **channel nuke** created (action: **{type}**, time: <t:{timestamp}:R>, permanent: {True if '--perm' in permanent else False})")
    
    @nuke.command(name='list', aliases=['ls', 'view', 'all', 'viewall'], description='View the actives nukes', usage='administrator', brief='None', help='```Syntax: nuke list```')
    @commands.cooldown(1, 6, commands.BucketType.member)
    @utils.guild_perms(administrator=True)
    @utils.server_premium()
    @an_admin()
    async def nuke_list(self, ctx: Context):
        nuke_data = await self.db.find_one({"guild_id": ctx.guild.id})
    
        if nuke_data is None:
            return await utils.send_error(ctx, f"No **nukes** scheduled")
        
        triggers = []
        
        for channel_id, nuke_info in nuke_data.items():
            if channel_id in ["_id", "guild_id"]:
                continue 
            
            nuke_type = nuke_info.get("type")
            nuke_time = nuke_info.get("time")

            triggers.append(
                f"<#{channel_id}> (action: **{nuke_type}**, <t:{int(nuke_time.timestamp())}:R>)\n"
            )
        
        if len(triggers) == 0:
            return await utils.send_error(ctx, f"no **nukes** found")
        
        embed = discord.Embed(title='Schedules List', color=discord.Color.dark_gray())
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        embed.description = '\n'.join(triggers)
        return await ctx.paginate(embed)

    @nuke.command(name='remove', aliases=['delete', 'del', 'rem', 'remv'], description='Remove a nuke event', usage='administrator', brief='channel', help='```Syntax: nuke remove (channel)```')
    @commands.cooldown(1, 8, commands.BucketType.member)
    @utils.guild_perms(administrator=True)
    @utils.server_premium()
    @an_admin()
    async def nuke_remove(self, ctx: commands.Context, channel: typing.Union[discord.TextChannel, discord.VoiceChannel]):
        await self.db.update_one({"guild_id": ctx.guild.id}, {"$unset": {f"{channel.id}": ""}}, upsert=True)
        self.cacheSchedules.restart()
        return await utils.send_blurple(ctx, f"Removed **nuke** for {channel.jump_url}")
    
    @nuke.command(name='edit', description='Edit the action and time of a nuke.', usage='administrator', brief='channel, time, action', help='```Syntax: nuke edit (channel) (time) (clone/delete)\nExample: nuke edit #general 2h delete```')
    @commands.cooldown(1, 8, commands.BucketType.member)
    @utils.guild_perms(administrator=True)
    @utils.server_premium()
    @an_admin()
    async def nuke_edit(self, ctx: commands.Context, channel: typing.Union[discord.TextChannel, discord.VoiceChannel], time: str, action: typing.Literal['clone', 'delete'] = 'delete'):
        try:
            dd = self.cache[ctx.guild.id][f"{channel.id}"]
        except KeyError:
            return await utils.send_error(ctx, f"No **existing** nuke found for {channel.jump_url}")
        
        try:
            seconds = humanfriendly.parse_timespan(time)
        except:
            return await utils.send_error(ctx, f"Invalid** nuke time.")
        
        cheduled_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
        timestamp = int(cheduled_time.timestamp())
    
        timee = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
        await self.db.update_one(
            {"guild_id": ctx.guild.id}, 
            {
                "$set": {
                    f"{channel.id}": {  
                        "time": timee,
                        "type": action
                    }
                }
            }, upsert=True
        )
        self.cacheSchedules.restart()
        return await utils.send_blurple(ctx, f"Edited nuke for {channel.jump_url} (action: **{action}**, time: <t:{timestamp}:R>)")
        
async def setup(bot):
    await bot.add_cog(nukes(bot))