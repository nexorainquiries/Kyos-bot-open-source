import discord
from discord.ext import commands
from kyos import bot
import os
from helpers.context import Context
import pytz
import asyncio
from _db_initiator import db
import kyos_core.utils as utils
from discord.ext.commands import CooldownMapping

class reactionroles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cooldown = CooldownMapping.from_cooldown(2, 6, commands.BucketType.user)
        self.reaction_roles_db = db['reaction_roles']
        
    def is_rate_limited(self, user_id):
        class MockMessage:
            def __init__(self, user_id):
                self.author = type('Author', (object,), {'id': user_id})

        bucket = self.cooldown.get_bucket(MockMessage(user_id))
        retry_after = bucket.update_rate_limit()
        if retry_after:
            return retry_after
        return None

    @commands.command(name="crr", hidden=True)
    @commands.is_owner()
    async def cleanup_reaction_roles(self, ctx):
        await ctx.send("🧹 Starting cleanup...")

        entries = list(reaction_roles_collection.find())
        removed = 0

        for entry in entries:
            guild_id = int(entry["guild_id"])
            channel_id = entry.get("channel_id")
            message_id = int(entry["message_id"])

            guild = self.bot.get_guild(guild_id)
            if not guild or not channel_id:
                await reaction_roles_collection.delete_one({"_id": entry["_id"]})
                removed += 1
                continue

            channel = guild.get_channel(int(channel_id))
            if not isinstance(channel, discord.TextChannel):
                await reaction_roles_collection.delete_one({"_id": entry["_id"]})
                removed += 1
                continue

            try:
                await channel.fetch_message(message_id)
            except (discord.NotFound, discord.Forbidden):
                await reaction_roles_collection.delete_one({"_id": entry["_id"]})
                removed += 1

        await ctx.send(f"<:check:1340315223055269909> Completed - concluded with **{removed}** entry removals!")


    @commands.group(invoke_without_subcommand=True,description='Manage reaction roles', brief='subcommand',aliases=['rr', 'reactionrole', 'reactionroles'])
    @commands.guild_only()
    @commands.cooldown(2, 7, commands.BucketType.user)
    async def reaction(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
    
    @reaction.command(name='add', aliases=['new'], description='Add a reaction role to a message', brief='message id, role, emoji', help='```Syntax: reactionrole add (message) (role) (emoji)```', usage='manage roles, add reactions')
    @utils.guild_perms(manage_roles=True, manage_messages=True)
    @commands.bot_has_permissions(manage_roles=True, add_reactions=True)
    @utils.check_voted()
    async def reaction_slash_cmd_add(self, ctx: commands.Context, message_id, role: discord.Role, emoji: str):
        if role.position >= ctx.author.top_role.position and ctx.author != ctx.guild.owner:
            raise commands.errors.MissingPermissions(['role is above your top role or equal to your top role']) 
        
        try:
            message__id = int(message_id)
            msg = await ctx.channel.fetch_message(message__id)
        except discord.HTTPException or msg is None or not msg:
            return await utils.send_issue(ctx, f"Invalid **message ID** - `{message_id}`")
        
        if await utils.an_dangerous_role(role):
            return await utils.send_issue(ctx, f"**Dangerous roles** cannot be assigned to reaction roles")
        
        check = await self.reaction_roles_db.find_one({ "guild_id": ctx.guild.id, "message_id": message_id, "role": role.id, "emoji": emoji})
        if check:
            return await utils.send_error(ctx, f"That **reaction role** already exists")
        else:
            try:
                await self.reaction_roles_db.insert_one({
                    "guild_id": ctx.guild.id,
                    "message_id": str(message__id),
                    "message_url": msg.jump_url,
                    "role": role.id,
                    "emoji": emoji
                })
                await msg.add_reaction(emoji)
                return await utils.send_blurple(ctx, f"Added **reaction role** {emoji} to [`{message_id}`]({msg.jump_url}) with {role.mention}")
            except discord.HTTPException:
                raise commands.errors.CommandInvokeError(f"Error executing this command's operations, check my permissions. If this continues, contact the developers [here](https://discord.gg/h3sUxstPJW)")
    
    @reaction.command(name='remove', description='Remove the reactions from a message.',  brief='message id', usage='manage roles, manage messages')
    @utils.guild_perms(manage_roles=True, manage_messages=True)
    @utils.guild_perms(manage_messages=True, add_reactions=True, manage_guild=True)
    async def reaction_remove(self, ctx, message_id: str):
        try:
            message__id = int(message_id)
            msg = await ctx.channel.fetch_message(message__id)
        except discord.HTTPException or msg is None or not msg:
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Error fetching message with ID `{message_id}`, ensure it's a valid message. If it is, use this command in the channel the message is in.", color=discord.Color.brand_red()))
        
        checker_db = await self.reaction_roles_db.find_one({ "guild_id": ctx.guild.id})
        if not checker_db:
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: No **reaction role** records found ", color=discord.Color.brand_red()))
        
        if checker_db and msg.reactions is None:
            await self.reaction_roles_db.delete_many({"guild_id": ctx.guild.id, "message_id": str(msg.id)})
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: No reactions found on message ID `{message__id}`, removing database entries for it...", color=discord.Color.brand_red()))
        elif checker_db and msg.reactions is not None:
            try:
               await msg.clear_reactions()
               await self.reaction_roles_db.delete_many({"guild_id": ctx.guild.id, "message_id": str(msg.id)})
               return await utils.send_blurple(ctx, f"Cleared **reactions** for `{message__id}`")
            except discord.HTTPException:
                raise commands.errors.CommandInvokeError(f"Error executing this command's operations, check my permissions. If this continues, contact the developers [here](https://discord.gg/h3sUxstPJW)")
            
    @reaction.command(name='clear', description='Remove all reaction roles in the server', usage='manage server', brief='None', help='```Syntax: rr clear```')
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 20, commands.BucketType.member)
    async def rrclear(self, ctx: commands.Context):
        await self.reaction_roles_db.delete_many({"guild_id": ctx.guild.id})
        return await utils.send_blurple(ctx, f"Cleared **reactions** for this server")
    
    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.member is None or payload.member.bot:
            return
        
        user_id = payload.user_id
        retry_after = self.is_rate_limited(user_id)
        if retry_after:
            await asyncio.sleep(2)
        try:
            data = await self.reaction_roles_db.find_one({"guild_id": payload.member.guild.id, "message_id": str(payload.message_id), "emoji": str(payload.emoji)})
            if data:
                guild = self.bot.get_guild(payload.guild_id)
                role = guild.get_role(data["role"])
                if role.permissions.ban_members or role.permissions.kick_members or role.permissions.administrator or role.permissions.manage_channels or role.permissions.manage_webhooks or role.permissions.manage_guild or role.permissions.moderate_members:
                    return
                await payload.member.add_roles(role, reason="reaction roles: added role")
            else:
                return
        except: pass; return

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):  
        try:
            guild = self.bot.get_guild(payload.guild_id)
        except:
            return
        
        user_id = payload.user_id
        retry_after = self.is_rate_limited(user_id)
        if retry_after:
            await asyncio.sleep(2)
        
        try:
            data = await self.reaction_roles_db.find_one({"guild_id": guild.id, "message_id": str(payload.message_id), "emoji": str(payload.emoji)})
            if data:
                role_id_ting = data.get("role")
                role = guild.get_role(role_id_ting)
                member = guild.get_member(payload.user_id)
                if member.bot:
                    return
                if role and member:
                    await member.remove_roles(role, reason="reaction roles: removed role")
            else:
                return
        except: pass; return
        
    @reaction.command(name='list', description='List all reaction roles in the server', usage='manage server', brief='None', help='```Syntax: rr list```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 20, commands.BucketType.member)
    async def rrlist(self, ctx: Context):
        records = await self.reaction_roles_db.find({"guild_id": ctx.guild.id}).to_list(length=None)
        if not records:
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: No **reaction role** records found", color=discord.Color.dark_gray()))
        
        embed = discord.Embed(title=f"Reaction Roles", color=discord.Color.dark_gray())
        ls = [f"{record.get("emoji")} - [{record.get("message_id")}]({record.get("message_url", "https://discord.gg/h3sUxstPJW")}) - {ctx.guild.get_role(record.get("role")).mention}" for record in records]
        if len(ls) == 0:
            return await utils.send_issue(ctx, f"No **reaction roles** found")
        embed.description = "\n".join(ls)
        return await ctx.paginate(embed)

async def setup(bot):
    await bot.add_cog(reactionroles(bot))