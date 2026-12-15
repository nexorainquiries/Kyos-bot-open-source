import discord
from discord.ext import commands
import datetime
import random
import asyncio
from _db_initiator import db
import kyos_core.utils as utils
from helpers.context import Context
import json

PRESET_WORKOUTS = [
    "Kickboxing",
    "Indoor Walking",
    "Outdoor Walking",
    "Hiking",
    "Run Outdoor",
    "Run Indoor",
    "Cycling",
    "Swimming",
    "Strength Training",
    "Yoga",
    "Pilates",
    "Rowing",
    "Jump Rope"
]


class WorkoutListView(discord.ui.View):
    def __init__(self, ctx):
        super().__init__(timeout=60)  
        self.ctx = ctx

    @discord.ui.button(label="Show Available Workouts", style=discord.ButtonStyle.green, emoji="📜")
    async def show_workouts(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.id == self.ctx.author.id:
            return await interaction.response.send_message("⚠️ This button is not for you!", ephemeral=True)
        
        preset_workouts_text = "\n".join(f"- {w}" for w in PRESET_WORKOUTS)
        embed = discord.Embed(
            title="🏋️‍♂️ Available Workouts",
            description=preset_workouts_text,
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)  

class Fitness(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.fitness_db = db["fitness_profiles"] 
        self.active_workouts = {} 

    async def get_profile(self, user_id: int):
        profile = await self.fitness_db.find_one({"user_id": user_id})
        if not profile:
            profile = {
                "user_id": user_id,
                "steps": 0,
                "step_history": [],
                "workouts": [],
                "location": None
            }
            await self.fitness_db.insert_one(profile)
        return profile

    @commands.hybrid_group(name="fitness", aliases=['fit', 'health'], description="Track your fitness all through kyos", help='```Syntax: fitness (subcommand)\nExample: fitness profile @kk.apo```', brief='subcommand', usage='none')
    @commands.cooldown(3, 9, commands.BucketType.member)
    async def fitness(self, ctx):
        if ctx.invoked_subcommand is None:
            await ctx.send_help(ctx.command)

    @fitness.command(name="profile", aliases=['prof', 'p'], description="View your fitness stats.", help='```Syntax: fitness profile (member)\nExample: fitness profile @kk.apo```', brief='none', usage='none')
    async def profile(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        """Display user's fitness stats."""
        profile = await self.get_profile(member.id)
        today = datetime.datetime.utcnow().date().isoformat()  
        last_7_days = sum(entry["steps"] for entry in profile["step_history"] if (datetime.date.fromisoformat(entry["date"]) >= datetime.datetime.utcnow().date() - datetime.timedelta(days=7)))

        embed = discord.Embed(
            title=f"{ctx.author.display_name}'s Fitness Profile",
            color=discord.Color.dark_gray()
        )
        embed.add_field(name="📊 Total Steps", value=f"{profile['steps']:,}", inline=False)
        embed.add_field(name="🚶‍♂️ Steps Today", value=f"{profile['step_history'][-1]['steps'] if profile['step_history'] else 0:,}", inline=True)
        embed.add_field(name="📅 Last 7 Days", value=f"{last_7_days:,}", inline=True)
        embed.add_field(name="🏋️‍♂️ Workouts Logged", value=f"{len(profile['workouts'])}", inline=False)
        embed.set_footer(text="⚠️ Data is estimated and may not be 100% accurate")

        await ctx.send(embed=embed)

    @fitness.command(name="workoutlist", aliases=['wl'], description="View your workout history and available workouts.", help='```Syntax: fitness workoutlist\nExample: fitness workoutlist```', brief='none', usage='none')
    async def workout_list(self, ctx: Context):
        profile = await self.get_profile(ctx.author.id)

        if profile["workouts"]:
            user_workouts_text = "\n".join(
                f"**{w['type']}** - {w['duration']} min, {w['steps_estimated']} steps"
                for w in profile["workouts"][-5:]
            )
        else:
            user_workouts_text = "*No workouts logged yet!*"

        embed = discord.Embed(
            title="🏋️‍♂️ Workout List",
            color=discord.Color.dark_gray(),
            description=user_workouts_text
        )

        view = WorkoutListView(ctx=ctx)
        await ctx.paginate(embed)
        await ctx.send(view=view)


    @fitness.command(name="start", description="Start a workout session.", brief='none', help='```Syntax: fitness start (workout_type)\nExample: fitness start Kickboxing```', usage='none')
    async def start_workout(self, ctx, *, workout_type: str):
        if ctx.author.id in self.active_workouts:
            return await ctx.send("⚠️ You already have an active workout!")

        if workout_type.lower() not in [w.lower() for w in PRESET_WORKOUTS]:
            return await ctx.send(f"⚠️ Invalid workout type! Use `{ctx.prefix}fitness workoutlist` to see available options.")

        self.active_workouts[ctx.author.id] = {
            "start_time": datetime.datetime.utcnow(),
            "type": workout_type.title()
        }
        await utils.send_blurple(ctx, f"Started **new workout** session: **{workout_type.title()}** - use `{ctx.prefix}fitness stop` to conclude it!") 

    @fitness.command(name="stop", description="Stop your workout session.", aliases=['end', 'finish'], help='```Syntax: fitness stop\nExample: fitness stop```', brief='none', usage='none')
    async def stop_workout(self, ctx):
        workout = self.active_workouts.pop(ctx.author.id, None)
        if not workout:
            return await ctx.send("⚠️ You don't have an active workout!")

        duration = (datetime.datetime.utcnow() - workout["start_time"]).total_seconds()
        minutes = round(duration / 60, 2)
        estimated_calories = round(minutes * random.uniform(5, 10), 2)  
        estimated_steps = int(minutes * random.uniform(80, 120))

        profile = await self.get_profile(ctx.author.id)

        profile["steps"] += estimated_steps

        today = datetime.datetime.utcnow().date().isoformat()  
        step_history = profile["step_history"]
        
        if step_history and step_history[-1]["date"] == today:
            step_history[-1]["steps"] += estimated_steps
        else:
            step_history.append({"date": today, "steps": estimated_steps})

        profile["workouts"].append({
            "type": workout["type"],
            "duration": minutes,
            "calories_burned": estimated_calories,
            "steps_estimated": estimated_steps,
            "date": datetime.datetime.utcnow().isoformat() 
        })

        await self.fitness_db.update_one(
            {"user_id": ctx.author.id},
            {"$set": {
                "steps": profile["steps"],
                "step_history": step_history,
                "workouts": profile["workouts"]
            }}
        )

        embed = discord.Embed(
            title="🏁 Workout Complete!",
            color=discord.Color.dark_gray()
        )
        embed.add_field(name="🏋️‍♂️ Workout Type", value=f"**{workout['type']}**", inline=False)
        embed.add_field(name="⏱ Duration", value=f"**{minutes} minutes**", inline=True)
        embed.add_field(name="🔥 Calories Burned", value=f"**{estimated_calories} kcal**", inline=True)
        embed.add_field(name="🚶 Steps Estimated", value=f"**{estimated_steps} steps** (Added to total!)", inline=True)
        embed.set_footer(text="Great job! Stay hydrated and have some post-workout protein! 🥤")

        await ctx.send(embed=embed)

    @fitness.command(name="leaderboard", aliases=['lb', 'moststeps'], description="Show the steps leaderboard", brief='none', usage='none', help='```Syntax: fitness leaderboard\nExample: fitness leaderboard```')
    async def leaderboard(self, ctx: Context):
        top_users = self.fitness_db.find().sort("steps", -1).limit(10)
        leaderboard_text = ""

        lbs = []
        async for user in top_users:
            member = ctx.guild.get_member(user["user_id"])
            if not member:
                continue
            lbs.append(f"**{member.display_name}** - `{user['steps']:,}` steps\n")

        embed = discord.Embed(
            title="🏆 Steps Leaderboard",
            color=discord.Color.dark_gray(),
            description="\n".join(lbs) if len(lbs) > 0 else "No data yet!"
        )
        await ctx.paginate(embed)
        
    @fitness.command(name="tracksteps", aliases=['ts', 'calc', 'calculate'], description="Estimate steps from heart rate and time", help='```Syntax: fitness tracksteps (heart_rate) (minutes)\nExample: fitness tracksteps 120 30```', brief='none', usage='none')
    async def track_steps(self, ctx, heart_rate: int, minutes: int):
        if heart_rate < 60 or heart_rate > 180:
            return await ctx.send("⚠️ Please enter a valid heart rate (60-180 bpm).")

        estimated_steps = int((heart_rate / 100) * minutes * random.uniform(80, 120))
        profile = await self.get_profile(ctx.author.id)

        profile["steps"] += estimated_steps
        today = datetime.datetime.utcnow().date().isoformat()

        step_history = profile["step_history"]
        if step_history and step_history[-1]["date"] == today:
            step_history[-1]["steps"] += estimated_steps
        else:
            step_history.append({"date": today, "steps": estimated_steps})

        await self.fitness_db.update_one({"user_id": ctx.author.id}, {"$set": {"steps": profile["steps"], "step_history": step_history}})
        return await utils.send_blurple(ctx, f"You've taken an estimated `{estimated_steps}` steps! 🚶")

async def setup(bot):
    await bot.add_cog(Fitness(bot))
