import kyos_core.confirm as cop_is_gae
import discord, kyos_core.utils as util
import discord
from datetime import datetime
from discord.ext import commands
from colorama import init
from _db_initiator import db
from kyos import bot
import kyos_core.utils as utils
from helpers.context import Context
class namehistory(commands.Cog):
    def __init__(self, bot):
        self.bot = bot 
        self.namehistory_db = db['nameHistory']
        self.status = {}

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        now = datetime.now()
        dt_string = discord.utils.format_dt(now)
        if before.display_name != after.display_name:
            try:
                await self.namehistory_db.update_one({ "guild_id": before.guild.id, "User": f"{before.id}" }, { "$push": { "nameHistory": f"`{after.display_name}` ({dt_string})" }}, upsert=True)
            except Exception as e:
                pass; return
        else:
            return
    
    @commands.command(
        aliases=['nhistory', 'names', 'allnames', 'recentnames', 'nh'],
        usage='None',
        description="View all of your past server nicknames",
        brief='user',
        help="```Syntax: namehistory (member)\nExample: namehistory @kapo_.```"
    )
    @commands.guild_only()
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def namehistory(self, ctx: Context, member: discord.Member = None):
        try:
            if member is None:
                member = ctx.author
            data = await self.namehistory_db.find_one({"guild_id": ctx.guild.id, "User": f"{member.id}"})
            if data is None:
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **nickname history** found for **{ctx.author.display_name}**"))  
            names = data["nameHistory"]
            content = discord.Embed(description="")
            rows = []
            for i in names:
                rows.append(f"{i}")
            content.set_author(name=f"{member.name}'s server nickname history", icon_url=member.display_avatar.url)
            content.color = discord.Color.dark_gray()
            content.set_thumbnail(url=member.display_avatar.url)
            content.timestamp = ctx.message.created_at
            rows.reverse()
            content.description = "\n".join(rows)
            return await ctx.paginate(content, 20, 0, True)
        except Exception as e:
            return


    @commands.command(
        aliases=['clearname', 'deletenames', 'nicknameclear', 'nickclear'],
        description = 'Clear all your namehistory data',
        brief = 'None',
        usage = 'None',
        help = '```Syntax: clearnames```'
    )
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def clearnames(self, ctx):
        data = await self.namehistory_db.find_one({"User": f"{ctx.author.id}"})
        if data:
            msg = await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Are you sure you'd like to **clear** all your **server nickname** logs?", color=discord.Color.dark_gray()))

            async def confirm():
                await self.namehistory_db.delete_many({"User": f"{ctx.author.id}"})
                await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Deleted** all server nickname logs for **{ctx.author.display_name}**", color=discord.Color.dark_gray()))

            async def cancel():
                await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Cancelled** the task.", color=discord.Color.dark_gray()))

            confirmed = await cop_is_gae.confirm(self, ctx, msg)
            if confirmed:
                await confirm()
            else:
                await cancel()
        else:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **nickname history** found for **{ctx.author.display_name}**"))   

async def setup(bot): 
   await bot.add_cog(namehistory(bot))