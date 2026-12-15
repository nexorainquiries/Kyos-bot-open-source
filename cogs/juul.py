import discord
import kyos_core.confirm as cop_is_gae
from discord.ext import commands
import pymongo
from kyos import bot
import os
import pytz
import asyncio
import datetime
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
import random
from _db_initiator import *
import kyos_core.utils as utils
from discord.ext import tasks

class juul(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.juul_db = db['juul']
        self.juul_cache_ = {}
        self.juul_cache.start()
        
    @tasks.loop(minutes=30) 
    async def juul_cache(self):
        get_ignored_data = self.juul_db.find({})
        guild_ids = []
        owners = []
        hitss = []
        current_holders = []
        locked = []
        
        for entry in await get_ignored_data.to_list(length=999):
            guild_id = entry['guild_id']
            owner = entry.get('owner', None)
            hits = entry.get('hits', 0)
            current_holder = entry.get('current_holder', None)
            lock = entry.get('locked', False)
            guild_ids.append(guild_id)
            owners.append(owner)
            hitss.append(hits)
            current_holders.append(current_holder)
            locked.append(lock)
            
        
        self.juul_cache_ = {
            guild_id: {
                'hits': hitss,
                "current_holder": current_holders,
                "owner": owners,
                "locked": locked
            }
            for guild_id, hitss, current_holders, owners, locked in zip(guild_ids, hitss, current_holders, owners, locked)
        }
    
    @commands.group(invoke_without_subcommand=True, aliases=['vape', 'jul', 'jl'], usage = 'None', description='Simulate interactions with a juul through kyos.', brief='subcommand')
    @commands.guild_only()
    async def juul(self, ctx: commands.Context):

        if ctx.subcommand_passed is None:
            await utils.send_command_help(ctx=ctx, command=ctx.command.name)

    @juul.command(name='hit', description=f"Hit the juul...", help='```Syntax: juul hit```', usage='none', brief='none')
    @commands.cooldown(1, 10, commands.BucketType.member)
    async def juul_hit(self, ctx):
        
        try:
            juul_find = self.juul_cache_[ctx.guild.id]
        except:
            return await utils.send_error(ctx, f"Nobody has claimed the **juul**, run `{ctx.prefix}juul claim` to claim it!")
        
        if juul_find['locked'] == True:
            return await utils.send_issue(ctx, f"This servers juul is **locked**!")
        
        if juul_find['current_holder'] != ctx.author.id:
            return await utils.send_error(ctx, f"You don't **currently** hold the juul, <@{juul_find['current_holder']}> currently has it!")
        
        time_now = discord.utils.format_dt(datetime.datetime.now(tz=pytz.timezone('Europe/London')), style="R")
        await self.juul_db.update_one(
            {"guild_id": ctx.guild.id}, 
            {"$set": {"current_holder": ctx.author.id, "last_used": time_now}, "$inc": {"hits": 1}}, upsert=True
        )
        self.juul_cache.restart()
        juul_find = self.juul_cache_[ctx.guild.id]
        return await utils.send_blurple(ctx, f"You **hit** the juul, it now has **{juul_find['hits'] + 1} hits!**")
        
    @juul.command(name="claim", description="Claim a juul.", help='```Syntax: juul claim```')
    @commands.cooldown(1, 8 , commands.BucketType.member)
    async def juul_claim(self, ctx):
        
        await self.juul_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"owner": ctx.author.id, "current_holder": ctx.author.id}}, upsert=True)
        self.juul_cache.restart()
        return await utils.send_blurple(ctx, f"You now **own** the **juul!**")
    
    @juul.command(name='pass', aliases=['give'], description='Pass the juul to somebody else!', usage='none', brief='member', help='```Sytax: juul pass (member)```')
    @commands.cooldown(1, 8, commands.BucketType.member)
    async def juul_pass(self, ctx:commands.Context, member: discord.Member):
        if member.id == ctx.author.id:
            return await utils.send_error(ctx, f"You can't **pass** the juul to **yourself**!")
        
        if member.bot:
            return await utils.send_error(ctx, f"You can't pass the **juul** to a **bot...**")
        try:
            juul_find = self.juul_cache_[ctx.guild.id]
        except:
            return await utils.send_error(ctx, f"Nobody has claimed the **juul**, run `{ctx.prefix}juul claim` to claim it!")
        
        if juul_find['current_holder'] != ctx.author.id:
            return await utils.send_error(ctx, f"You don't **currently** hold the **juul**!")
        
        await self.juul_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"current_holder": member.id}}, upsert=True)
        self.juul_cache.restart()
        return await utils.send_blurple(ctx,f"You have now passed the **juul** to **{member.name}!**")
        
        
    @juul.command(name="unclaim", aliases=["drop"], description=f"Unclaim a juul...", help='```Syntax: juul unclaim```', usage='none', brief='none')
    @commands.cooldown(1, 8, commands.BucketType.member)
    async def juul_unclaim(self, ctx):
        try:
            juul_find = self.juul_cache_[ctx.guild.id]
        except:
            return await utils.send_error(ctx, f"Nobody has claimed the **juul**, run `{ctx.prefix}juul claim` to claim it!")

        if juul_find['owner'] != ctx.author.id:
            return await utils.send_error(ctx, f"You don't own the **juul**!")
        
        await self.juul_db.update_one({"guild_id": ctx.guild.id}, {"$set": {"owner": ctx.guild.owner_id}}, upsert=True)
        self.juul_cache.restart()
        return await utils.send_blurple(ctx, f"You have **unclaimed** the **juul!**")
    
    @juul.command(name="view", aliases=['list'], description="View the juuls status", help='```Example: juul view```', usage='none', brief='none')
    @commands.cooldown(1, 7, commands.BucketType.member)
    async def juul_list(self, ctx):
        try:
            finderr = self.juul_cache_[ctx.guild.id]
        except:
            return await utils.send_error(ctx, f"Nobody has claimed the **juul**, run `{ctx.prefix}juul claim` to claim it!")

        return await utils.send_blurple(ctx, f"The **juul** is currently held by <@{finderr['current_holder']}>, it has **{finderr['hits']}** hits and is {'**unlocked**' if finderr['locked'] == False else '**locked**'}!")
        
    @juul.command(name="reset", description='Reset the juul', help='```Syntax: juul reset```', usage='manage server', brief='none')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    async def juul_reset(self, ctx):
        flavs = ["berry ripple", "mint ice", "strawberry", "watermelon", "blackcurrant"]
        msg = await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Are you sure you'd like to **reset** the juul? This is irreverisible.", color=discord.Color.dark_gray()))

        async def confirm():
            await self.juul_db.delete_many({"guild_id": ctx.guild.id})
            self.juul_cache.restart()
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Successfully** reset the **juul,** inserted new pod with the flavour `{random.choice(flavs)}`", color=discord.Color.green()))

        async def cancel():
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: No longer resetting the **juul.**", color=discord.Color.dark_gray()))

        confirmed = await cop_is_gae.confirm(self, ctx, msg)
        if confirmed:
            await confirm()
        else:
            await cancel()
            
    @juul.command(name='lock', aliases=['toggleof', 'toggleoff'],description='Lock the juul from being hit',  usage='manage server', brief='none', help='```Syntax: juul lock```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    async def juul_lock(self, ctx: commands.Context):
        try:
            self.juul_cache_[ctx.guild.id]
        except:
            return await utils.send_error(ctx, f"Nobody has claimed the **juul**, run `{ctx.prefix}juul claim` to claim it!")
        
        await self.juul_db.update_one(
            {"guild_id": ctx.guild.id}, 
            {"$set": {"locked": True}}, upsert=True
        )
        self.juul_cache.restart()
        return await utils.send_blurple(ctx, f"Successfully locked this servers **juul!**")
    
    @juul.command(name='unlock', aliases=['toggleon'], description='Unlock the juul',  usage='manage server', brief='none', help='```Syntax: juul unlock```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    async def juul_unlock(self, ctx: commands.Context):
        try:
            self.juul_cache_[ctx.guild.id]
        except:
            return await utils.send_error(ctx, f"Nobody has claimed the **juul**, run `{ctx.prefix}juul claim` to claim it!")
        
        await self.juul_db.update_one(
            {"guild_id": ctx.guild.id}, 
            {"$set": {"locked": False}}, upsert=True
        )
        self.juul_cache.restart()
        return await utils.send_blurple(ctx, f"Successfully unlocked this servers **juul!**")
    
    @juul.command(name='steal', aliases=['take'], description='Steal the juul!', usage='none', brief='none', help='```Syntax: juul steal```' )
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def juul_steal(self, ctx:commands.Context):
        try:
            finder = self.juul_cache_[ctx.guild.id]
        except:
            return await utils.send_error(ctx, f"Nobody has claimed the **juul**, run `{ctx.prefix}juul claim` to claim it!")
        
        if finder['current_holder'] == ctx.author.id:
            return await utils.send_error(ctx, f"You **already** retain the juul!")
        await self.juul_db.update_one(
            {"guild_id": ctx.guild.id}, 
            {"$set": {"current_holder": ctx.author.id}}, upsert=True
        )
        self.juul_cache.restart()
        return await utils.send_blurple(ctx, f"You stole the **juul** from <@{finder['current_holder']}>")
         
async def setup(bot):
    await bot.add_cog(juul(bot))