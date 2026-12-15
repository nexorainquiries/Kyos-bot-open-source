import discord, os, datetime, os, psutil
from discord.ext import commands, tasks
from pytz import timezone
from kyos_core.confirm import confirm
import kyos_core.utils as utils
import typing
import io
import gtts
from typing import Union
import datetime
import random, re, asyncio
from itertools import chain
from discord import ui
from datetime import timedelta, datetime
import time, psutil
from colorama import Fore as f
from io import BytesIO
from _db_initiator import db
import urllib.parse
import kyos_core.utils as utils
from kyos import bot
from discord.ext import tasks


normalcol = discord.Color.dark_gray()
devs = []
errorcol = 0xA90F25
urgecolor = 0xF3DD6C
checkmoji = "<:check:1340315223055269909> "
xmoji = "<:cross:1340315221499187321> "
urgentmoji = "⚠️"
guilds = db['guilds']
        
class snipe(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.NUM_TO_STORE = 3
        self.snipes = {}
        self.deleted_msgs = {}
        self.warn=""
        self.process = psutil.Process(os.getpid())
        self.edited_msgs = {}
        self.reactions = {}
        self.snipe_limit = self.NUM_TO_STORE
        self.self_prefix_db = db['selfprefix']
        self.snipe_filter_cache = bot.snipe_filter

    @tasks.loop(hours=1)
    async def snipe_clear(self):
        self.snipes.clear()
        self.reactions.clear()
        self.edited_msgs.clear()
        self.deleted_msgs.clear()
    
    @snipe_clear.before_loop
    async def before_snipeclear(self):
        await self.bot.wait_until_ready()
        print("(Kyos | Snipe Loop Created) SnipeCache -> LISTENING...")

    async def is_filter_enabled(self, guild_id, filter_type):
        """Checks if a filter is enabled for a guild."""
        return self.snipe_filter_cache.get(guild_id, {}).get(filter_type, "off") == "on"
    
    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        
        if message.author.bot or not message.guild:
            return

        guild_id = message.guild.id
        ch_id = message.channel.id

        if await self.is_filter_enabled(guild_id, "images") and message.attachments:
            return
        if await self.is_filter_enabled(guild_id, "mp4") and any(a.filename.endswith(('.mp4', '.mov', '.mp3')) for a in message.attachments):
            return
        if await self.is_filter_enabled(guild_id, "links") and ("http://" in message.content or "https://" in message.content):
            return
        if await self.is_filter_enabled(guild_id, "invites") and ("discord.gg/" in message.content or "discord.com/invite/" in message.content):
            return
        
        ch_id = message.channel.id
        try:
            if not message.author.bot:
                if message.content:
                    if ch_id not in self.deleted_msgs:
                        self.deleted_msgs[ch_id] = []
                    self.deleted_msgs[ch_id].append(message)
                else:
                    if ch_id not in self.deleted_msgs:
                        self.deleted_msgs[ch_id] = []
                    self.deleted_msgs[ch_id].append(message)
                if len(self.deleted_msgs[ch_id]) > self.snipe_limit:
                    self.deleted_msgs[ch_id].pop(0)
        except:
            return

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload):
        
        
        channel = payload.channel_id
        if channel not in self.reactions:
            self.reactions[payload.guild_id] = {'user': [], 'time': [], 'emoji':[], 'url': [], 'channel': []}
        

        snipes = self.reactions[payload.guild_id]
        if payload.emoji.id == None:
            snipes['emoji'].insert(0, payload.emoji.name)
        else:
            snipes['emoji'].insert(0, payload.emoji.id)
        snipes['user'].insert(0, payload.user_id)
        snipes['time'].insert(0, datetime.now())
        snipes['url'].insert(0, payload.message_id)
        snipes['channel'].insert(0, payload.channel_id)
    
    @commands.command(
        aliases=['rsnipe', 'rs', 'reactionsnipe'],
        description = 'See who secretely unreacted to messages.',
        brief = "None",
        usage='manage_messages',
        guild_only=True
        )
    @utils.guild_perms(manage_messages=True)
    async def snipereaction(self,ctx, limit=0):
        newlimit = 0
        if limit > self.snipe_limit:
            return await ctx.send(delete_after=5, embed=discord.Embed(color=normalcol, description=f"{self.warn} {ctx.author.mention}: The snipe limit is **3**, you can't snipe over this."))
        try:
            if limit == 0:
                newlimit == 1

            get = self.reactions[ctx.guild.id]
            emoji = self.bot.get_emoji(get['emoji'][int(limit)])
            if emoji == None:
                emoji = get['emoji'][int(limit)]

            user = self.bot.get_user(get['user'][int(limit)])
            embed = discord.Embed(color=discord.Color.greyple())
            embed.set_author(name=f"{user} unreacted", icon_url=user.display_avatar.url if user.display_avatar else None)
            try:
                a = await ctx.fetch_message(get['url'][int(limit)])
                embed.description=f"{emoji} - **[Message jump](https://discordapp.com/channels/{ctx.guild.id}/{get['channel'][int(limit)]}/{get['url'][int(limit)]})** {discord.utils.format_dt(get['time'][int(limit)], style='R')}"
            except:
                pass
                embed.description=f"{emoji} - **[Message jump](https://discordapp.com/channels/{ctx.guild.id}/{get['channel'][int(limit)]}/{get['url'][int(limit)]})** {discord.utils.format_dt(get['time'][int(limit)], style='R')}"
            await ctx.send(embed=embed)
        except Exception as e:
            print(e)
            return await ctx.send(delete_after=5, embed=discord.Embed(color=normalcol, description=f"🔎 {ctx.author.mention}: Nothing found in **reaction snipe**"))
            


    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        ch_id = before.channel.id
        if not before.author.bot:
            if before.content and after.content:
                if ch_id not in self.edited_msgs:
                    self.edited_msgs[ch_id] = []
                self.edited_msgs[ch_id].append((before, after))
            else:
                if ch_id not in self.edited_msgs:
                    self.edited_msgs[ch_id] = []
                self.edited_msgs[ch_id].append((before, after))
            try:
                if len(self.edited_msgs[ch_id]) > self.snipe_limit:
                    self.edited_msgs[ch_id].pop(0)
            except:
                return
            
    @commands.command(name="clearsnipe", brief="Clear all snipe indexes", aliases=['cs'], usage='manage_messages', help='```Syntax: clearsnipe\nExample: clearsnipe```')
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(2, 11, commands.BucketType.guild)
    async def clearsnipe(self, ctx):
        guild_id = ctx.guild.id
        try:
            if ctx.channel.id in self.deleted_msgs:
                del self.deleted_msgs[ctx.channel.id]
            if ctx.channel.id in self.edited_msgs:
                del self.edited_msgs[ctx.channel.id]
            await ctx.message.add_reaction("✅")
        except Exception as e:
            return await ctx.message.add_reaction("❌")

    @commands.command(name="removesnipe", brief="snipe number", aliases=["rms"], description="Deletes a snipe index", help='```Syntax: rms (index)\nExample: rms 3```')
    @utils.guild_perms(manage_messages=True)
    @commands.cooldown(4, 11, commands.BucketType.guild)
    async def removesnipe(self, ctx, snipe: int = 3):
        limit=snipe
        if limit > self.snipe_limit:
            return await ctx.send(delete_after=5, embed=discord.Embed(color=discord.Color.dark_gray(), description=f"{self.warn} {ctx.author.mention}: The snipe limit is **3**, you can't snipe over this."))
        try:
            if ctx.channel.id in self.deleted_msgs:
                del self.deleted_msgs[ctx.channel.id][snipe - 1]
            if ctx.channel.id in self.edited_msgs:
                del self.edited_msgs[ctx.channel.id][snipe - 1]
            await ctx.message.add_reaction("✅")
        except Exception as e:
            return await ctx.message.add_reaction("❌")

    @commands.command(name="snipe",aliases=["s"],description="See recently deleted messages in the current channel.",brief="index", guild_only=True, usage='None')
    @commands.cooldown(5, 15, commands.BucketType.guild)
    async def snipe(self, ctx: commands.Context, limit: int = 1):
        if limit > self.snipe_limit:
            return await ctx.send(delete_after=5, embed=discord.Embed(color=normalcol, description=f"{self.warn} {ctx.author.mention}: The snipe limit is **3**, you can't snipe over this."))
        try:
            msgs: list[discord.Message] = self.deleted_msgs[ctx.channel.id][::-1][:limit]
            for msg in msgs:
                if msg == "Snipe Has Been Removed":
                    return await ctx.reply(delete_after=10, embed=discord.Embed(description=f"**{msg}**", color=normalcol))
                snipe_embed = discord.Embed(color=discord.Color.dark_gray(), timestamp = msg.created_at).set_author(name = msg.author, icon_url = msg.author.display_avatar if msg.author.display_avatar else None).set_footer(text=f"{limit}/{len(self.deleted_msgs[ctx.channel.id])} messages", icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
                if msg.content:
                    snipe_embed.description=msg.content
                if msg.attachments:
                    snipe_embed.set_image(url=msg.attachments[0].proxy_url)
            await ctx.send(embed=snipe_embed)

        except:
            return await ctx.send(delete_after=5, embed=discord.Embed(color=normalcol, description=f"🔎 {ctx.author.mention}: Nothing found in **message snipe**"))

    @commands.command(name="editsnipe",aliases=["es"],description="See recently edited messages in the current channel",brief="int", guild_only=True, usage='manage_messages')
    @commands.cooldown(4, 15, commands.BucketType.guild)
    @utils.guild_perms(manage_messages=True)
    async def editsnipe(self, ctx: commands.Context, limit: int = 1):
        if limit > self.snipe_limit:
            return await ctx.send(delete_after=5, embed=discord.Embed(color=normalcol, description=f"{self.warn} {ctx.author.mention}: The snipe limit is **3**, you can't snipe over this."))
        try:
            msgs = self.edited_msgs[ctx.channel.id][::-1][:limit]
            for msg in msgs:
                if msg == "Snipe Has Been Removed":
                    return await ctx.reply(delete_after=10, embed=discord.Embed(description=f"**{msg}**", color=normalcol))
                editsnipe_embed = discord.Embed(color=discord.Color.dark_gray(), timestamp = msg[0].edited_at).set_author(name = msg[0].author, icon_url = msg[0].author.display_avatar.url if msg[0].author.display_avatar else None).set_footer(text=f"{limit}/{len(self.edited_msgs[ctx.channel.id])} edits", icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
                if msg[0].content:
                    editsnipe_embed.description=msg[0].content
                if msg[0].attachments:
                    editsnipe_embed.set_image(url=msg[0].attachments[0].proxy_url)
            await ctx.send(embed=editsnipe_embed)

        except KeyError:
            return await ctx.send(delete_after=5, embed=discord.Embed(color=normalcol, description=f"🔎 {ctx.author.mention}: Nothing found in **edit snipe**"))
    
    @commands.command(
        usage = "manage_guild",
        description = "Convert text to speech",
        brief = 'speech',
        help = "```Syntax: tts (speech)\nExample: tts kyos is the best bot```"
    )
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def tts(self, ctx, *, text: str = "Kyos is the best bot"):
        mp3_fp = io.BytesIO()
        tts = gtts.gTTS(str(text), lang='en')
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return await ctx.reply(file=discord.File(mp3_fp, "kyos_TTS_msg.mp3")) 
    
    @commands.group(
        name="prefix",
        usage='manage_guild',
        help='```Example: prefix set -```',
        brief='subcommand or none to view current',
        description='View or change your servers command prefix.'
    )
    @commands.cooldown(1, 5, commands.BucketType.member)
    @commands.guild_only()
    async def prefix(self, ctx: commands.Context):
        if ctx.subcommand_passed is None:
            try:
                pref = self.bot.prefix_cache[ctx.guild.id]
            except KeyError:
                return await utils.send_error(ctx, f"No prefix found for this guild.") 
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: This server's current prefix is `{pref}`", color=discord.Color.dark_gray()))  
    
    @prefix.command(name='set', aliases=['new'], description='Set the servers prefix.', usage='manage_guild', help='```Syntax: prefix set (prefix)\nExample: prefix set -```')
    @commands.guild_only()
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.member)
    async def set(self, ctx: commands.Context, prefix: str):

        if len(prefix) > 5:
            return await utils.send_error(ctx, f"**prefix** cannot be longer than **5 characters**")
        
        await self.bot.update_prefix_cache(ctx.guild.id, prefix)
        return await utils.send_blurple(ctx, f"Successfully set command prefix to **{prefix}**")
    
    @commands.command(
        name='embedsteal', 
        aliases=['embedcode', 'ec', 'getembed'], 
        usage="```Syntax: embedsteal (message url)```",
        description='Receive the code for an embed', 
        brief='message url'
    )
    @commands.cooldown(1, 14, commands.BucketType.guild)
    @commands.guild_only()
    async def embedsteal(self, ctx, message_url):
        if not message_url:
            return await utils.send_error(ctx, f"Invalid **message url**")
        
        parts = [x for x in message_url.replace("/", " ").split() if len(x)]
        try:
            channel_id, message_id = [int(x) for x in parts[-2:]]
        except:
            return await utils.send_error(ctx, f"Invalid **message url**")

        guild = ctx.guild
        if len(parts) > 2:
            if parts[-3].lower() == "@me":
                guild = self.bot
            else:
                try:
                    guild = self.bot.get_guild(int(parts[-3]))
                except:
                    pass
        
        if not guild:
            guild = ctx.guild if ctx.guild else self.bot

        channel = guild.get_channel(channel_id)
        if not channel:
            return await utils.send_error(ctx, f"Invalid **message url**")
        
        try:
            message = await channel.fetch_message(message_id)
        except:
            return await utils.send_error(ctx, f"Invalid **message url**")

        if not message.embeds:
            return await utils.send_error(ctx, f"No **embeds** found on **[this message]({message.url})**")

        for index, embed in enumerate(message.embeds):
            embed_dict = embed.to_dict()
            parts = []

            if embed_dict.get("title"):
                parts.append(f"title: {embed_dict['title']}")

            if embed_dict.get("description"):
                parts.append(f"description: {embed_dict['description']}")

            if embed_dict.get("url"):
                parts.append(f"url: {embed_dict['url']}")

            if embed_dict.get("color"):
                color_hex = f"#{embed_dict['color']:06x}"
                parts.append(f"color: {color_hex} ")

            if embed_dict.get("footer"):
                footer = embed_dict['footer']
                parts.append(f"footer: {footer['text']}")
                if 'icon_url' in footer:
                    parts[-1] += f" && icon: {footer['icon_url']}"

            if embed_dict.get("image"):
                parts.append(f"image: {embed_dict['image']['url']}")

            if embed_dict.get("thumbnail"):
                parts.append(f"thumbnail: {embed_dict['thumbnail']['url']}")

            if embed_dict.get("author"):
                author = embed_dict['author']
                author_part = f"author: {author['name']}"
                if 'url' in author:
                    author_part += f" && url: {author['url']}"
                if 'icon_url' in author:
                    author_part += f" && icon: {author['icon_url']}"
                parts.append(author_part)

            for field in embed_dict.get("fields", []):
                field_part = f"field: {field['name']} && value: {field['value']} && inline: {'true' if field['inline'] else 'false'}"
                parts.append(field_part)

            params = "{embed}$v" + "$v".join(f"{{{p}}}" for p in parts)

            await utils.send_blurple(ctx, f"Successfully received the **embed code:**\n```{params}```")
    
    @prefix.group(name='self', aliases=['me', 'sp'], description='Self prefix commands', help='```Syntax: prefix self (subcommand)\nExample: prefix self ,,```', usage='premium', brief='subcommand')
    @utils.premium_only()
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def selfprefix_(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        
    @selfprefix_.command(name='view', aliases=['current', 'list'], description='View your current self prefix', brief='none', usage='premium', help='```Syntax: prefix self view```')
    @utils.premium_only()
    @commands.cooldown(1, 6, commands.BucketType.user)
    async def sp_view(self, ctx: commands.Context):
        db_find = await self.self_prefix_db.find_one({"user_id": ctx.author.id})
        if db_find is None:
            return await utils.send_error(ctx, f"You don't **currently** have a **self prefix.** run `prefix self set (prefix)` to set it!")
        return await utils.send_blurple(ctx, f"Your current **self prefix** is: `{db_find['prefix']}`")  
    
    @selfprefix_.command(name='set', description='Set your self prefix', brief='prefix', usage='premium', help='```Syntax: prefix self set (prefix)\nExample: prefix self set ,,```')
    @utils.premium_only()
    @commands.cooldown(1, 12, commands.BucketType.user)
    async def sp_set(self, ctx: commands.Context, prefix: str):
        if len(prefix) > 3:
            return await utils.send_error(ctx, f"**Self prefix** cannot **exceed** `3` characters")
        await self.self_prefix_db.update_one({"user_id": ctx.author.id}, {"$set": {"prefix": prefix}}, upsert=True)
        return await utils.send_blurple(ctx, f"Set your **self prefix** to `{prefix}`")
    
    @selfprefix_.command(name='remove', aliases=['rem', 'del', 'delete'], brief='none', usage='premium', help='```Syntax: prefix self remove```')
    @utils.premium_only()
    @commands.cooldown(1, 8, commands.BucketType.user)
    async def sp_reset(self, ctx: commands.Context):
        await self.self_prefix_db.delete_many({"user_id": ctx.author.id})
        return await utils.send_blurple(ctx, f"Deleted your **self prefix**")

    @commands.command(name='kyoswipe', description=f"Wipe a db collection.", hidden=True)
    @commands.guild_only()
    @commands.is_owner()
    async def kyos_db_wipe(self, ctx, collection: str):
        try:
            collectiontowipe = db[collection]
            collectiontowipe.delete_many({})
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Successfully wiped every entry in the `{collection}` collection!", color=discord.Color.brand_red()))
        except Exception as e:
            return
    
async def setup(bot): 
    await bot.add_cog(snipe(bot))
