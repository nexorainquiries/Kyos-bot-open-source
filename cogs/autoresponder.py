import aiohttp
import yarl
import io

import discord, asyncio, kyos_core.utils as util, kyos_core.confirm as cop_is_gae, kyos_core.utils as utils
from discord.ext import commands
from discord.ext.commands import BucketType
from typing import List
import discord.ui, re
from datetime import datetime
import requests
from io import BytesIO
from kyos import bot
from _db_initiator import db
import emoji

from helpers.context import Context
def get_parts(params):
    params = params.replace("{embed}", "")
    return [p[1:][:-1] for p in params.split("$v")]

def shorten(value: str, length: int = 20) -> str:
    if len(value) > length:
        value = value[: length - 2] + ("..." if len(value) > length else "").strip()
    return value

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
        embed.timestamp=datetime.now(__import__('pytz').timezone('America/New_York'))

    return {"content": content, "embed": embed, "files": files, "view": view}

class ValidAutoreact(commands.EmojiConverter):
    async def convert(self, ctx: commands.Context, argument: str):
        try:
            emoj = await super().convert(ctx, argument)
        except commands.BadArgument:
            if not emoji.is_emoji(argument):
                return None

            emoj = argument
        return emoj

from discord.ext.commands import CooldownMapping
from typing import Optional
from discord.ext import tasks
import typing
class automessages(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.database_ = db['autoResponder']
        self.autoreact_db = db['autoreact']
        self.trigger_cache = {}
        self._cd = commands.CooldownMapping.from_cooldown(1, 10.0, commands.BucketType.guild)
        self.autoreact_cd = CooldownMapping.from_cooldown(2, 6, commands.BucketType.channel)
        self.update_cache.start()
    
    def get_ratelimit(self, message: discord.Message) -> typing.Optional[int]:
        """Returns the ratelimit left"""
        bucket = self._cd.get_bucket(message)
        return bucket.update_rate_limit()
    
    async def get_autoreact_cd(self, message: discord.Message) -> Optional[int]:

        bucket = self.autoreact_cd.get_bucket(message)
        return bucket.update_rate_limit()
    
    @tasks.loop(minutes=15)
    async def update_cache(self):
        getDbs = await self.database_.find({}).to_list(length=999)
        
        cache = {}
        for data in getDbs:
            guild_id = data['guild_id']
            trigger = data['trigger']
            response = data['response']
            flags = data.get('flags', '')

            if guild_id not in cache:
                cache[guild_id] = []
            
            cache[guild_id].append({
                'trigger': trigger,
                'response': response,
                'flags': flags,
                'author': data['author'],
                'channels': data.get('channels', [])
            })

        self.trigger_cache = cache
    
    @update_cache.before_loop
    async def before_update_cache(self):
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.guild is None or message.author.bot:
            return

        if any(message.content.startswith(prefix) for prefix in await self.bot.get_prefix(message)):
            return
        
        guild_id = message.guild.id

        if guild_id not in self.trigger_cache:
            return
        
        if any(message.content.startswith(prefix) for prefix in await self.bot.get_prefix(message)):
            return

        prefixes = ['-', ';', ':', '-', '--', '+', '.', ',', '!']
        if any(message.content.startswith(prefix) for prefix in prefixes):
            return
        for trigger_data in self.trigger_cache[guild_id]:
            found_trigger = trigger_data["trigger"]
            response = trigger_data['response']
            flags = trigger_data.get('flags', '')
            response = await to_object(response)

            if "--not_strict" in flags:
                if found_trigger.lower() not in message.content.lower():
                    continue
            else:
                if found_trigger.lower() != message.content.lower():
                    continue

            ratelimit = self.get_ratelimit(message)
            if ratelimit is not None:
                return
            
            channel = message.channel
            
            if len(trigger_data.get('channels', [])) > 0 and message.channel.id not in trigger_data.get('channels', []):
                return
            try:
                bot_message = None
                if "--reply" in flags:
                    bot_message = await message.reply(**response, mention_author=True)
                else:
                    bot_message = await channel.send(**response)
                
                if "--delete" in flags:
                    await message.delete()

                if "--self_destruct" in flags:
                    destruct_time = None
                    for flag in flags.split(','):
                        if "--self_destruct" in flag:
                            destruct_time = int(flag.split()[1].replace('s', ''))
                            break
                    
                    if destruct_time:
                        await asyncio.sleep(destruct_time)
                        await bot_message.delete()

                return
            except Exception as e:
                print(f"Error: {e}")
                return
            
    @update_cache.before_loop
    async def before_arCaching(self):
        await self.bot.wait_until_ready()
    
            
    @commands.Cog.listener("on_message")
    async def on_autoreact(self, message: discord.Message):
        if message.author.bot:
            return

        

        if not message.guild:
            return

        if not message.guild.me.guild_permissions.add_reactions or not message.guild.me.guild_permissions.external_emojis:
            return

        if (ctx := await self.bot.get_context(message)) and ctx.command:
            return
            
        words = message.content.lower().split()
        results = self.autoreact_db.find({"guild_id": message.guild.id})
        for result in await results.to_list(length=20):
            if result["trigger"].lower() in words:
                bucket = await self.get_autoreact_cd(message)

                if bucket:
                    return

                reactions = result["reactions"]
                ctx = await self.bot.get_context(message)
                for reaction in reactions:
                    x = await ValidAutoreact().convert(ctx, reaction)
                    if x:
                        await message.add_reaction(x)
                return
            
    @commands.group(
        name="autoreact", aliases=["rt", "reactiontrigger", "triggereaction"], invoke_without_command=True, description='Auto react commands',
        help='```Syntax: autoreact (subcommand)```', usage='manage server', brief='subcommand'
    )
    @commands.cooldown(2, 5, commands.BucketType.member)
    @utils.server_premium()
    async def autoreact(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.name)

    @autoreact.command(
        name="add",
        aliases=['new', 'cr', 'create'],
        brief="trigger, emojis",
        usage="manage server",
        description='Create an autoreaction',
        help="```Syntax: autoreact add (trigger), (emojis)\nExample: autoreact add check, ✔️```",
    )
    @commands.cooldown(2, 8, commands.BucketType.member)
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def autoreact_add(self, ctx, *, content: str):
        con = content.split(", ")
        if len(con) == 1:
            return await utils.send_error(ctx, 
                "No **emojis** found, separate the trigger and emojis with a comma"
            )

        trigger = con[0].strip()
        if not trigger:
            return await utils.send_error(ctx, "No **trigger** provided")
        
        
        
        blacklisted_words = [
            'hello', 'yo', 'nigger', 'nigga', 'fat', 'fatass', 'diddy', 'wsg',
            'twin', 'fag', 'faggot', 'twat', 'fuck', 'shit', 'dick'
        ]

        if trigger.lower() in blacklisted_words:
            return await utils.send_error(ctx, f"`{trigger}` is a **blacklisted** word due to **abuse**")
        
        counter_rt = await self.autoreact_db.count_documents({"guild_id": ctx.guild.id})
        if counter_rt >= 5:
            return await utils.send_error(ctx, f"You can only setup **5 autoreactions** per server")

        custom_regex = re.compile(r"(<a?)?:\w+:(\d{18}>)?")
        unicode_regex = re.compile(
            "["
            "\U0001f1e0-\U0001f1ff"
            "\U0001f300-\U0001f5ff"
            "\U0001f600-\U0001f64f"
            "\U0001f680-\U0001f6ff"
            "\U0001f700-\U0001f77f"
            "\U0001f780-\U0001f7ff"
            "\U0001f800-\U0001f8ff"
            "\U0001f900-\U0001f9ff"
            "\U0001fa00-\U0001fa6f"
            "\U0001fa70-\U0001faff"
            "\U00002702-\U000027b0"
            "\U000024c2-\U0001f251"
            "]+"
        )
        reactions = [
            c.strip()
            for c in con[1].split(" ")
            if custom_regex.match(c) or unicode_regex.match(c)
        ]
        
        if len(reactions) > 2:
            return await utils.send_error(ctx, f"Only **2** emojis are allowed per **autoreaction**")

        if not reactions:
            return await utils.send_error(ctx, "Invalid **emoji**")

        check = await self.autoreact_db.find_one(
            {"guild_id": ctx.guild.id, "trigger": trigger}
        )

        if not check:
            await self.autoreact_db.insert_one(
                {"guild_id": ctx.guild.id, "trigger": trigger, "reactions": reactions}
            )
        else:
            await self.autoreact_db.update_one(
                {"guild_id": ctx.guild.id, "trigger": trigger},
                {"$set": {"reactions": reactions}},
            )

        self.update_cache.restart()
        return await utils.send_blurple(ctx, 
            f"Created **autoreaction** for **{trigger}** with the emojis: {' '.join(reactions)}"
        )

    @autoreact.command(
        name="remove", aliases=['rem', 'del', 'delete'], usage="manage server", description="Delete an autoreaction", help='```Syntax: autoreact remove (trigger)\nExample: autoreact remove check```', brief='trigger'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 8, commands.BucketType.member)
    @utils.server_premium()
    async def autoreact_remove(self, ctx, *, trigger: str):
        check = await self.autoreact_db.find_one(
            {"guild_id": ctx.guild.id, "trigger": trigger}
        )

        if not check:
            return await utils.send_error(ctx, f"*Autoreaction** `{trigger}` not found")

        await self.autoreact_db.delete_one(
            {"guild_id": ctx.guild.id, "trigger": trigger}
        )
        self.update_cache.restart()
        return await utils.send_blurple(ctx, f"Removed **autoreaction** `{trigger}` has been **deleted**")

    @autoreact.command(name="list",aliases=['view', 'viewall'], usage='manage server', brief='none', description="View the current autoreactions", help='```Syntax: autoreact list```')
    @commands.cooldown(2, 15, commands.BucketType.member)
    @utils.server_premium()
    @utils.guild_perms(manage_guild=True)
    async def autoreact_list(self, ctx: Context):
        check = self.autoreact_db.find({"guild_id": ctx.guild.id})
        if not check:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoreactions** have been created", color=discord.Color.dark_gray()))
        
        rows = [f"{r['trigger']} - {' '.join(r['reactions'])}" for r in await check.to_list(length=10)]
        embed = discord.Embed(title='Autoreact List', description='\n'.join(rows), color=discord.Color.dark_gray())
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
            
        return await ctx.paginate(embed)

    @commands.group(
        invoke_without_command=True, 
        aliases = ['ar'],
        usage = "manage_guild",
        description = "Setup and manage autoresponders",
        brief = "subcommand, argument, subargument(If needed)",
        help = "```Syntax: autoresponder (subcommand) (argument)\nExample: autoresponder add docs, https://kyosbot.xyz```"
    )
    async def autoresponder(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            print(e)

    @autoresponder.command(
        name='add',
        usage='manage_guild',
        description="Set a trigger in which the bot will respond to with a custom response",
        brief="trigger, response",
        help="```Syntax: autoresponder add (trigger), (response)\nExample: autoresponder add docs, https://kyosbot.xyz```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def ad(self, ctx, *, resp):
        try:
            trigger, response = [item.strip() for item in resp.split(",", 1)]
        except ValueError:
            return await utils.send_blurple(ctx, f"**Invalid** command usage, run the following command: `{ctx.prefix}help ar add`")
        
        check = await self.database_.count_documents({"guild_id": ctx.guild.id})
        
        now = datetime.now()
        diddy = await utils.is_server_premium2(ctx)
        dt_string = discord.utils.format_dt(now, style='R')
        if check >= 5 and not diddy:
            return await utils.send_error(ctx, f"A **maximum** of `5` autoresponders can be made.")
        
        if diddy and check >= 10:
            return await utils.send_error(ctx, f"A **maximum** of `10` autoresponders can be made.")
        
        flags = []
        self_destruct_seconds = None
        flagstext = ""

        if "--not_strict" in response:
            flags.append("--not_strict")
            response = response.replace("--not_strict", "").strip()
            flagstext += f"**Trigger detection** type set to **not strict**\n"
            

        if "--self_destruct" in response:
            destruct_index = response.find("--self_destruct")
            after_flag = response[destruct_index + len("--self_destruct"):].strip()
            parts = after_flag.split()

            if parts and parts[0].isdigit():
                self_destruct_seconds = int(parts[0])
                response = response.replace(f"--self_destruct {self_destruct_seconds}", "").strip()
                if self_destruct_seconds > 40 or self_destruct_seconds < 6:
                    return await utils.send_issue(ctx, f"**Self destruct** duration cannot be **greater** than `45s` or **smaller** than `6s`")
            else:
                self_destruct_seconds = 10 
                response = response.replace("--self_destruct", "").strip()

            flags.append(f"--self_destruct {self_destruct_seconds}s")
            flagstext += f"Response will **self destruct** after **{self_destruct_seconds} seconds**\n"
            
        if "--reply" in response:
            flags.append("--reply")
            response = response.replace("--reply", "").strip()
            flagstext += "kyos will **reply** to the trigger message\n"

        if "--delete" in response:
            flags.append("--delete")
            response = response.replace("--delete", "").strip()
            flagstext += "kyos will **delete** the trigger\n"

        blacklisted_words = [
            'hello', 'yo', 'nigger', 'nigga', 'fat', 'fatass', 'diddy', 'wsg',
            'twin', 'fag', 'faggot', 'twat', 'fuck', 'shit', 'dick', 'hey', 'fag', 'fagg'
        ]

        if trigger.lower() in blacklisted_words:
            return await utils.send_error(ctx, f"`{trigger}` is a **blacklisted** word due to **abuse**")

        rtype = "**embed response**" if response.startswith("{embed}") else "**regular text response**"
        if not check:
            if len(response) > 100 and not response.startswith("{embed}"):
                return await utils.send_error(ctx, "response cannot **exceed** 100 characters")
            if len(trigger) > 50:
                return await utils.send_error(ctx, "trigger cannot **exceed** 50 characters")
            else:
                msg = discord.Embed(description='<a:kyos_loading:1221900467135582331> **Loading...**')
                msgsend = await ctx.send(embed=msg)
                await self.database_.insert_one({
                    "guild_id": ctx.guild.id,
                    "trigger": str(trigger),
                    "response": str(response),
                    "author": str(ctx.author.id),
                    "time": str(dt_string),
                    "flags": ', '.join(flags),
                    "channels ": []
                })
                self.update_cache.restart()
                msg2 = discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **{trigger}** will now be **responded** to with an {rtype}.\n{flagstext}", color=discord.Color.green())
                await msgsend.edit(embed=msg2)
        else:
            if trigger and response:
                check_existing = await self.database_.find_one({"guild_id": ctx.guild.id})
                data = check_existing["trigger"]
                if trigger in data:
                    return await utils.send_error(ctx, f"the trigger **{trigger}** already **exists**")
                if len(response) > 100 and not response.startswith("{embed}"):
                    return await utils.send_error(ctx, "response cannot **exceed** 100 characters")
                if len(trigger) > 20:
                    return await utils.send_error(ctx, "trigger cannot **exceed** 20 characters")
                else:
                    await self.database_.insert_one({
                        "guild_id": ctx.guild.id,
                        "trigger": str(trigger),
                        "response": str(response),
                        "author": str(ctx.author.id),
                        "time": str(dt_string),
                        "flags": ', '.join(flags),
                        "channels": []
                    })
                    self.update_cache.restart()
                    msg2 = discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **{trigger}** will now be **responded** to with an {rtype}.\n{flagstext}", color=discord.Color.green())
                    await ctx.send(embed=msg2)
            else:
                return await utils.send_error("Error occurred, please [report this to the developers](https://discord.gg/h3sUxstPJW)")


    @autoresponder.group(invoke_without_command=True, name='restrict', description='Restrict an autoresponder to certain channels', help='```Syntax: autoresponder restrict (trigger), (channel)\nExample: autoresponder restrict docs, #general```', usage='manage server', brief='trigger, channel')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def ar_restrict(self, ctx: Context, channel: discord.TextChannel, *, trigger: str):
        if ctx.guild.id not in self.trigger_cache:
            return await ctx.send(embed=discord.Embed(
            description=f"🔎 {ctx.author.mention}: No **autoresponders** have been created",
            color=discord.Color.dark_gray()
            ))

        triggers = self.trigger_cache[ctx.guild.id]
        target_trigger = next((t for t in triggers if t["trigger"] == trigger), None)

        if not target_trigger:
            return await ctx.send(embed=discord.Embed(
            description=f"🔎 {ctx.author.mention}: No **autoresponder** found with trigger `{trigger}`",
            color=discord.Color.dark_gray()
            ))

        if channel.id in target_trigger.get("channels", []):
            target_trigger["channels"].remove(channel.id)
            return await utils.send_blurple(ctx, f"Removed **restriction** for {channel.mention} to `{trigger}`")
            

        await self.database_.update_one(
            {"guild_id": ctx.guild.id, "trigger": trigger},
            {"$addToSet": {"channels": channel.id}}
        )

        target_trigger["channels"].append(channel.id)
        return await utils.send_blurple(ctx, f"Added **restriction** for {channel.mention} to `{trigger}`")

    @ar_restrict.command(name='list', description='View the channel restrictions for an autoresponder', usage='manage server', brief='trigger', help='```Syntax: autoresponder restrict list (trigger)\nExample: autoresponder restrict list docs```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def ar_rc_list(self, ctx: Context, *, trigger: str):
        if ctx.guild.id not in self.trigger_cache:
            return await ctx.send(embed=discord.Embed(
            description=f"🔎 {ctx.author.mention}: No **autoresponders** have been created",
            color=discord.Color.dark_gray()
            ))

        triggers = self.trigger_cache[ctx.guild.id]
        target_trigger = next((t for t in triggers if t["trigger"] == trigger), None)

        if not target_trigger:
            return await ctx.send(embed=discord.Embed(
            description=f"🔎 {ctx.author.mention}: No **autoresponder** found with trigger `{trigger}`",
            color=discord.Color.dark_gray()
            ))
            
        if len(target_trigger.get("channels", [])) == 0:
            return await ctx.send(embed=discord.Embed(
            description=f"🔎 {ctx.author.mention}: No **channel restrictions** for `{trigger}`",
            color=discord.Color.dark_gray()
            ))
        
        ls = [f"<#{i}>" for i in target_trigger.get("channels", [])]
        embed = discord.Embed(title='Restriction List', description='\n'.join(ls), timestamp=ctx.message.created_at)
        return await ctx.paginate(embed)

    @autoresponder.command(
        name='remove',
        usage = 'manage_guild',
        aliases=['del', 'rem', 'delete'],
        description = "Remove an autoresponder from your server.",
        brief = "trigger",
        help = "```Syntax: autoresponder remove (trigger)\nExample: autoresponder remove docs```"
        )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def re(self, ctx, *, trigger):
        guild_id = ctx.guild.id
        if trigger == "all":
            yes = discord.Embed(description="Are u sure u want to clear **all** autoresponders?")
            msg = await ctx.send(embed=yes)
            async def confirm():
                await self.database_.delete_many({ "guild_id": ctx.guild.id })
                self.update_cache.restart()
                await msg.edit(view=None, embed=discord.Embed(description="<:check:1340315223055269909> {ctx.author.mention}: **Successfully** cleared all **autoresponders**", color=discord.Color.green()))
            async def cancel():
                await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **Successfully** cancelled the clearing process", color=discord.Color.green()))
                pass
            confirmed:bool = await cop_is_gae.confirm(self, ctx, msg)
            if confirmed:
                await confirm()
            else:
                await cancel()
        
        if guild_id not in self.trigger_cache:
            return await ctx.send(embed=discord.Embed(
                description=f"🔎 {ctx.author.mention}: No **existing** trigger named **{trigger}**",
                color=discord.Color.dark_gray()
            ))

        triggers = self.trigger_cache[guild_id]
        trigger_entry = next((t for t in triggers if t["trigger"] == trigger), None)

        if not trigger_entry:
            return await ctx.send(embed=discord.Embed(
                description=f"🔎 {ctx.author.mention}: No **existing** trigger named **{trigger}**",
                color=discord.Color.dark_gray()
            ))
        
        triggers.remove(trigger_entry)

        if not triggers:
            del self.trigger_cache[guild_id]
        
        await self.database_.delete_one({"guild_id": guild_id, "trigger": trigger})

        return await utils.send_blurple(ctx, f"**Removed** autoresponder trigger **{trigger}**")

    @autoresponder.command(
        name = "list",
        usage = "manage_guild",
        description = "View all the autoresponders in your server.",
        brief = "None",
        help = "```Syntax: autoresponder list\nExample: autoresponder list```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def ls(self, ctx: Context):
        if ctx.guild.id not in self.trigger_cache:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoresponders** have been created", color=discord.Color.dark_gray()))
      
        triggers = []
        responses = []
        flagss = []
        for doc in self.trigger_cache.get(ctx.guild.id):
            trigs = doc["trigger"]
            resps = doc["response"]
            flags = doc['flags']
            triggers.append(trigs)
            responses.append(resps)
            flagss.append(flags)
        responseStr = [f"""**{triggers}** (strict: {'no' if '--not_strict' in flagss else 'yes'}, delete: {'yes' if '--delete' in flagss else 'no'}, reply: {'yes' if '--reply' in flagss else 'no'})""" for triggers, flagss in zip(triggers, flagss)]
        content = discord.Embed(title=f"Autoresponders List")
        content.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        content.color= discord.Color.dark_gray()

        content.description = "\n".join(responseStr)
        return await ctx.paginate(content)
    
    @autoresponder.command(
        name='view',
        description='View information about an autoresponder',
        help='```Syntax: autoresponder view (trigger)\nExample: autoresponder view docs```',
        usage='manage server',
        brief='trigger'
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def vw(self, ctx: Context, *, trigger):
        if ctx.guild.id not in self.trigger_cache:
            return await ctx.send(embed=discord.Embed(
                description=f"🔎 {ctx.author.mention}: No **autoresponders** have been created",
                color=discord.Color.dark_gray()
            ))
        
        triggers = self.trigger_cache[ctx.guild.id]
        target_trigger = next((t for t in triggers if t["trigger"] == trigger), None)
        if not target_trigger:
            return await ctx.send(embed=discord.Embed(
                description=f"🔎 {ctx.author.mention}: No **autoresponder** found with trigger `{trigger}`",
                color=discord.Color.dark_gray()
            ))
        
        def flag_calculator(flags):
            flagstext = ""

            if "--self_destruct" in flags:
                destruct_index = flags.find("--self_destruct")
                after_flag = flags[destruct_index + len("--self_destruct"):].strip()
                parts = after_flag.split()

                if parts and parts[0]:
                    self_destruct_seconds = parts[0]
                else:
                    self_destruct_seconds = "10s"

                flagstext += f"Response will **self-destruct** after **{self_destruct_seconds}**\n"

            if "--reply" in flags:
                flagstext += "Kyos will **reply** to the trigger message\n"

            if "--delete" in flags:
                flagstext += "Kyos will **delete** the trigger\n"

            return flagstext

        response = target_trigger["response"]
        flags = flag_calculator(target_trigger.get('flags', ''))
    
    
        s = self.bot.get_user(int(target_trigger.get(("author"))))
        return await ctx.send(embed=discord.Embed(description=f"ℹ️ {ctx.author.mention}: **{trigger}** responds with: {shorten(response, 50)}, created by [{s.display_name.lower()}](https://discord.com/users/{int(target_trigger.get(("author")))})\n>>> **Flags**:\n{flags}"))



        
    
    @autoresponder.command(name='edit', aliases=['update', 'editt'], description='Edit an autoresponders response', help='```Syntax: autoresponder edit (trigger), (response)```', usage='manage server', brief='trigger, response')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 3, commands.BucketType.member)
    async def ar_update(self, ctx: Context, *, resp):
        try:
            trigger, response = [item.strip() for item in resp.split(",", 1)]
        except ValueError:
            return await utils.send_blurple(ctx, f"**Invalid** command usage, run the following command: `{ctx.prefix}help ar add`")
        
        if ctx.guild.id not in self.trigger_cache:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoresponders** have been created", color=discord.Color.dark_gray()))
        
        triggers = self.trigger_cache[ctx.guild.id]
        target_trigger = next((t for t in triggers if t["trigger"] == trigger), None)
        if not target_trigger:
            return await ctx.send(embed=discord.Embed(
                description=f"🔎 {ctx.author.mention}: No **autoresponder** found with trigger `{trigger}`",
                color=discord.Color.dark_gray()
            ))
        
                
        if len(response) > 100 and not response.startswith("{embed}"):
            return await utils.send_error(ctx, "Response cannot **exceed** 100 characters")
        
        rtype = "**embed response**" if response.startswith("{embed}") else "**regular text response**"
        await self.database_.update_one({"guild_id": ctx.guild.id, "trigger": trigger}, {"$set": {"response": response}})
        self.trigger_cache[ctx.guild.id].remove(target_trigger)
        self.trigger_cache[ctx.guild.id].append({
            'trigger': trigger,
            'response': response,
            'flags': target_trigger.get('flags', ''),
            'author': target_trigger['author'],
            'channels': target_trigger.get('channels', [])
        })
        return await utils.send_blurple(ctx, f"Autoresponder `{trigger}` updated with a {rtype}")
        
        

    @autoresponder.command(
        name='clear',
        usage = "manage_guild",
        description = "Clear all the current autoresponses in your server.",
        brief = "None",
        help = "```Syntax: autoresponder clear\nExample: autoresponder clear```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 15, commands.BucketType.member)
    async def cl(self, ctx):
        if ctx.guild.id not in self.trigger_cache:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoresponders** have been created", color=discord.Color.dark_gray()))

        yes = discord.Embed(description="Are u sure u want to clear **all** autoresponders?")
        msg = await ctx.send(embed=yes)
        async def confirm():
            await self.database_.delete_many({ "guild_id": ctx.guild.id })
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Cleared all **autoresponders**", color=discord.Color.green()))
        async def cancel():
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Cancelled!", color=discord.Color.green()))
            pass
        confirmed:bool = await cop_is_gae.confirm(self, ctx, msg)
        if confirmed:
            await confirm()
        else:
            await cancel()

async def setup(bot):
    await bot.add_cog(automessages(bot))