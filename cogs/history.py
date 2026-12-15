import discord
import asyncio
import datetime
import os
import kyos_core.confirm as cop_is_gae
import http
from http import client
from discord import app_commands, guild
from discord import AppCommandOptionType, app_commands
from discord.ext import commands, tasks
import typing
from helpers.context import Context
import difflib
from datetime import timedelta
import re
import uuid
import pymongo
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from kyos import bot
import pytz
from funcs import mod_log_chan
from helpers.ctxpaginator import Paginator
from _db_initiator import db
import kyos_core.utils as utils

class history(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.log_cache = bot.log_caching
        self.userhistory_db = db['userhistory']

    @commands.group(
        aliases=['uhistory', 'userhistory', 'moderationhistory', 'actionhistory'],
        description="View/edit a user's past moderation cases.",
        brief='user',
        help="```Syntax: history (member)\nExample: history @kapo_```",
        usage='manage_guild',
        invoke_without_command=True
    )
    @commands.guild_only()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(3, 15, commands.BucketType.member)
    async def history(self, ctx: Context, user: discord.User, type: str = None) -> None:
        types = ['ban', 'jailed', 'kick', 'mute', 'unmute', 'timeout', 'untimeout', 'warn']
        if type and type not in types:
            return await utils.send_error(ctx, f"punishment **type** must be in: **{','.join(types)}**")
        if ctx.invoked_subcommand is None and user is not None:
            try:
                results = []
                if user and not type:
                    results = self.userhistory_db.find({"guild_id": ctx.guild.id, "user_id": user.id})
                elif user and type:
                    results = self.userhistory_db.find({"guild_id": ctx.guild.id, "user_id": user.id, "action": type})

                if not results:
                    return await utils.send_error(ctx, f"No moderation cases found for **{user.name if user else 'everyone'}**")

                content = discord.Embed(
                    title=f"{user.name if user else ctx.guild.name}'s moderation history",
                    color=discord.Color.dark_gray()
                )
                content.set_author(
                    name=ctx.author.display_name,
                    icon_url=ctx.author.avatar.url if ctx.author.avatar else None
                )
                rows = []
                for result in await results.to_list(length=300):
                    time = result.get("time", "Unknown")
                    mod_id = result.get("mod", "Unknown")
                    reason = result.get("reason", "Unknown")
                    action = result.get("action", "Unknown")
                    case_id = result.get("case_id", "N/A")

                    mod = self.bot.get_user(mod_id)
                    mod_name = mod.display_name if mod else f"Unknown (ID: {mod_id})"

                    rows.append(
                        f"**Case: {case_id} | {action}**\n"
                        f"**Date:** {time}\n"
                        f"**Moderator:** {mod.name if mod else mod_name} (`{mod_id}`)\n"
                        f"**Reason:** {reason}\n"
                    )

                if not rows:
                    return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No moderation case history found for **{user.name if user else 'everyone'}**", color=discord.Color.dark_gray()))
                rows.reverse()
                content.timestamp = ctx.message.created_at

                content.description = "\n".join(rows)
                await ctx.paginate(content, 20, 0, False, of_text='punishments')

            except Exception as e:
                print(e)
                await utils.send_issue(ctx, "An **error** occurred whilst fetching the moderation history...")
        else:
            return await utils.send_command_help( ctx, ctx.command.name)

    @history.command(name='clear', description='Clears a users moderation case history.', aliases=['clmodhistory', 'modcaseclear', 'caseclear'], usage='manage_guild', brief='user (none if all)', help="```Example: history clear @kapo_```",)
    @utils.guild_perms(manage_guild=True)
    @commands.guild_only()
    @commands.cooldown(1, 15, commands.BucketType.member)
    async def clear(self, ctx, user: discord.User = None):
        try:
            if user and (user == ctx.author or user == ctx.guild.owner):
                return await utils.send_issue(ctx, f"You can't clear **your own** or the **server owners** mod history.")
            elif user is not None:
                cases_count = await self.userhistory_db.count_documents({"guild_id": ctx.guild.id, "user_id": user.id})
                msg = await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Are you sure you'd like to **clear** `{cases_count}` moderation cases for {user.mention}?", color=discord.Color.dark_gray()))

                async def confirm():
                    await self.userhistory_db.delete_many({"guild_id": ctx.guild.id, "user_id": user.id})
                    await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Successfully** cleared `{cases_count}` moderation cases for {user.mention}", color=discord.Color.green()))

                async def cancel():
                    await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Cancelled** the moderation case clear for {user.mention}", color=discord.Color.dark_gray()))

                confirmed = await cop_is_gae.confirm(self, ctx, msg)
                if confirmed:
                    await confirm()
                else:
                    await cancel()
            else:
                if ctx.author.id != ctx.guild.owner_id:
                    return await utils.send_error(ctx, message=f"Only the **server owner** can clear a server's moderation history.")
                cases_count = await self.userhistory_db.count_documents({"guild_id": ctx.guild.id})
                msg = await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Are you sure you'd like to **clear** `{cases_count}` across the **whole server**?", color=discord.Color.dark_gray()))

                async def confirm():
                    await self.userhistory_db.delete_many({"guild_id": ctx.guild.id})
                    await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Successfully** cleared `{cases_count}` moderation cases for **{ctx.guild.name}**", color=discord.Color.green()))

                async def cancel():
                    await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Cancelled** the moderation case clear for **{ctx.guild.name}**", color=discord.Color.dark_gray()))

                confirmed = await cop_is_gae.confirm(self, ctx, msg)
                if confirmed:
                    await confirm()
                else:
                    await cancel()
        except Exception as e:
            print(e)
            
    @history.command(
        name='reason', 
        description='Edit a mod case reason.', 
        aliases=['reasoning', 'reas', 'res'], 
        usage='manage_guild', 
        brief='case id, reason', 
        help="```Example: history reason 00d0000 trolling members```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.guild_only()
    @commands.cooldown(3, 15, commands.BucketType.member)
    async def reason(self, ctx: Context, caseid, *, reason: str):
        check = await self.userhistory_db.find_one({"guild_id": ctx.guild.id, "case_id": f"#{caseid}"})

        if check is None:
            return await utils.send_error(ctx, message=f"No **case** found with ID `{caseid}`.")
        
        message_id = check.get("message")
    
        if not message_id:
            await ctx.send("no msg")
            return 
        
        try:
            finderr = self.log_cache.get(ctx.guild.id)
            if not finderr:
                await ctx.send("no msg #2")
                pass
            
            if channel := self.bot.get_channel(finderr.get('modlogs')): 
                try:
                    msg = await channel.fetch_message(message_id)
                    if not msg:
                        await ctx.send("no msg")
                    if msg and msg.embeds:
    
                        embed = msg.embeds[0]
                        field = embed.fields[0]
                        embed.set_field_at(0, name=field.name, value=(field.value.replace(f"**Reason:** {check.get('reason')}", f"**Reason:** {reason} *(updated by {ctx.author.display_name})*")))
                        await msg.edit(embed=embed)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    await ctx.send("issue")
                    pass
                    
        except Exception as e:
            pass
        
        await self.userhistory_db.update_one(
            {"guild_id": ctx.guild.id, "case_id": f"#{caseid}"},
            {"$set": {"reason": reason}}
        )
        await ctx.message.add_reaction("✅")

        
        

            
    @history.command(name='remove', aliases=['casedel', 'delcase', 'clearcase', 'remcase', 'caseremove'], usage='manage_guild', brief='case id', help="```Example: history remove 00d0000```")
    @utils.guild_perms(manage_guild=True)
    @commands.guild_only()
    @commands.cooldown(3, 15, commands.BucketType.member)
    async def remove(self, ctx, caseid):
        check = await self.userhistory_db.find_one({"guild_id": ctx.guild.id, "case_id": f"#{caseid}"})
        if check is None:
            return await utils.send_error(ctx, message=f"No **case** found with ID `{caseid}`.")
        else:
            await self.userhistory_db.delete_one({"guild_id": ctx.guild.id, "case_id": f"#{caseid}"})
            await ctx.message.add_reaction("✅")
            
async def setup(bot):
    await bot.add_cog(history(bot))
