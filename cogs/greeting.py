import discord
import textwrap
import asyncio
from discord.ext import commands, tasks
from _db_initiator import db
import typing
import io
import yarl
from discord.ext.commands import BucketType
import kyos_core.utils as utils
import aiohttp
from datetime import datetime
import pytz

def get_parts(params: str) -> typing.List[str]:
    params = params.replace("{embed}", "")
    return [p[1:][:-1] for p in params.split("$v")]

async def to_object(params: str) -> dict:
    x: dict = {}
    fields = []
    content = None
    timestamp = None
    files = []
    view = discord.ui.View()

    for part in get_parts(params):
        if part.startswith("content:"):
            content = part[len("content:"):]

        elif part.startswith("message:"):
            # Allow {message: …} to mean the same as {content: …}
            content = part[len("message:"):]

        elif part.startswith("url:"):
            x["url"] = part[len("url:"):]

        elif part.startswith("title:"):
            x["title"] = part[len("title:"):]

        elif part.startswith("description:"):
            x["description"] = part[len("description:"):]

        elif part.startswith("color:"):
            try:
                x["color"] = int(part[len("color:"):].replace(" ", "").replace("#", ""), 16)
            except:
                x["color"] = 0x2F3136

        elif part.startswith("thumbnail:"):
            x["thumbnail"] = {"url": part[len("thumbnail:"):].replace(" ", "")}

        elif part.startswith("attach:"):
            url = part[len("attach:"):].replace(" ", "")
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    data = await resp.read()
            filename = yarl.URL(url).name
            files.append(discord.File(io.BytesIO(data), filename))

        elif part.startswith("author:"):
            z = part[len("author:"):].split(" && ")
            name = z[0] or None
            author_dict: dict = {"name": name}
            for p in z[1:]:
                if p.startswith("icon:"):
                    author_dict["icon_url"] = p[len("icon:"):].replace(" ", "")
                elif p.startswith("url:"):
                    author_dict["url"] = p[len("url:"):].replace(" ", "")
            x["author"] = author_dict

        elif part.startswith("field:"):
            z = part[len("field:"):].split(" && ")
            name = z[0] or None
            value = None
            inline = True
            for p in z[1:]:
                if p.startswith("value:"):
                    value = p[len("value:"):]
                elif p.startswith("inline:"):
                    inline_flag = p[len("inline:"):].replace(" ", "")
                    inline = inline_flag.lower() == "true"
            fields.append({"name": name, "value": value, "inline": inline})

        elif part.startswith("footer:"):
            z = part[len("footer:"):].split(" && ")
            text = z[0] or None
            footer_dict = {"text": text}
            for p in z[1:]:
                if p.startswith("icon:"):
                    footer_dict["icon_url"] = p[len("icon:"):].replace(" ", "")
            x["footer"] = footer_dict

        elif part.startswith("label:"):
            z = part[len("label:"):].split(" && ")
            label = z[0] or "no label"
            url = None
            for p in z[1:]:
                if p.startswith("link:"):
                    url = p[len("link:"):].replace(" ", "")
            view.add_item(discord.ui.Button(style=discord.ButtonStyle.link, label=label, url=url))

        elif part.startswith("image:"):
            url = part[len("image:"):].replace(" ", "")
            x["image"] = {"url": url}

        elif part.startswith("timestamp:"):
            flag = part[len("timestamp:"):].replace(" ", "")
            if flag.lower() == "true":
                timestamp = True

    embed = None
    if x:
        x["fields"] = fields
        embed = discord.Embed.from_dict(x)

    if not ("{" in params or "}" in params):
        content = params

    if timestamp and embed:
        embed.timestamp = datetime.now(pytz.timezone("America/New_York"))

    return {"content": content, "embed": embed, "files": files, "view": view}

def ordinal(num: int) -> str:
    """Convert from number to ordinal (10 → 10th)"""
    num_str = str(num).lstrip("0") or "0"
    if num_str in ("11", "12", "13"):
        return num_str + "th"
    if num_str.endswith("1"):
        return num_str + "st"
    if num_str.endswith("2"):
        return num_str + "nd"
    if num_str.endswith("3"):
        return num_str + "rd"
    return num_str + "th"

class greeting(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # In‐memory cache of greeting settings per guild: { guild_id: { "message": str, "channel_id": int or None } }
        self.settings: dict[int, dict] = {}
        self.db = db["joindm"]
        self._cache_all_settings.start()

    @tasks.loop(minutes=5)
    async def _cache_all_settings(self):
        """Periodically refresh the in-memory cache for all guilds."""
        all_docs = await self.db.find({}).to_list(length=None)
        self.settings = {
            doc["guild_id"]: {
                "message": doc.get("message", ""),
                "channel_id": doc.get("channel_id"),
            }
            for doc in all_docs
        }

    @_cache_all_settings.before_loop
    async def _before_cache(self):
        await self.bot.wait_until_ready()
        # Populate cache once at startup
        all_docs = await self.db.find({}).to_list(length=None)
        self.settings = {
            doc["guild_id"]: {
                "message": doc.get("message", ""),
                "channel_id": doc.get("channel_id"),
            }
            for doc in all_docs
        }

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild_id = member.guild.id
        setting = self.settings.get(guild_id)
        if not setting:
            return  # no greeting configured

        message_template = setting["message"]
        if not message_template:
            return  # no message to send

        channel_id = setting.get("channel_id")
        if channel_id:
            await self._send_channel_message(member, message_template, channel_id)

    async def _send_channel_message(self, member: discord.Member, message: str, channel_id: int):
        try:
            payload = self.replace_placeholders(member, message)
            x = await to_object(payload)
            channel = member.guild.get_channel(channel_id)
            if channel:
                await channel.send(**x)
        except Exception as e:
            print(f"Error sending welcome message in channel for guild {member.guild.id}: {e}")

    def replace_placeholders(self, member: discord.Member, message: str) -> str:
        replacements = {
            "$(user)": str(member),
            "$(user.mention)": member.mention,
            "$(user.name)": member.name,
            "$(user.avatar)": member.avatar.url if member.avatar else "",
            "$(user.joined_at)": discord.utils.format_dt(member.joined_at, style="R"),
            "$(user.discriminator)": member.discriminator,
            "$(guild.name)": member.guild.name,
            "$(guild.count)": ordinal(member.guild.member_count),
            "$(guild.id)": str(member.guild.id),
            "$(guild.created_at)": discord.utils.format_dt(member.guild.created_at, style="R"),
            "$(guild.boost_count)": str(member.guild.premium_subscription_count),
            "$(guild.boost_tier)": str(member.guild.premium_tier),
            "$(guild.icon)": member.guild.icon.url if member.guild.icon else "",
        }
        for key, val in replacements.items():
            message = message.replace(key, val)
        return message

    @commands.group(
        aliases=["welc", "welcome"],
        description="Greet members who join your server with a channel message.",
        help=(
            "```Syntax: greeting (subcommand) (arguments)\n"
            "Example: greeting message \"Hi $(user.mention), welcome!\"```"
        ),
    )
    @commands.guild_only()
    async def greeting(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            await utils.send_command_help(ctx, ctx.command.name)

    @greeting.command(
        aliases=["setup", "on"],
        usage="manage_guild, manage_channels",
        description="Enable the greeting module for your server.",
        brief="None",
        help="```Syntax: greeting enable```",
    )
    @commands.cooldown(1, 5, BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_channels=True)
    async def enable(self, ctx: commands.Context):
        guild_id = ctx.guild.id
        existing = await self.db.find_one({"guild_id": guild_id})
        if existing:
            await utils.send_error(ctx, message="The greeting module is already enabled.")
            return

        # Default: no channel set and empty message
        doc = {
            "guild_id": guild_id,
            "message": "",
            "channel_id": None,
        }
        await self.db.insert_one(doc)
        # Refresh in-memory cache
        self.settings[guild_id] = {"message": "", "channel_id": None}
        await utils.send_blurple(ctx, message="Greeting module has been **enabled**")

    @greeting.command(
        aliases=["chan"],
        description="Set the welcome channel",
        brief="channel",
        usage="manage_guild, manage_channels",
        help="```Syntax: greeting channel (channel)\nExample: greeting channel #welcome```",
    )
    @utils.guild_perms(manage_guild=True, manage_channels=True)
    @commands.cooldown(1, 5, BucketType.member)
    async def channel(self, ctx: commands.Context, channel: discord.TextChannel):
        guild_id = ctx.guild.id
        existing = await self.db.find_one({"guild_id": guild_id})
        if ctx.guild.id not in self.settings:
            await utils.send_error(ctx, message="Greeting is **not enabled.**")
            return

        await self.db.update_one(
            {"guild_id": guild_id},
            {"$set": {"channel_id": channel.id}},
        )
        # Update cache
        self.settings[guild_id] = {
            "message": existing.get("message", ""),
            "channel_id": channel.id,
        }
        await utils.send_blurple(ctx, message=f"Greeting channel set to {channel.mention}")

    @greeting.command(
        aliases=["off", "of"],
        usage="manage_guild, manage_channels",
        description="Disable the greeting module.",
        brief="None",
        help="```Syntax: greeting disable```",
    )
    @commands.cooldown(1, 5, BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_channels=True)
    async def disable(self, ctx: commands.Context):
        guild_id = ctx.guild.id
        if ctx.guild.id not in self.settings:
            await utils.send_error(
                ctx,
                message=f"Greeting module is not enabled - enable it via `{ctx.prefix}greeting on`",
            )
            return

        await self.db.delete_one({"guild_id": guild_id})
        # Remove from cache
        self.settings.pop(guild_id, None)
        await utils.send_blurple(ctx, message="Greeting module has been **disabled**")

    @greeting.command(
        aliases=["msg"],
        usage="manage_guild, manage_channels",
        description="Set or view the welcome message template.",
        help="```Syntax: greeting message (message)\nExample: greeting message hi $(user.mention), welcome!```",
    )
    @utils.guild_perms(manage_guild=True, manage_channels=True)
    @commands.cooldown(3, 14, BucketType.user)
    async def message(self, ctx: commands.Context, *, message: str):
        guild_id = ctx.guild.id
        
        if ctx.guild.id not in self.settings:
            await utils.send_error(ctx, message="Greeting is **not enabled.**")
            return
        
        existing = self.settings[ctx.guild.id]
        if message.lower() == "view" or message.lower() == "current":
            current = existing.get("message", "")
            await utils.send_blurple(
                ctx,
                f"The **current** greeting message is:\n```{current}```",
            )
            return

        if len(message) > 550 and not message.startswith("{embed}"):
            await utils.send_error(
                ctx,
                message="Message **too long,** choose one shorter than **550 characters!**",
            )
            return

        await self.db.update_one(
            {"guild_id": guild_id},
            {"$set": {"message": message}},
        )
        # Update cache
        self.settings[guild_id]["message"] = message
        await utils.send_blurple(
            ctx,
            f"The greeting message has now been set to:\n```{message}```",
        )

    @greeting.command(
        aliases=["view", "testmsg"],
        description="View/test the current greeting message by posting it to yourself.",
        usage="manage_guild, manage_channels",
        help="```Syntax: greeting view```",
    )
    @utils.guild_perms(manage_guild=True, manage_channels=True)
    @commands.cooldown(3, 14, BucketType.user)
    async def test(self, ctx: commands.Context):
        guild_id = ctx.guild.id
        existing = await self.db.find_one({"guild_id": guild_id})
        if ctx.guild.id not in self.settings or ctx.guild.id not in self.settings.get("message"):
            await utils.send_error(
                ctx,
                message="No **greeting message** has been set. Use `greeting message <text>` to set one.",
            )
            return

        try:
            template = existing["message"]
            payload = self.replace_placeholders(ctx.author, template)
            x = await to_object(payload)
            await ctx.send(**x)
        except Exception as e:
            await utils.send_error(
                ctx, message=f"Failed to send test welcome: {e}"
            )

async def setup(bot: commands.Bot):
    await bot.add_cog(greeting(bot))
