from datetime import datetime, timedelta
from pymongo import MongoClient
import discord
from discord.ext import commands, tasks
from collections import defaultdict
from _db_initiator import db
import pytz
import humanfriendly
import contextlib
import numpy as np
import io
import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend

import matplotlib.pyplot as plt
from helpers.context import Context
import kyos_core.utils as utils
import typing
from functools import wraps

analytics = db["analytics"]
analytics.create_index("guild_id", unique=True)

def data_access_required():
    def decorator(func):
        @wraps(func)
        async def wrapper(self, ctx, *args, **kwargs):
            guild_data_access = self.data_acc_cache.get(ctx.guild.id)
            if not guild_data_access:
                await ctx.send(embed=discord.Embed(description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: The **analytics** module is an exclusive, separate module only obtainable through our **[support server](https://discord.gg/h3sUxstPJW)**", color=discord.Color.dark_gray()))
                return  
            return await func(self, ctx, *args, **kwargs)
        return wrapper
    return decorator

class Analytics(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.voice_sessions = {}
        self._cd = commands.CooldownMapping.from_cooldown(3, 7, commands.BucketType.guild)

        self.dbb = db['guilds']
        self.data_acc_cache = {}
    
    async def cog_load(self):
        self.data_acc_cache = {guild['guild_id']: guild.get('data_acc', False) for guild in await self.dbb.find({}).to_list(length=None)}
        await self.cleanup_inactive_guilds()
    
    async def cog_unload(self):
        self.data_acess.stop()
        
    @commands.command()
    @commands.is_owner()
    async def dat(self, ctx, guild_id):
        await self.dbb.update_one({"guild_id": int(guild_id)}, {"$set": {"data_acc": True}})
        self.data_acc_cache[int(guild_id)] = True
        return await ctx.send("done")
    
    @tasks.loop(minutes=30)
    async def data_acess(self):
        await self.bot.wait_until_ready()
        async for guild in self.dbb.find({}):
            g = self.bot.get_guild(guild.get("guild_id"))
            if g and guild.get("data_acc", False):
                self.data_acc_cache[guild.get("guild_id")] = guild.get("data_acc", False)
                
    def get_ratelimit(self, message: discord.Message) -> typing.Optional[int]:

        bucket = self._cd.get_bucket(message)
        return bucket.update_rate_limit()
        
    async def update_guild_data(self, guild_id, update_data):
        await analytics.update_one(
            {"guild_id": guild_id},
            {"$setOnInsert": {"guild_id": guild_id}, "$push": update_data},
            upsert=True
        )
    
    async def fetch_guild_data(self, guild_id, days):
        guild_data = await analytics.find_one({"guild_id": guild_id})
        if not guild_data:
            return None
        
        threshold_time = datetime.now() - timedelta(days=days)
        
        def count_events(events, key):
            counts = defaultdict(int)
            for event in events:
                if event["timestamp"] >= threshold_time:
                    counts[event[key]] += 1
            return counts
        
        return {
            "messages": count_events(guild_data.get("messages", []), "timestamp"),
            "reactions": count_events(guild_data.get("reactions", []), "timestamp"),
            "voice_activity": count_events(guild_data.get("voice_activity", []), "timestamp"),
        }
        
    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        """Remove data of a deleted channel from the database."""
        if channel.guild.id in self.data_acc_cache and self.data_acc_cache.get(channel.guild.id):
            await analytics.update_one(
                {"guild_id": channel.guild.id},
                {
                    "$pull": {
                        "messages": {"channel_id": channel.id},
                        "reactions": {"channel_id": channel.id},
                        "voice_activity": {"channel_id": channel.id},
                    }
                }
            )

    
        

    async def cleanup_inactive_guilds(self):
        guild_ids = {guild.id for guild in self.bot.guilds}
        await analytics.delete_many({"guild_id": {"$nin": list(guild_ids)}})

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        """Remove data of a member when they leave the guild."""
        if member.guild.id in self.data_acc_cache and self.data_acc_cache.get(member.guild.id):
            await analytics.update_one(
                {"guild_id": member.guild.id},
                {
                    "$pull": {
                        "messages": {"user_id": member.id},
                        "reactions": {"user_id": member.id},
                        "voice_activity": {"user_id": member.id},
                    }
                }
            )


    @commands.Cog.listener()
    async def on_reaction_add(self, reaction, user):
        if user.bot:
            return
        
        if reaction.message.guild.id in self.data_acc_cache and self.data_acc_cache.get(reaction.message.guild.id):
            await self.update_guild_data(reaction.message.guild.id, {
                "reactions": {
                    "user_id": user.id,
                    "emoji": str(reaction.emoji),
                    "channel_id": reaction.message.channel.id,
                    "message_id": reaction.message.id,
                    "timestamp": datetime.now()
                }
            })

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return
        
        ratelimit = self.get_ratelimit(message)
        if ratelimit is not None:
            return
        
        if any(message.content.startswith(prefix) for prefix in await self.bot.get_prefix(message)):
            return
        
        if message.guild.id in self.data_acc_cache and self.data_acc_cache.get(message.guild.id):
            await self.update_guild_data(message.guild.id, {
                "messages": {
                    "user_id": message.author.id,
                    "channel_id": message.channel.id,
                    "timestamp": datetime.now()
                }
            })

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        guild_id = member.guild.id
        user_id = member.id
        now = datetime.now()
        if not member.guild.id in self.data_acc_cache or not self.data_acc_cache.get(member.guild.id, False):
            return

        if before.channel is None and after.channel is not None:
            self.voice_sessions[user_id] = now
            await self.update_guild_data(member.guild.id, {
                "voice_activity": {
                    "user_id": member.id,
                    "channel_id": after.channel.id,
                    "action": "join",
                    "timestamp": datetime.now()
                }
            })
        elif before.channel is not None and after.channel is None:
            if user_id in self.voice_sessions:
                duration = (now - self.voice_sessions[user_id]).total_seconds()
                del self.voice_sessions[user_id]
                
                await self.update_guild_data(guild_id, {
                    "voice_duration": {
                        "user_id": user_id,
                        "channel_id": before.channel.id,
                        "duration": duration,
                        "timestamp": now
                    }
                })
            await self.update_guild_data(member.guild.id, {
                "voice_activity": {
                    "user_id": member.id,
                    "channel_id": before.channel.id,
                    "action": "leave",
                    "timestamp": datetime.now()
                }
            })
            

    async def calculate_percentage_increase(self, old_data, new_data):
        if old_data == 0:
            return 0  
        return ((new_data - old_data) / old_data) * 100


    @commands.group(name="analytics", invoke_without_command=True, description='View your server\'s analytical data through complex algorithms', brief='none', usage='manage server', help='```Syntax: analytics (subcommand)\nExample: analytics deepscan 7d```')
    @data_access_required()
    async def analytics(self, ctx):
        msg = await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: Accumulating data through **complex** algorithms...", color=discord.Color.dark_gray()))
        async with ctx.typing():
            try:
                guild_data = await analytics.find_one({"guild_id": ctx.guild.id})
        
                if not guild_data:
                    with contextlib.suppress(discord.HTTPException):
                        await msg.delete()
                    return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No data found for this server", color=discord.Color.dark_gray()))
                    
                
                msg = await msg.edit(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: **Indexing** data and calculating...", color=discord.Color.dark_gray()))

                reactions_data = guild_data.get("reactions", [])
                messages_data = guild_data.get("messages", [])
                voice_data = guild_data.get("voice_activity", [])

                current_time = datetime.now()

                def get_event_count(events, threshold_time):
                    count = 0
                    for event in events:
                        if event["timestamp"] >= threshold_time:
                            count += 1
                    return count

                all_time_count = {
                    "reactions": get_event_count(reactions_data, datetime.min),
                    "messages": get_event_count(messages_data, datetime.min),
                    "voice_activity": get_event_count(voice_data, datetime.min)
                }

                reactions_last_7_days = get_event_count(reactions_data, current_time - timedelta(days=7))
                reactions_last_24_hours = get_event_count(reactions_data, current_time - timedelta(days=1))

                messages_last_7_days = get_event_count(messages_data, current_time - timedelta(days=7))
                messages_last_24_hours = get_event_count(messages_data, current_time - timedelta(days=1))

                voice_last_7_days = get_event_count(voice_data, current_time - timedelta(days=7))
                voice_last_24_hours = get_event_count(voice_data, current_time - timedelta(days=1))

                
                reactions_7_days_pct = await self.calculate_percentage_increase(all_time_count["reactions"], reactions_last_7_days)
                reactions_24_hours_pct = await self.calculate_percentage_increase(all_time_count["reactions"], reactions_last_24_hours)

                messages_7_days_pct = await self.calculate_percentage_increase(all_time_count["messages"], messages_last_7_days)
                messages_24_hours_pct = await self.calculate_percentage_increase(all_time_count["messages"], messages_last_24_hours)

                voice_7_days_pct = await self.calculate_percentage_increase(all_time_count["voice_activity"], voice_last_7_days)
                voice_24_hours_pct = await self.calculate_percentage_increase(all_time_count["voice_activity"], voice_last_24_hours)


                total_activity = (
                    all_time_count["messages"] +
                    all_time_count["reactions"] +
                    all_time_count["voice_activity"]
                )

                def calculate_percentage(value, total):
                    return (value / total) * 100 if total > 0 else 0

                percentages = {
                    "messages": calculate_percentage(all_time_count["messages"], total_activity),
                    "reactions": calculate_percentage(all_time_count["reactions"], total_activity),
                    "voice_activity": calculate_percentage(all_time_count["voice_activity"], total_activity),
                }


                embed = discord.Embed(title=f"Analytics in {ctx.guild.name}", color=discord.Color.dark_gray())
                
                embed.add_field(
                    name="Reactions",
                    value=(f"> **All-Time:** {all_time_count['reactions']} reactions (**{percentages['reactions']:.2f}%** of total)\n"
                        f"> **Last 7 Days:** {reactions_last_7_days} reactions (Increase: {reactions_7_days_pct:.2f}%)\n"
                        f"> **Last 24 Hours:** {reactions_last_24_hours} reactions (Increase: {reactions_24_hours_pct:.2f}%)"),
                    inline=False
                )
                
                embed.add_field(
                    name="Messages",
                    value=(f"> **All-Time:** {all_time_count['messages']} messages (**{percentages['messages']:.2f}%** of total)\n"
                        f"> **Last 7 Days:** {messages_last_7_days} messages (Increase: {messages_7_days_pct:.2f}%)\n"
                        f"> **Last 24 Hours:** {messages_last_24_hours} messages (Increase: {messages_24_hours_pct:.2f}%)"),
                    inline=False
                )

                embed.add_field(
                    name="Voice Activity",
                    value=(f"> **All-Time:** {all_time_count['voice_activity']} voice activities (**{percentages['voice_activity']:.2f}%** of total)\n"
                        f"> **Last 7 Days:** {voice_last_7_days} voice activities (Increase: {voice_7_days_pct:.2f}%)\n"
                        f"> **Last 24 Hours:** {voice_last_24_hours} voice activities (Increase: {voice_24_hours_pct:.2f}%)"),
                    inline=False
                )
                await msg.delete()
                await ctx.send(embed=embed)
            except Exception as e:
                raise commands.errors.CommandInvokeError()


    @analytics.command(name="view", description="View specific analytics data", usage="analytics view (type)", help='```Syntax: analytics view (type)\nExample: analytics view messages```')
    @data_access_required()
    async def analytics_view(self, ctx, data_type: str):
        try:
            valid_types = ["messages", "reactions", "voice"]
            if data_type not in valid_types:
                return await ctx.send(f"Invalid type! Choose from: {', '.join(valid_types)}")

            guild_data = await analytics.find_one({"guild_id": ctx.guild.id})
            if not guild_data:
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No data found for this server", color=discord.Color.dark_gray()))
            
            reactions_data = guild_data.get("reactions", [])
            messages_data = guild_data.get("messages", [])
            voice_data = guild_data.get("voice_activity", [])
            
            def get_event_count(events, threshold_time):
                return sum(1 for event in events if event["timestamp"] >= threshold_time)

            all_time_count = {
                "reactions": get_event_count(reactions_data, datetime.min),
                "messages": get_event_count(messages_data, datetime.min),
                "voice": get_event_count(voice_data, datetime.min)
            }
            
            total_activity = sum(all_time_count.values())

            def calculate_percentage(value, total):
                return (value / total) * 100 if total > 0 else 0

            percentages = {
                "messages": calculate_percentage(all_time_count["messages"], total_activity),
                "reactions": calculate_percentage(all_time_count["reactions"], total_activity),
                "voice": calculate_percentage(all_time_count["voice"], total_activity),
            }

            embed = discord.Embed(
                description=(
                    f"<:a_graph:1350215186216124416> {ctx.author.mention}: "
                    f"**{data_type.title()}** {'is' if not data_type.endswith('s') else 'are'} **{percentages[data_type]:.2f}%** of "
                    f"**{ctx.guild.name}'s** activity with **{all_time_count[data_type]} actions!**"
                ),
                color=discord.Color.dark_gray()
            )
            await ctx.send(embed=embed)

        except Exception as e:
            raise commands.errors.CommandInvokeError()
    
    @analytics.command(name="activity", description='View activity in a certain timeframe', brief='timeframe', usage='manage server', help='```Syntax: analytics activity (timeframe)\nExample: analytics activity 7d```')
    @data_access_required()
    async def analytics_activity(self, ctx, timeframe: str = '7d'):
        if not timeframe.endswith(('d', 'w', 'm')):
            return await utils.send_issue(ctx, f"Invalid **time formatting** - use timeframes such `1w` `2d` `50m`")
        
        
        time_amount = int(timeframe[:-1])
        unit = timeframe[-1]
        endfix = ""
        if unit == 'd':
            delta = timedelta(days=time_amount)
            endfix = "days"
        elif unit == 'w':
            delta = timedelta(weeks=time_amount)
            endfix = "weeks"
        elif unit == 'm':
            delta = timedelta(days=time_amount * 30)
            endfix = "months"
        else:
            return await ctx.send("Invalid timeframe unit!")
        msg = await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: Gathering data for the past **{time_amount} {endfix}...**", color=discord.Color.dark_gray()))

        
        async with ctx.typing():
            try:
                guild_data = await analytics.find_one({"guild_id": ctx.guild.id})
                if not guild_data:
                    return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No data found for this server", color=discord.Color.dark_gray()))
                
                msg = await msg.edit(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: **Indexing** data and calculating...", color=discord.Color.dark_gray()))
                threshold_time = datetime.now() - delta
                
                def count_events(events, key):
                    counts = defaultdict(int)
                    for event in events:
                        if event["timestamp"] >= threshold_time:
                            counts[event[key]] += 1
                    return counts
                
                user_activity = count_events(guild_data.get("messages", []) + guild_data.get("reactions", []) + guild_data.get("voice_activity", []), "user_id")
                text_channel_activity = count_events(guild_data.get("messages", []), "channel_id")
                voice_channel_activity = count_events(guild_data.get("voice_activity", []), "channel_id")
                
                top_users = sorted(user_activity.items(), key=lambda x: x[1], reverse=True)[:5]
                top_text_channels = sorted(text_channel_activity.items(), key=lambda x: x[1], reverse=True)[:5]
                top_voice_channels = sorted(voice_channel_activity.items(), key=lambda x: x[1], reverse=True)[:5]
                
                embed = discord.Embed(title=f"Analytics - Past {time_amount} {endfix}", color=discord.Color.dark_gray())
                
                embed.add_field(name="🏆 Most Active Users", value="\n".join([f"> <@{uid}>: {count} actions" for uid, count in top_users]) or "No data", inline=False)
                embed.add_field(name="💬 Most Active Text Channels", value="\n".join([f"> <#{cid}>: {count} messages" for cid, count in top_text_channels]) or "No data", inline=False)
                embed.add_field(name="🎤 Most Active Voice Channels", value="\n".join([f"> <#{cid}>: {count} voice joins" for cid, count in top_voice_channels]) or "No data", inline=False)
                
            
                fig, ax = plt.subplots(figsize=(6, 4))
                
                categories = ["Messages", "Reactions", "Voice Activity"]
                values = [
                    sum(text_channel_activity.values()),
                    sum(user_activity.values()),
                    sum(voice_channel_activity.values())
                ]
                
                ax.bar(categories, values, color=["black", "gray", "purple"])
                ax.set_ylabel("Total Activity Count")
                ax.set_title(f"Server Activity - {time_amount} {endfix}")
                img_buffer = io.BytesIO()
                plt.savefig(img_buffer, format="jpg", bbox_inches="tight")
                img_buffer.seek(0)

                file = discord.File(img_buffer, filename="analytics.jpg")
                embed.set_image(url="attachment://analytics.jpg")

                await msg.delete()
                await ctx.send(embed=embed, file=file)
            except Exception as e:
                await ctx.send(f"An error occurred: {str(e)}")

    
        
    @analytics.command(name="leaderboard", aliases=['lb'], description='View the activity leaderboard',help='```Syntax: analytics leaderboard\nExample: analytics leaderboard```')
    @data_access_required()
    async def activity_leaderboard(self, ctx: Context):
        try:
            guild_data = await analytics.find_one({"guild_id": ctx.guild.id})
            if not guild_data:
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No data found for this server", color=discord.Color.dark_gray()))
            
            user_activity = defaultdict(float)
            
            for msg in guild_data.get("messages", []):
                user_activity[msg["user_id"]] += 1
            for react in guild_data.get("reactions", []):
                user_activity[react["user_id"]] += 0.5  
            for voice in guild_data.get("voice_duration", []):
                user_activity[voice["user_id"]] += voice["duration"] / 60  
            
            top_users = sorted(user_activity.items(), key=lambda x: x[1], reverse=True)[:10]
            ls = [f"**{self.bot.get_user(user_id).name}** with a score of **{score:.0f}**" for rank, (user_id, score) in enumerate(top_users)] 
            embed = discord.Embed(title="Activity Leaderboard", description='\n'.join(ls), color=discord.Color.dark_gray())
            
            
            await ctx.paginate(embed)
        except Exception as e:
            raise commands.errors.CheckFailure()
    
       
            
    @analytics.command(name="voicedurations", aliases=['vd'], description='View the voice channel activity in your server', usage='manage server', brief='none', help='```Syntax: analytics voicedurations```')
    @data_access_required()
    async def voice_durations(self, ctx: Context):
        guild_data = await analytics.find_one({"guild_id": ctx.guild.id})
        if not guild_data:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No data found for this server", color=discord.Color.dark_gray()))
        
        durations = defaultdict(float)
        for voice in guild_data.get("voice_duration", []):
            durations[voice["user_id"]] += voice["duration"] / 60  
        
        top_users = sorted(durations.items(), key=lambda x: x[1], reverse=True)
        ls = [f"<@{user_id}> - {humanfriendly.format_timespan(minutes * 60)}" for rank, (user_id, minutes) in enumerate(top_users)] 
        embed = discord.Embed(title="Voice Channel Durations", description='\n'.join(ls), color=discord.Color.dark_gray())
        await ctx.paginate(embed)




    @analytics.command(name="deepscan", aliases=['dp', 'detailed'], description='Get a deep insight to your server\'s performance', usage='manage server', brief='timeframe', help='```Syntax: analytics deepscan (timeframe)\nExample: analytics deepscan 7d```')
    @data_access_required()
    async def analytics_detailed(self, ctx, timeframe: str = '7d'):
        if not timeframe.endswith(('d', 'h')):
            return await utils.send_issue(ctx, f"Invalid **timeframe** formatting - use things like `1h` `2d` `3w`")

        time_amount = int(timeframe[:-1])
        unit = timeframe[-1]

        if unit == 'd':
            delta = timedelta(days=time_amount)
            time_label = f"{time_amount} day(s)"
        elif unit == 'h':
            delta = timedelta(hours=time_amount)
            time_label = f"{time_amount} hour(s)"
        else:
            return await ctx.send("Invalid timeframe unit!")

        msg = await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: **Indexing** server analytics...", color=discord.Color.dark_gray()))

        async with ctx.typing():
            guild_data = await analytics.find_one({"guild_id": ctx.guild.id})
            if not guild_data:
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No data found for this server...", color=discord.Color.dark_gray()))

            start = datetime.now()
            threshold_time = datetime.now() - delta
            timezone = pytz.timezone("Europe/London")  

            messages = guild_data.get("messages", [])
            reactions = guild_data.get("reactions", [])
            voice = guild_data.get("voice_activity", [])

            await msg.edit(embed=discord.Embed(description=f"📊 {ctx.author.mention}: **Processing** activity data...", color=discord.Color.dark_gray()))

            def format_time_range(timestamp):
                return int(timestamp.timestamp())

            def group_by_hour(events):
                grouped = defaultdict(int)
                for event in events:
                    event_time = event["timestamp"]
                    if event_time >= threshold_time:
                        time_label = format_time_range(event_time)
                        grouped[time_label] += 1
                return grouped

            messages_grouped = group_by_hour(messages)
            reactions_grouped = group_by_hour(reactions)
            voice_grouped = group_by_hour(voice)

            combined_activity = defaultdict(int)
            for time_range in set(messages_grouped) | set(reactions_grouped) | set(voice_grouped):
                combined_activity[time_range] = (
                    messages_grouped.get(time_range, 0) +
                    reactions_grouped.get(time_range, 0) +
                    voice_grouped.get(time_range, 0)
                )

            if not combined_activity:
                return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: Unable to **index** sufficient activity", color=discord.Color.dark_gray()))
            
            most_active_time = max(combined_activity, key=combined_activity.get)
            most_active_index = list(combined_activity.keys()).index(most_active_time)

            sorted_times = sorted(combined_activity.keys())
            start_time = sorted_times[max(most_active_index - 1, 0)]
            end_time = sorted_times[min(most_active_index + 1, len(sorted_times) - 1)]

            most_active_range = f"<t:{start_time}:t> - <t:{end_time}:t>"

            top_active_times = sorted(combined_activity.items(), key=lambda x: x[1], reverse=True)[:3]
            top_time_list = "\n".join([f"<t:{time[0]}:t> → {time[1]} actions" for time in top_active_times])

            end = datetime.now()
            dif = end - start
            dif_millis = f"{dif.microseconds / 1000:,}"
            embed = discord.Embed(
                title="Analytics DeepScan",
                description=f"**{ctx.guild.name}'s** most active timeframe was {most_active_range}",
                color=discord.Color.blurple()
            )
            embed.add_field(
                name="<:clock:1349324914762448956> Hour Activity",
                value=f"{top_time_list}",
                inline=True
            )
            embed.add_field(
                name="<:a_graph:1350215186216124416> Total Breakdown",
                value=f"💬 **Messages:** `{len(messages)}`\n"
                    f"📩 **Reactions:** `{len(reactions)}`\n"
                    f"🔊 **Voice Activity:** `{len(voice)}`",
                inline=True
            )

            fig, ax = plt.subplots(figsize=(8, 4))
            times = list(combined_activity.keys())
            counts = list(combined_activity.values())

            times_normal = [datetime.fromtimestamp(ts) for ts in times]

            ax.bar(times_normal, counts, color="#454A7E") 
            ax.set_xlabel("Time")
            ax.set_ylabel("Activity Count")
            ax.set_title(f"{ctx.guild.name}'s Activity Scan")
            ax.tick_params(axis='x', rotation=45)
            plt.grid(axis='y', linestyle='--', alpha=0.7)
            plt.tight_layout()

            img_buffer = io.BytesIO()
            plt.savefig(img_buffer, format='png')
            img_buffer.seek(0)
            plt.close()

            file = discord.File(img_buffer, filename="kyos_activity_graph.png")
            embed.set_image(url="attachment://kyos_activity_graph.png")
            embed.set_footer(text=f"Took {dif_millis}ms")

            await msg.delete()
            await ctx.send(embed=embed, file=file)

async def setup(bot):
    await bot.add_cog(Analytics(bot)) 