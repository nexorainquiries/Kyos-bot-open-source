import re
from datetime import datetime, timedelta
from logging import getLogger
from typing import List, Literal, Optional, Union, cast
from _db_initiator import db 
import kyos_core.utils as utils
import kyos_core.confirm as cop_is_gae
from discord import (
    CategoryChannel,
    Embed,
    ForumChannel,
    HTTPException,
    Message,
    RateLimited,
    StageChannel,
    TextChannel,
    VoiceChannel,
)
from discord.ext.commands import group, has_permissions, Cog
from discord.ext.tasks import loop
from humanfriendly import format_timespan

from helpers.context import Context

# Allowed channel types
ALLOWED_CHANNEL = Union[
    TextChannel, CategoryChannel, VoiceChannel, StageChannel, ForumChannel
]
NUMBER_PATTERN = r"\d{1,3}(?:,\d{3})*"

log = getLogger("evict/counter")

class plural:
    value: str | int | list
    markdown: str

    def __init__(self, value: str | int | list, md: str = ""):
        self.value = value
        self.markdown = md

    def __format__(self, format_spec: str) -> str:
        v = self.value
        if isinstance(v, str):
            v = (
                int(v.split(" ", 1)[-1])
                if v.startswith(("CREATE", "DELETE"))
                else int(v)
            )
        elif isinstance(v, list):
            v = len(v)
        singular, sep, plural = format_spec.partition("|")
        plural = plural or f"{singular}s"
        return (
            f"{self.markdown}{v:,}{self.markdown} {plural}"
            if abs(v) != 1
            else f"{self.markdown}{v:,}{self.markdown} {singular}"
        )

class stats(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.dbb = db.get_collection("counter")

    async def cog_load(self) -> None:
        self.update_statistics.start()
        return await super().cog_load()

    async def cog_unload(self) -> None:
        self.update_statistics.cancel()
        return await super().cog_unload()

    @loop(minutes=10)
    async def update_statistics(self) -> None:
        now = datetime.now()
        coll = self.dbb

        cutoff = now - timedelta(minutes=10)
        query = {
            "last_update": {"$lt": cutoff},
            "$or": [
                {"rate_limited_until": {"$exists": False}},
                {"rate_limited_until": {"$lt": now}},
            ],
        }
        records = await coll.find(query).to_list(length=None)

        to_delete: List[int] = []
        for rec in records:
            guild = self.bot.get_guild(rec["guild_id"])
            chan = guild and guild.get_channel(rec["channel_id"])
            if not chan:
                to_delete.append(rec["channel_id"])
                continue

            option = rec["option"]
            if option == "members":
                value = guild.member_count
            elif option == "users_only":
                value = sum(1 for m in guild.members if not m.bot)
            elif option == "bots_only":
                value = sum(1 for m in guild.members if m.bot)
            elif option == "pending_members":
                value = sum(1 for m in guild.members if getattr(m, "pending", False))
            elif option == "boosts":
                value = guild.premium_subscription_count
            elif option == "all_channels":
                value = len(guild.channels)
            elif option == "text_channels":
                value = len(guild.text_channels)
            elif option == "voice_channels":
                value = len(guild.voice_channels)
            elif option == "categories":
                value = len(guild.categories)
            elif option == "announcement_channels":
                value = len(guild.news_channels)
            else:
                continue
            if not re.search(NUMBER_PATTERN, chan.name):
                new_name = f"{chan.name} {value:,}"
            else:
                new_name = re.sub(NUMBER_PATTERN, f"{value:,}", chan.name)

            if chan.name == new_name:
                await coll.update_one(
                    {"channel_id": rec["channel_id"]},
                    {"$set": {"last_update": now}},
                )
                continue

            try:
                await chan.edit(name=new_name, reason=f"Updated {option} counter")
            except RateLimited as exc:
                retry = datetime.now() + timedelta(seconds=exc.retry_after)
                await coll.update_one(
                    {"channel_id": rec["channel_id"]},
                    {"$set": {"rate_limited_until": retry}},
                )
            except HTTPException:
                to_delete.append(rec["channel_id"])
            else:
                await coll.update_one(
                    {"channel_id": rec["channel_id"]},
                    {"$set": {"last_update": now}, "$unset": {"rate_limited_until": ""}},
                )

        if to_delete:
            await coll.delete_many({"channel_id": {"$in": to_delete}})

    @group(aliases=["counter", "stats"], invoke_without_command=True, help='```Syntax: statistics (subcommand)```', brief='subcommand')
    @has_permissions(manage_channels=True)
    @utils.server_premium()
    async def statistics(self, ctx: Context) -> Message:
        """
        Set channels to display server statistics.
        """
        return await ctx.send_help(ctx.command)

    @statistics.command(
        name="set",
        aliases=["add", "create"],
        brief='option, channel',
        help='```Syntax: statistics set (type) (channel)\nExample: statistics set members #general```',
    )
    @has_permissions(manage_channels=True)
    @utils.server_premium()
    async def statistics_set(
        self,
        ctx: Context,
        option: Literal[
            "members",
            "users_only",
            "bots_only",
            "pending_members",
            "all_channels",
            "text_channels",
            "voice_channels",
            "categories",
            "announcement_channels",
        ],
        *,
        channel: ALLOWED_CHANNEL,
    ) -> Message:
        guild_id = ctx.guild.id
        coll = self.dbb

        existing = await coll.find_one({"guild_id": guild_id, "option": option})
        if existing:
            old_chan = ctx.guild.get_channel(existing["channel_id"])
            if old_chan:
                return await utils.send_issue(
                    ctx,
                    f"Existing counter for **{option}** already in [`{old_chan}`]({old_chan.jump_url})!"
                )
            await coll.delete_one({"guild_id": guild_id, "option": option})

        # Compute initial count
        if option == "members":
            count = ctx.guild.member_count
        elif option == "users_only":
            count = sum(1 for m in ctx.guild.members if not m.bot)
        elif option == "bots_only":
            count = sum(1 for m in ctx.guild.members if m.bot)
        elif option == "pending_members":
            count = sum(1 for m in ctx.guild.members if getattr(m, "pending", False))
        elif option == "boosts":
            count = ctx.guild.premium_subscription_count
        elif option == "all_channels":
            count = len(ctx.guild.channels)
        elif option == "text_channels":
            count = len(ctx.guild.text_channels)
        elif option == "voice_channels":
            count = len(ctx.guild.voice_channels)
        elif option == "categories":
            count = len(ctx.guild.categories)
        elif option == "announcement_channels":
            count = len(ctx.guild.news_channels)
        else:
            count = 0

        new_name = f"{option.replace('_', ' ').title()}: {count:,}"

        try:
            await channel.edit(
                name=new_name,
                reason=f"Set as {option} counter by {ctx.author} ({ctx.author.id})",
            )
        except RateLimited as exc:
            return await utils.send_issue(
                ctx,
                f"Rate limited setting `{option}` on [`{channel}`]({channel.jump_url})!",
                f"Wait **{format_timespan(exc.retry_after)}** then try again.",
            )

        await coll.update_one(
            {"guild_id": guild_id, "channel_id": channel.id},
            {"$set": {
                "guild_id": guild_id,
                "channel_id": channel.id,
                "option": option,
                "last_update": datetime.now()
            }},
            upsert=True,
        )
        return await utils.send_blurple(
            ctx,
            f"Added **{option}** counter to [`{channel}`]({channel.jump_url})"
        )

    @statistics.command(
        name="remove",
        aliases=["delete", "del", "rm"],
        example="#channel",
        brief='channel',
        help='```Syntax: statistics remove (channel)\nExample: statistics remove #general```',
    )
    @utils.server_premium()
    @has_permissions(manage_channels=True)
    async def statistics_remove(
        self,
        ctx: Context,
        *,
        channel: ALLOWED_CHANNEL,
    ) -> Message:
        result = await self.dbb.delete_one(
            {"guild_id": ctx.guild.id, "channel_id": channel.id}
        )
        if result.deleted_count == 0:
            return await utils.send_issue(
                ctx,
                f"`{channel}` is not displaying any statistics"
            )
        return await utils.send_blurple(
            ctx,
            f"Removed all **counters** on [`{channel}`]({channel.jump_url})"
        )


    
    @statistics.command(
    name="clear",
    aliases=["clean", "reset"],
    help='```Syntax: statistics clear```',
    brief='none'
    )
    @has_permissions(manage_channels=True)
    async def statistics_clear(self, ctx: Context) -> Message:
        """
        Remove all channels from displaying server statistics,
        but only after the user confirms via buttons.
        """
        prompt_msg = await ctx.send("⚠️ Are you sure you want to remove **all** counters?")
        confirmed = await cop_is_gae.confirm(self, ctx, prompt_msg)
        if confirmed is None:
            return await utils.send_issue(ctx, "Confirmation timed out.")
        if not confirmed:
            return await utils.send_issue(ctx, "Operation cancelled.")

        result = await self.dbb.delete_many({"guild_id": ctx.guild.id})
        
        if result.deleted_count == 0:
            return await utils.send_issue(ctx, "No counter channels exist for this server!")

        return await utils.send_blurple(
            ctx,
            f"Removed **{result.deleted_count}** counter(s)"
        )


    @statistics.command(
        name="list",
        aliases=["ls"],
        help='```Syntax: statistics list```',
        brief='none',
    )
    @has_permissions(manage_channels=True)
    async def statistics_list(self, ctx: Context) -> Message:
        cursor = self.dbb.find({"guild_id": ctx.guild.id})
        entries: List[str] = []
        async for rec in cursor:
            chan = ctx.guild.get_channel(rec["channel_id"])
            if chan:
                entries.append(
                    f"[{chan}]({chan.jump_url}) for **{rec['option'].replace('_',' ').title()}**"
                )
        if not entries:
            return await utils.send_issue(ctx, "No counter channels exist for this server!")
        embed = Embed(
            title="Counter Channels",
            description="\n".join(entries),
        )
        return await ctx.paginate(embed)

async def setup(bot):
    await bot.add_cog(stats(bot))
