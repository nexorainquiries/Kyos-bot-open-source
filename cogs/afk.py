import typing
import discord
from discord.ext import commands, tasks
import humanize
import time
from helpers.utilities.handler import ensure_future
from _db_initiator import db
from kyos_core import utils as utils

errorcol = 0xA90F25
success = discord.Colour.blue()

class afk(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.afk = {}
        self.db = db 



    @commands.Cog.listener()
    async def on_message(self, message):
        if (ctx := await self.bot.get_context(message)) and ctx.command:
            return
        
        if not message.author.bot:
            guild_id = message.guild.id
            user_id = message.author.id
            if guild_id in self.afk and user_id in self.afk[guild_id]:
                afk = self.afk[guild_id].pop(user_id, None)
                if afk:
                    time_afk = afk['time']
                    time_elapsed = int(time.time()) - time_afk
                    been_afk_for = humanize.precisedelta(time_elapsed)
                    embed = discord.Embed(description=f"<a:wave:926523917382852638> {message.author.mention} Welcome back! You were **AFK** for: **{been_afk_for}**", color=discord.Color.dark_gray())

                    await ensure_future(message.reply(embed=embed))

            if message.mentions:
                for user_mention in message.mentions:
                    if guild_id in self.afk and user_mention.id in self.afk[guild_id]:
                        user_afk = self.afk[guild_id][user_mention.id]
                        reason = user_afk['reason']
                        time_afk = user_afk['time']
                        time_elapsed = int(time.time()) - time_afk
                        been_afk_for = humanize.naturaltime(time_elapsed)
                        embed = discord.Embed(description=f"💤 {message.author.mention}: {user_mention} is currently **AFK:** {reason} - **{been_afk_for}**", color=discord.Color.dark_gray())
                        await ensure_future(message.reply(embed=embed, delete_after=20.0))
                        

    @commands.group(
        name="thread",
        aliases=("forum", "t", "thrd"),
        brief="subcommand",
        usage='manage_threads',
        help="```Syntax: thread (subcommand)\nExample: thread lock```",
        invoke_without_command=True
    )
    @commands.bot_has_permissions(manage_threads=True)
    @utils.guild_perms(manage_threads=True)
    async def thread(self, ctx: commands.Context):
        """Commands to manage threads"""
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
        
    
    @thread.command(
        name="lock",
        brief="thread, reason",
        help="```Syntax: thread lock (thread) (reason)```",
        usage='manage_threads'
    )
    @commands.bot_has_permissions(manage_threads=True)
    @utils.guild_perms(manage_threads=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def thread_lock(self, ctx: commands.Context, thread: typing.Optional[discord.Thread] = None, *, reason: str = "No reason provided"):
        """Lock a thread"""
        
        if thread is None:
            thread = ctx.channel
            if not isinstance(thread, discord.Thread):
                return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
                
        if thread.locked is True:
            return await utils.send_blurple(ctx, "That thread channel **is already** locked.")
            
        if len(reason) > 64:
            return await utils.send_blurple(ctx, "Please provide a **valid** reason under 64 characters.")
            
        await thread.edit(
            locked=True,
            reason=f"mod: {ctx.author.display_name} // {reason}"
        )
        return await utils.send_blurple(ctx, f"Successfully **locked** {thread.mention}")
    
    
    @thread.command(
        name="unlock",
        brief="thread, reason",
        help="```Syntax: thread unlock (thread) (reason)```",
        usage='manage_threads'
    )
    @commands.bot_has_permissions(manage_threads=True)
    @utils.guild_perms(manage_threads=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def thread_unlock(self, ctx: commands.Context, thread: typing.Optional[discord.Thread] = None, *, reason: str = "No reason provided"):
        """Unlock a thread"""
        
        if thread is None:
            thread = ctx.channel
            if not isinstance(thread, discord.Thread):
                return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
                
        if thread.locked is False:
            return await utils.send_blurple(ctx, "That thread channel **is not** locked.")
            
        if len(reason) > 64:
            return await utils.send_blurple(ctx, "Please provide a **valid** reason under 64 characters.")
            
        await thread.edit(
            locked=False,
            reason=f"mod: {ctx.author.display_name} // {reason}"
        )
        return await utils.send_blurple(ctx, f"Successfully **unlocked** {thread.mention}")
        
        
    @thread.command(
        name="archive",
        brief="thread, reason",
        help="```Syntax: thread archive (thread) (reason)```",
        usage='manage_threads'
    )
    @commands.bot_has_permissions(manage_threads=True)
    @utils.guild_perms(manage_threads=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def thread_archive(self, ctx: commands.Context, thread: typing.Optional[discord.Thread] = None, *, reason: str = "No reason provided"):
        """Archive a thread"""
        
        if thread is None:
            thread = ctx.channel
            if not isinstance(thread, discord.Thread):
                return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
                
        if thread.archived is True:
            return await utils.send_blurple(ctx, "That thread channel **is already** archived.")
            
        if len(reason) > 64:
            return await utils.send_blurple(ctx, "Please provide a **valid** reason under 64 characters.")
            
        await thread.edit(
            archived=True,
            reason=f"mod: {ctx.author.display_name} // {reason}"
        )
        return await utils.send_blurple(ctx, f"Successfully **archived** {thread.mention}")
    
    
    @thread.command(
        name="unarchive",
        brief="thread, reason",
        help="```Syntax: thread unarchive (thread) (reason)```",
        usage='manage_threads'
    )
    @commands.bot_has_permissions(manage_threads=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    @utils.guild_perms(manage_threads=True)
    async def thread_unarchive(self, ctx: commands.Context, thread: typing.Optional[discord.Thread] = None, *, reason: str = "No reason provided"):
        """Unarchive a thread"""
        
        if thread is None:
            thread = ctx.channel
            if not isinstance(thread, discord.Thread):
                return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
                
        if thread.archived is False:
            return await utils.send_blurple(ctx, "That thread channel **is not** archived.")
            
        if len(reason) > 64:
            return await utils.send_blurple(ctx, "Please provide a **valid** reason under 64 characters.")
            
        await thread.edit(
            archived=False,
            reason=f"mod: {ctx.author.display_name} // {reason}"
        )
        return await utils.send_blurple(ctx, f"Successfully **unarchived** {thread.mention}")
    
    
    @thread.command(
        name="pin",
        brief="thread",
        help="```Syntax: thread pin (thread)```",
        usage='manage_threads'
    )
    @commands.bot_has_permissions(manage_threads=True)
    @utils.guild_perms(manage_threads=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def thread_pin(self, ctx: commands.Context, thread: typing.Optional[discord.Thread] = None):
        """Pin a thread"""
        
        if thread is None:
            thread = ctx.channel
            if not isinstance(thread, discord.Thread):
                return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
                
            
        await thread.edit(pinned=True)
        return await utils.send_blurple(ctx, f"Successfully **pinned** {thread.mention}")
    
    
    @thread.command(
        name="unpin",
        brief="thread",
        help="```Syntax: thread unpin (thread)```",
        usage='manage_threads'
    )
    @commands.bot_has_permissions(manage_threads=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    @utils.guild_perms(manage_threads=True)
    async def thread_unpin(self, ctx: commands.Context, thread: typing.Optional[discord.Thread] = None):
        """Unpin a thread"""
        
        if thread is None:
            thread = ctx.channel
            if not isinstance(thread, discord.Thread):
                return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
            
        await thread.edit(pinned=False)
        return await utils.send_blurple(ctx, f"Successfully **unpinned** {thread.mention}")

    @commands.hybrid_command(
        name='afk',
        aliases=['busy'],
        description='Set yourself an AFK status!'
    )
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def afk_kyos(self, ctx, *, reason: str = "AFK"):
        if not ctx.me.guild_permissions.embed_links:
            return
        guild_id = ctx.guild.id
        user_id = ctx.author.id
        embed = discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: You are now **AFK** with the reason: **{reason}**", color=discord.Color.green())
        await ctx.send(embed=embed)
        if guild_id not in self.afk:
            self.afk[guild_id] = {}
        self.afk[guild_id][user_id] = {"reason": str(reason), "time": int(time.time())}



async def setup(bot):
    await bot.add_cog(afk(bot))
