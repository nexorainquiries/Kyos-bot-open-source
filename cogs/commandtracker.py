import discord
from discord.ext import commands, tasks
from datetime import datetime, timedelta
from _db_initiator import db
import logging

logger = logging.getLogger('command_tracker')
logger.setLevel(logging.INFO)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)


class CommandTracker(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cmdDB = db['globalCommands']

    def _should_skip(self, command_name: str) -> bool:
        skip_cmds = {
            'topcommands', 'disablecommand', 'enablecommand', 'dev',
            'jsk', 'botinfo', 'insfd', 'fw', 'fw2', 'kyos', 'devsync',
        }
        return (command_name in skip_cmds)

    @commands.Cog.listener()
    async def on_command_completion(self, ctx: commands.Context):
        # If the command is owner‐only, skip logging entirely:
        if ctx.command is None:
            return

        # If command is in our “skip” list, do nothing
        if self._should_skip(ctx.command.name):
            return

        # If the command requires is_owner(), skip logging
        if getattr(ctx.command, "checks", None) is not None:
            # we can also explicitly check context: 
            # but the simplest approach is to skip owner‐only commands above
            pass

        command_name = ctx.command.qualified_name  # e.g. "ping" or "mod.kick"
        guild = ctx.guild.name if ctx.guild else "DM"
        guild_id = ctx.guild.id if ctx.guild else None
        user = f"{ctx.author} ({ctx.author.id})"
        content = ctx.message.content

        # Log to console (optional)
        logger.info(f"🏷️ {command_name} - Server: {guild} ({guild_id}) - User: {user} - Content: \"{content}\"")

        # Current UTC timestamp
        now = datetime.now()

        # Atomically: increment "uses" and push this timestamp into "timestamps" array
        await self.cmdDB.update_one(
            {"command": command_name},
            {
                "$inc": {"uses": 1},
                "$push": {"timestamps": now}
            },
            upsert=True
        )

    # --------------------------------------
    # 2) The `analytics` command group (owner‐only)
    # --------------------------------------
    @commands.group(
        name='canalytics',
        invoke_without_command=True,
        hidden=True,
        description="Owner-only: View command usage stats (all time, last 7 days, last 14 days)."
    )
    @commands.is_owner()
    async def analytics(self, ctx: commands.Context):
        """
        Without subcommand, show a brief help.
        """
        help_text = (
            "`analytics all` - show all-time usage\n"
            "`analytics week` - show usage in last 7 days\n"
            "`analytics fortnight` - show usage in last 14 days\n"
        )
        embed = discord.Embed(
            title="Command Analytics Help",
            description=help_text,
            color=discord.Color.dark_gray()
        )
        await ctx.send(embed=embed)

    # ----------------------------
    # 2.a) all-time 
    # ----------------------------
    @analytics.command(name='all')
    @commands.is_owner()
    async def analytics_all(self, ctx: commands.Context):
        """
        Show each tracked command and its total uses.
        """
        docs = self.cmdDB.find({}).sort("uses", -1)
        entries = await docs.to_list(length=None)

        # Build lines like "❯ ping : 1,234 uses"
        lines = []
        for doc in entries:
            cmd = doc['command']
            total = doc.get('uses', 0)
            lines.append(f"❯ **{cmd}** : `{total:,}` uses")

        if not lines:
            description = "No commands have been tracked yet."
        else:
            description = "\n".join(lines)

        embed = discord.Embed(
            title="📊 Command Usage — All Time",
            description=description,
            color=discord.Color.dark_gray(),
            timestamp=ctx.message.created_at
        )
        embed.set_footer(text=f"Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.paginate(embed)

    # ----------------------------
    # 2.b) last 7 days analytics
    # ----------------------------
    @analytics.command(name='week')
    @commands.is_owner()
    async def analytics_week(self, ctx: commands.Context):
        """
        Show each tracked command and its uses in the last 7 days.
        """
        cutoff = datetime.utcnow() - timedelta(days=7)
        docs = self.cmdDB.find({})

        entries = []
        async for doc in docs:
            cmd = doc['command']
            timestamps = doc.get('timestamps', [])
            # Count how many timestamps >= cutoff
            count_7 = sum(1 for ts in timestamps if ts >= cutoff)
            if count_7 > 0:
                entries.append((cmd, count_7))

        # Sort descending by count
        entries.sort(key=lambda x: x[1], reverse=True)

        lines = [f"❯ **{cmd}** : `{count:,}` uses (last 7d)" for cmd, count in entries]
        if not lines:
            description = "No command usage in the past 7 days."
        else:
            description = "\n".join(lines)

        embed = discord.Embed(
            title="📅 Command Usage — Last 7 Days",
            description=description,
            color=discord.Color.dark_gray(),
            timestamp=ctx.message.created_at
        )
        embed.set_footer(text=f"Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.paginate(embed)

    # ----------------------------
    # 2.c) last 14 days analytics
    # ----------------------------
    @analytics.command(name='fortnight')
    @commands.is_owner()
    async def analytics_fortnight(self, ctx: commands.Context):
        """
        Show each tracked command and its uses in the last 14 days.
        """
        cutoff = datetime.utcnow() - timedelta(days=14)
        docs = self.cmdDB.find({})

        entries = []
        async for doc in docs:
            cmd = doc['command']
            timestamps = doc.get('timestamps', [])
            # Count how many timestamps >= cutoff
            count_14 = sum(1 for ts in timestamps if ts >= cutoff)
            if count_14 > 0:
                entries.append((cmd, count_14))

        # Sort descending by count
        entries.sort(key=lambda x: x[1], reverse=True)

        lines = [f"❯ **{cmd}** : `{count:,}` uses (last 14d)" for cmd, count in entries]
        if not lines:
            description = "No command usage in the past 14 days."
        else:
            description = "\n".join(lines)

        embed = discord.Embed(
            title="📅 Command Usage — Last 14 Days",
            description=description,
            color=discord.Color.dark_gray(),
            timestamp=ctx.message.created_at
        )
        embed.set_footer(text=f"Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.paginate(embed)

    @analytics.command(name='command')
    @commands.is_owner()
    async def analytics_command(self, ctx: commands.Context, *, command_name: str):
        """
        Show the total uses for a single specified command.
        """
        doc = await self.cmdDB.find_one({"command": command_name})
        if doc:
            total_uses = doc.get('uses', 0)
            description = f"❯ **{command_name}** has been used `{total_uses:,}` time{'s' if total_uses != 1 else ''}."
        else:
            description = f"No tracking data found for command **{command_name}**."

        embed = discord.Embed(
            title=f"🔍 Usage for `{command_name}`",
            description=description,
            color=discord.Color.dark_gray(),
            timestamp=ctx.message.created_at
        )
        embed.set_footer(text=f"Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(CommandTracker(bot))
