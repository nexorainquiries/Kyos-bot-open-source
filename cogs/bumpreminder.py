import discord, kyos_core.utils as utils, re
from discord.ext import commands, tasks
from _db_initiator import db 
import aiohttp
import datetime
from kyos import bot
from datetime import timedelta
import typing
import kyos_core.utils as utils
import io
import yarl

def get_parts(params):
    params = params.replace("{embed}", "")
    return [p[1:][:-1] for p in params.split("$v")]


async def to_object(params):

    x = {}
    fields = []
    content = None
    timestamp=None
    files = []
    view = discord.ui.View()

    for part in get_parts(params):

        if part.startswith("content:"):
            content = part[len("content:") :]

        if part.startswith("url:"):
            x["url"] = part[len("url:") :]

        if part.startswith("title:"):
            x["title"] = part[len("title:") :]

        if part.startswith("description:"):
            x["description"] = part[len("description:") :]

        if part.startswith("footer:"):
            x["footer"] = part[len("footer:") :]

        if part.startswith("color:"):
            try:
                x["color"] = int(part[len("color:") :].replace(' ', '').replace('#', ''), 16)
            except:
                x["color"] = 0x2F3136

        if part.startswith("image:"):
            x["image"] = {"url": part[len("description:") :]}

        if part.startswith("thumbnail:"):
            x["thumbnail"] = {"url": part[len("thumbnail:") :]}

        if part.startswith("attach:"):
            async with aiohttp.ClientSession() as session:
                async with session.get(part[len("attach:") :].replace(' ', '')) as resp:
                    balls = await resp.read()
            files.append(
                discord.File(io.BytesIO(balls), yarl.URL(part[len("attach:") :].replace(' ', '')).name)
            )

        if part.startswith("author:"):
            z = part[len("author:") :].split(" && ")
            icon_url=None
            url=None
            for p in z[1:]:
                if p.startswith('icon:'):
                    p=p[len('icon:') :]
                    icon_url=p.replace(' ', '')
                elif p.startswith('url:'):
                    p=p[len('url:') :]
                    url=p.replace(' ', '')
            try:
                name = z[0] if z[0] else None
            except:
                name = None

            x["author"] = {"name": name}
            if icon_url:
                x["author"]["icon_url"] = icon_url
            if url:
                x["author"]["url"] = url

        if part.startswith("field:"):
            z = part[len("field:") :].split(" && ")
            value=None
            inline='true'
            for p in z[1:]:
                if p.startswith('value:'):
                    p=p[len('value:') :]
                    value=p
                elif p.startswith('inline:'):
                    p=p[len('inline:') :]
                    inline=p.replace(' ', '')
            try:
                name = z[0] if z[0] else None
            except:
                name = None
            
            if isinstance(inline, str):
                if inline == "true":
                    inline = True

                elif inline == "false":
                    inline = False

            fields.append({"name": name, "value": value, "inline": inline})

        if part.startswith("footer:"):
            z = part[len("footer:") :].split(" && ")
            text=None
            icon_url=None
            for p in z[1:]:
                if p.startswith('icon:'):
                    p=p[len('icon:') :]
                    icon_url=p.replace(' ', '')
            try:
                text = z[0] if z[0] else None
            except:
                pass
                
            x["footer"] = {"text": text}
            if icon_url:
                x["footer"]["icon_url"] = icon_url

        if part.startswith("label:"):
            z = part[len("label:") :].split(" && ")
            label='no label'
            url=None
            for p in z[1:]:
                if p.startswith('link:'):
                    p=p[len('link:') :]
                    url=p.replace(' ', '')
                    
            try:
                label = z[0] if z[0] else None
            except:
                pass
                

            view.add_item(
                discord.ui.Button(
                    style=discord.ButtonStyle.link, label=label, url=url
                )
            )
            
        if part.startswith('image:'):
            z=part[len('image:') :]
            x['image']={'url': z}
            
        if part.startswith('timestamp:'):
            z=part[len('timestamp:') :].replace(' ', '')
            if z == 'true':
                timestamp=True
                
    if not x:
        embed = None
    else:
        x["fields"] = fields
        embed = discord.Embed.from_dict(x)

    if not params.count("{") and not params.count("}"):
        content = params
        
    if timestamp:
        embed.timestamp=datetime.datetime.now(__import__('pytz').timezone('America/New_York'))

    return {"content": content, "embed": embed, "files": files, "view": view}

class bumpreminder(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = db["breminder"]

        # This dict will cache: guild_id → { message, role, channel, reminder }
        self.br_cache = {}

        self.bumpMsgCache.start()
        self.bumpReminder.start()

    # ----------------------------- Helper Loops -----------------------------

    @tasks.loop(minutes=20)
    async def bumpMsgCache(self):

        new_cache = {}
        cursor = self.db.find({})

        async for record in cursor:
            guild_id = record["guild_id"]
            # store reminder as a datetime, not string
            reminder_dt = record.get("reminder")
            if isinstance(reminder_dt, str):
                try:
                    reminder_dt = datetime.datetime.fromisoformat(reminder_dt)
                except:
                    reminder_dt = None

            new_cache[guild_id] = {
                "message": record.get("message"),
                "role": record.get("role"),
                "channel": record.get("channel"),
                "reminder": reminder_dt,
            }

        self.br_cache = new_cache

    
    @tasks.loop(minutes=5)
    async def bumpReminder(self):
        """
        Every 5 minutes, check if any server's 'reminder' timestamp is overdue.
        If so, send the bump reminder, then update that guild's reminder to now + 2h.
        """
        now = datetime.datetime.now().timestamp()
        for guild_id, data in list(self.br_cache.items()):
            reminder_dt = data.get("reminder")
            channel_id = data.get("channel")
            role_id = data.get("role")
            message_template = data.get("message")

            # Skip if no channel or no valid datetime
            if not reminder_dt or not channel_id:
                continue

            # If reminder is in the past, we should send it
            if reminder_dt.timestamp() < now:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    # maybe guild left or channel deleted
                    continue

                # Ensure guild is loaded (chunked)
                if not channel.guild.chunked:
                    await channel.guild.chunk(cache=True)

                try:
                    role_mention = f"<@&{role_id}>" if role_id else "@here"
                    embed = discord.Embed(
                        description="🕒 Bump the server using </bump:947088344167366698>!",
                        color=discord.Color.blue()
                    ).set_author(
                        name=channel.guild.name,
                        icon_url=channel.guild.icon.url if channel.guild.icon else None
                    )

                    await channel.send(content=role_mention, embed=embed)

                    next_dt = datetime.datetime.now() + timedelta(hours=2)
                    await self.db.update_one(
                        {"guild_id": guild_id},
                        {"$set": {"reminder": next_dt}},
                    )
                    self.br_cache[guild_id]["reminder"] = next_dt

                except Exception:
                    continue

                
    @bumpReminder.before_loop
    async def before_bumpReminder(self):
        await self.bot.wait_until_ready()

            

    @bumpMsgCache.before_loop
    async def before_bumpMsgCache(self):
        await self.bot.wait_until_ready()
        
    async def embed_replacement(self, user, params):
        if '{user}' in params:
            params=params.replace('{user}', user)
        if '{user.mention}' in params:
            params=params.replace('{user.mention}', user.mention)
        if '{user.name}' in params:
            params=params.replace('{user.name}', user.name)
        if '{user.avatar}' in params:
            params=params.replace('{user.avatar}', user.display_avatar.url)
        if '{user.joined_at}' in params:
            params=params.replace('{user.joined_at}', discord.utils.format_dt(user.joined_at, style='R'))
        if '{user.created_at}' in params:
            params=params.replace('{user.created_at}', discord.utils.format_dt(user.created_at, style='R'))
        if '{user.discriminator}' in params:
            params=params.replace('{user.discriminator}', user.discriminator)
        if '{guild.name}' in params:
            params=params.replace('{guild.name}', user.guild.name)
        if '{guild.count}' in params:
            params=params.replace('{guild.count}', str(user.guild.member_count))
        if '{guild.count.format}' in params:
            params=params.replace('{guild.count.format}', len(user.guild.members))
        if '{guild.id}' in params:
            params=params.replace('{guild.id}', user.guild.id)
        if '{guild.created_at}' in params:
            params=params.replace('{guild.created_at}', discord.utils.format_dt(user.guild.created_at, style='R'))
        if '{guild.boost_count}' in params:
            params=params.replace('{guild.boost_count}', str(user.guild.premium_subscription_count))
        if '{guild.booster_count}' in params:
            params=params.replace('{guild.booster_count}', str(len(user.guild.premium_subscribers)))
        if '{guild.boost_count.format}' in params:
            params=params.replace('{guild.boost_count.format}', str(len(user.guild.premium_subscriber_count)))
        if '{guild.booster_count.format}' in params:
            params=params.replace('{guild.booster_count.format}', str(len(user.guild.premium_subscriber_count)))
        if '{guild.boost_tier}' in params:
            params=params.replace('{guild.boost_tier}', str(user.guild.premium_tier))
        if '{guild.icon}' in params:
            if user.guild.icon:
                params=params.replace('{guild.icon}', user.guild.icon.url)
            else:
                params=params.replace('{guild.icon}', '')
        return params
        
    @commands.Cog.listener("on_message")
    async def bump_event(self, message: discord.Message):
        # Only proceed if this was an application command (slash command) response
        if message.type == discord.MessageType.chat_input_command:
            # Check if we have cache for this guild
            data = self.br_cache.get(message.guild.id)
            if not data:
                return

            # Only respond to the official bump bot’s response
            if (
                getattr(message.interaction, "name", None) == "bump"
                and message.author.id == 302050872383242240
            ):
                # Confirm bump success by its embed or content
                description = ""
                if message.embeds:
                    description = message.embeds[0].description or ""
                if (
                    "Bump done!" in description
                    or "Bump done!" in message.content
                ):
                    # Replace placeholders in the stored message template
                    params = await self.embed_replacement(
                        message.interaction.user, data["message"]
                    )

                    # Update next reminder immediately (2 hours from now)
                    next_dt = datetime.datetime.now() + timedelta(hours=2)
                    await self.db.update_one(
                        {"guild_id": message.guild.id},
                        {"$set": {"reminder": next_dt}},
                    )
                    # Refresh the in-memory cache
                    self.br_cache[message.guild.id]["reminder"] = next_dt

                    # Send the custom message (embed) in reply to the bump bot
                    await message.reply(**await to_object(params))
        
                
    @commands.group(invoke_without_subcommand=True, name='bumpreminder', aliases=['br', 'bump', 'breminder'], description='Bump reminders configuration', usage='premium, manage server', brief='subcommand', help='```Syntax: br (subcommand) (argument)```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def bumpreminder(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
        
    @bumpreminder.command(name='message', description='The message sent upon members bumping the server', usage='premium, manage server', brief='message', help='```Syntax: br message (embed code)```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def br_msg(self, ctx: commands.Context, *, message: str = "{embed}$v{author: thank you for bumping! && icon: {user.avatar}}"):
        check = await self.db.find_one({"guild_id": ctx.guild.id})
        if check is not None and message == "view" or message == "current":
            return await utils.send_blurple(ctx, f"**Current** bump reminder message is:\n```{check['message']}```")
        
        await self.db.update_one({"guild_id": ctx.guild.id}, {"$set": {"message": message}}, upsert=True)
        self.bumpMsgCache.restart()
        return await utils.send_blurple(ctx, f"Bump reminder **message** has been **set** to:\n```{message}```")
    
    @bumpreminder.command(name='on', aliases=['enable', 'onn', 'toggleon'], description='Enable bump reminders',  usage='premium, manage server', brief='none', help='```Syntax: br on```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def br_on(self, ctx: commands.Context):
        message = "{embed}$v{author: thank you for boosting! && icon: {user.avatar}}"
        await self.db.update_one({"guild_id": ctx.guild.id}, {"$set": {"message": message}}, upsert=True)
        self.bumpMsgCache.restart()
        return await utils.send_blurple(ctx, f"**bump reminders** has now been **enabled**")
    
    @bumpreminder.command(name='off', aliases=['disable', 'of', 'toggleoff'], description='Disable bump reminders',  usage='premium, manage server', brief='none', help='```Syntax: br off```')
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def br_off(self, ctx: commands.Context):
        await self.db.delete_many({"guild_id": ctx.guild.id})
        self.bumpMsgCache.restart()
        return await utils.send_blurple(ctx, f"**bump reminders** has now been **disabled**")
    
    @bumpreminder.command(name='role', description='Set the bump reminder role', aliases=['rol'], brief='role', usage='premium, manage server', help='```Syntax: br role (role)\nExample: br role @bump reminder```')
    @commands.cooldown(1, 8, commands.BucketType.member)
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def br_role(self, ctx: commands.Context, role: discord.Role):
        await self.db.update_one({"guild_id": ctx.guild.id}, {"$set": {"role": role.id}}, upsert=True)
        self.bumpMsgCache.restart()
        return await utils.send_blurple(ctx, f"the **bump reminder** role is now **{role.name}**")
    
    @bumpreminder.command(name='channel', description='Set the bump reminder channel', aliases=['chan', 'ch'], usage='premium, manage server', brief='channel', help='```Syntax: br channel (channel)\nExample: br channel #bumps```')
    @commands.cooldown(1, 8, commands.BucketType.member)
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def br_channel(self, ctx, channel: discord.TextChannel):
        await self.db.update_one({"guild_id": ctx.guild.id}, {"$set": {"channel": channel.id}}, upsert=True)
        self.bumpMsgCache.restart()
        return await utils.send_blurple(ctx, f"the **bump reminder** channel is now {channel.jump_url}")

    @bumpreminder.command(name='config', aliases=['configuration', 'setup', 'cfg'], description='View the current bump reminder setup', usage='premium, manage server', brief='none', help='```Syntax: br config```')
    @commands.cooldown(1, 8, commands.BucketType.member)
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def br_config(self, ctx: commands.Context):
        checker = await self.db.find_one({"guild_id": ctx.guild.id})
        if checker is None:
            return await utils.send_error(ctx, f"**bump reminder** has not been setup")
        dt = checker.get("reminder")
        br_config_e = discord.Embed(title='Bump Reminder Configuration', description=f">>> **Enabled:** <:check:1340315223055269909>\n**Role:** {f'<@&{checker.get("role")}>' if checker.get("role") else 'None'}\n**Channel:** {f'<#{checker.get("channel")}>\n**Next bump:** {discord.utils.format_dt(dt, style='R') if checker.get("reminder") else 'N/A'}' if checker.get("channel") else 'None'}\n**Message:** {'<:check:1340315223055269909>' if checker.get("message") else f'run `{ctx.prefix}help br message` to set this'}", color=discord.Color.dark_gray())
        br_config_e.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        br_config_e.timestamp = ctx.message.created_at
        br_config_e.set_thumbnail(url=ctx.guild.icon if ctx.guild.icon else None)
        return await ctx.send(embed=br_config_e)

        
                
async def setup(bot):
    await bot.add_cog(bumpreminder(bot))
    
    
        
    