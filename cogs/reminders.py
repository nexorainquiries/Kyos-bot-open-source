import discord, asyncio, kyos_core.utils as util, kyos_core.confirm as cop_is_gae, kyos_core.utils as utils
from discord.ext import commands
from discord.ext.commands import BucketType
from typing import List
from datetime import datetime
from io import BytesIO
from kyos import bot
from datetime import timedelta
from _db_initiator import db
from discord.ext import tasks




import humanfriendly
class reminders(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.temprole_cache = {}
        self.reminders_db = db['reminders']
        self.penalty = self.bot.an_penalty 
        self.cache = self.bot.an_cache
        self.events = self.bot.an_events
    
    async def cog_load(self):
        self.check_reminders.start()
        self.check_temproles.start()
        
    async def cog_unload(self):
        self.check_reminders.stop()
        self.check_temproles.stop()

    def _get_reminder_limit(self, user_id: int) -> int:
        pc = getattr(self.bot, "prem_cache", {})
        if user_id in pc.get("premium_users_tier_3", set()):
            return 5
        if user_id in pc.get("premium_users_tier_2", set()):
            return 3
        if user_id in pc.get("premium_users_tier_1", set()):
            return 2
        return 1

    @tasks.loop(minutes=1)
    async def check_temproles(self):
        current_time = datetime.now()
        to_remove = []

        for cache_key, data in self.temprole_cache.items():
            if data["remove_at"] <= current_time:
                guild = self.bot.get_guild(data["guild_id"])
                if guild is None:
                    to_remove.append(cache_key)
                    continue

                member = guild.get_member(data["member_id"])
                role = guild.get_role(data["role_id"])

                if member and role:
                    await member.remove_roles(role, reason="Temporary role duration expired")
                
                to_remove.append(cache_key)

        for cache_key in to_remove:
            del self.temprole_cache[cache_key]

    @check_temproles.before_loop
    async def before_check_temproles(self):
        await self.bot.wait_until_ready()
            
    def is_whitelisted_or_admin(self, ctx, guild_id):
        if guild_id not in self.penalty:
            return True

        whitelisted = self.penalty[guild_id].get('whitelisted', [])
        admins = self.penalty[guild_id].get('admins', [])
        if ctx.author.id in whitelisted or ctx.author.id in admins:
            return True
        return False


    @commands.command(name="temprole", description="Give a user a role for a limited time", aliases=["temporaryrole", "timedrole"])
    @commands.guild_only()
    @utils.guild_perms(manage_roles=True)
    async def temprole(self, ctx, member: discord.Member, role: discord.Role, duration: str):
        
        if (
                await utils.an_dangerous_role(role)
                and ctx.author.id != ctx.guild.owner_id
                and not self.is_whitelisted_or_admin(ctx, ctx.guild.id)
            ):
                fetch_data = self.cache.get(ctx.guild.id)
                if fetch_data:
                    check = fetch_data.get("permissions", {})
                    if check.get("command") and check.get("status"):
                        return await utils.send_error(
                            ctx,
                            "You aren't allowed to **grant roles** with **dangerous permissions** due to this server's antinuke settings."
                        )
                        
        seconds = humanfriendly.parse_timespan(duration)
        await member.add_roles(role, reason=f"Temporary role assigned by {ctx.author} for {duration}")
        
        cache_key = f"{member.id}_{role.id}"
        self.temprole_cache[cache_key] = {
            "member_id": member.id,
            "role_id": role.id,
            "guild_id": ctx.guild.id,
            "remove_at": datetime.now() + timedelta(seconds=seconds)
        }

        await utils.send_blurple(ctx, f"Added {role.mention} to {member.mention} for {duration}.")

        

    @commands.hybrid_group(aliases=['reminders'], description='All commands related to the Kyos reminders module')
    @commands.guild_only()
    @commands.cooldown(1, 6)
    async def reminder(self, ctx):
        if ctx.invoked_subcommand is None:
            cursor = self.reminders_db.find({"user_id": ctx.author.id}).sort("reminder_time", 1)
            reminders = [doc async for doc in cursor]

            if not reminders:
                return await utils.send_error(ctx, "You **don't** have any active reminders.")

            lines = [
                f"• **#{r['reminder_id']}** – {r['description']} "
                f"({discord.utils.format_dt(r['reminder_time'], style='R')})"
                for r in reminders
            ]
            await utils.send_blurple(ctx, "\n".join(lines))
        
    @reminder.command(name="add", aliases=["new"], description="Set a new reminder")
    async def add(self, ctx, duration: str, *, description: str):
        """Set a reminder, up to your tier’s limit, avoiding duplicate timestamps."""
        user_id = ctx.author.id
        # how many does this user already have?
        existing_count = await self.reminders_db.count_documents({"user_id": user_id})
        limit = self._get_reminder_limit(user_id)

        if existing_count >= limit:
            return await utils.send_error(
                ctx,
                f"You’re limited to **{limit}** concurrent reminder"
                f"{'s' if limit>1 else ''}. "
                "Upgrade to bump your allowance: <https://docs.kyosbot.xyz/premium>"
            )

        seconds = humanfriendly.parse_timespan(duration)
        reminder_time = datetime.now() + timedelta(seconds=seconds)

        while await self.reminders_db.find_one({
            "user_id": user_id,
            "reminder_time": reminder_time
        }):
            reminder_time += timedelta(seconds=1)

        # assign a new I
        reminder_id = int(await self.reminders_db.count_documents({})) + 1

        # insert
        await self.reminders_db.insert_one({
            "reminder_id": reminder_id,
            "user_id": user_id,
            "channel_id": ctx.channel.id,
            "reminder_time": reminder_time,
            "description": description
        })

        await ctx.send(
            f"i will remind you **{discord.utils.format_dt(reminder_time, style='R')}** "
        )
        
    @reminder.command(name="remove", aliases=["cancel", "deactivate"])
    async def remove(self, ctx, reminder_id: int | None = None):
        query = {"user_id": ctx.author.id}
        if reminder_id:
            query["reminder_id"] = reminder_id

        result = await self.reminders_db.delete_many(query)
        if result.deleted_count:
            await utils.send_blurple(ctx, f"Deleted **{result.deleted_count}** {"reminder" if result.deleted_count == 1 else "reminders"}")
        else:
            await ctx.send(embed=discord.Embed(
            description=f"🔎 {ctx.author.mention}: No **reminders** found for you",
            color=discord.Color.dark_gray()))
        
    @tasks.loop(seconds=60)
    async def check_reminders(self):
        current_time = datetime.now()
        reminders = self.reminders_db.find({})
        
        for reminder in await reminders.to_list(length=99):
            if reminder['reminder_time'] < current_time:
                user = self.bot.get_user(reminder["user_id"])
                description = reminder["description"]
                reminder_id = reminder["reminder_id"]
                timee = reminder["reminder_time"]
                
                if user:
                    try:
                        view = discord.ui.View()
                        view.add_item(discord.ui.Button(label="kyos reminders", disabled=True, style=discord.ButtonStyle.grey))
                        await user.send(embed=discord.Embed(description=f":alarm_clock: {user.mention}: Here's your reminder for: **{description}** ({discord.utils.format_dt(timee)})"), view=view)
                        await self.reminders_db.delete_one({"reminder_id": reminder_id})
                        return
                    except Exception as e:
                        await self.reminders_db.delete_one({"reminder_id": reminder_id});pass;return
    
    @check_reminders.before_loop
    async def before_check_reminders(self):
        await self.bot.wait_until_ready()

async def setup(bot): 
   await bot.add_cog(reminders(bot))