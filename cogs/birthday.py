import discord
from discord.ext import commands
from kyos import bot
import os
import pytz
import asyncio
from _db_initiator import db
import datetime
from helpers.context import Context
import kyos_core.utils as utils
from datetime import timedelta

class birthday(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = db['birthdays']

    @commands.group(
        aliases=['bday'],
        description='Set a custom birthday per server and view the upcoming ones!',
        usage='None',
        help='```Example: birthday set 04 may```'
    )
    @commands.guild_only()
    @commands.cooldown(2, 10)
    async def birthday(self, ctx: commands.Context):
        if ctx.subcommand_passed is None:
            user_birthday = await self.db.find_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id})
            if user_birthday:
                month, day = map(int, user_birthday["birthday"].split('/'))
                current_year = datetime.datetime.now().year
                today = datetime.datetime.now().date()

                birthday_date = datetime.datetime(current_year, month, day).date()

                if birthday_date < today:
                    birthday_date = datetime.datetime(current_year + 1, month, day).date()

                difference = (birthday_date - today).days
                birthday_timestamp = int(datetime.datetime.combine(birthday_date, datetime.time()).timestamp())

                if difference == 0:
                    return await ctx.send(embed=discord.Embed(
                        description=(
                            f"{ctx.author.mention}: Happy birthday, **{ctx.author.display_name}**! "
                            "Have a great day 🎂"
                        ),
                        color=discord.Color.blue()
                    ))
                else:
                    return await ctx.send(embed=discord.Embed(
                        description=(
                            f"{ctx.author.mention}: Your birthday is "
                            f"<t:{birthday_timestamp}:R> 🎂!"
                        ),
                        color=discord.Color.dark_gray()
                    ))
            else:
                return await utils.send_error(ctx, f"No birthday found for **{ctx.author.display_name}**, you can set it via `{ctx.prefix}birthday set (day) (month)`")


    def get_day_suffix(self, day: int) -> str: # function for if its rd, st, th day of the month
        if 11 <= day <= 13:
            return "th"
        else:
            return {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
        
    @birthday.command(name="set", description='Set your birthday ', brief='day, month', usage='None', help='```Example: birthday set 04 may```')
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def birthday_set(self, ctx, day: int, month: str):

        months = { 
        "january": 31,
        "february": 29,  
        "march": 31,
        "april": 30,
        "may": 31,
        "june": 30,
        "july": 31,
        "august": 31,
        "september": 30,
        "october": 31,
        "november": 30,
        "december": 31
        }
    
        month_lower = month.lower()
    
        if month_lower not in months:
            return await ctx.send("Invalid month. Please provide a valid month name.")
    
        max_days = months[month_lower]
    
        if day < 1 or day > max_days:
            return await ctx.send(f"Invalid day for `{month.title()}`. Please provide a valid day between `1` and `{max_days}`.")
        
        birthday_date = datetime.datetime(datetime.datetime.now().year, datetime.datetime.strptime(month, "%B").month, day)
        formatted_date = birthday_date.strftime("%m/%d")

        db_already = await self.db.find_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id})
        if db_already:
            if db_already['birthday'] == formatted_date:
                bday_d = db_already['birthday']
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: You have **already** set your birthday to **{bday_d}**", color=discord.Color.brand_red()))
            else:
                await self.db.update_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id}, {"$set": {"birthday": formatted_date}}) 
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Your **birthday** is now set to **{formatted_date}**", color=discord.Color.blue()))
        try:
            await self.db.insert_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id, "birthday": formatted_date})
            extension_s = self.get_day_suffix(day)
            return await ctx.send(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Your **birthday** is now **{month_lower.title()} {day}{extension_s}**", color=discord.Color.blue()))
        except Exception as e:
            print(e)
            return

    @birthday.command(name='list', description='View the birthdays', help='```Syntax: birthday list```', brief='None')
    @commands.cooldown(2, 15, commands.BucketType.user)
    async def birthday_upcoming(self, ctx: Context):
        birthdays = self.db.find({"guild_id": ctx.guild.id})  

        today = datetime.datetime.now().date()
        upcoming_birthdays = []
        for birthday_data in await birthdays.to_list(length=50):
            birthday = datetime.datetime.strptime(birthday_data['birthday'], "%m/%d").date() 
            birthday = birthday.replace(year=today.year)
            if birthday < today:
                birthday = birthday.replace(year=today.year + 1)
            difference = (birthday - today).days
            user_m = f"<@{birthday_data['user_id']}>"
            upcoming_birthdays.append((user_m, birthday, difference))

        upcoming_birthdays.sort(key=lambda x: x[2])  
        top_5_upcoming = upcoming_birthdays

        if top_5_upcoming:
            rows = []
            embed = discord.Embed(title="Birthday List", color=discord.Color.dark_gray())
            for (user_m, birthday, difference) in top_5_upcoming:
                timestamp = int(datetime.datetime.combine(birthday, datetime.time()).timestamp())
                rows.append(f"{user_m} is <t:{timestamp}:R>")
            embed.description = "\n".join(rows)
            embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
            return await ctx.paginate(embed)
        else:
            return await utils.send_error(ctx, f"No **birthdays** recorded in this server")

        
    @birthday.command(name='remove', description="Remove your birthday.", help='```Syntax: birthday remove (all)\nExample: birthday remove all```', brief='all/none')
    @commands.cooldown(1, 15)
    async def birthday_remove(self, ctx, all: str = None):
        db_already = await self.db.find_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id})
        if not all and not db_already:
            return await utils.send_error(ctx, f"You have **no** birthday records  If you wish to remove them globally, run this command `{ctx.prefix}birthday remove all")
        elif not all and db_already:
            await self.db.delete_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id})
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Successfully cleared **all** of your birthday records ", color=discord.Color.brand_red()))

        if all and all != "all":
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: **Invalid command usage.** Run `{ctx.prefix}birthday remove all` to remove all of your birthday records.", color=discord.Color.dark_gray()))
        elif all and all == "all":
            db_clear = await self.db.find_one({"user_id": ctx.author.id})
            if db_clear:
                await self.db.delete_many({"user_id": ctx.author.id})
                return await utils.send_blurple(ctx, f"Cleared **all** of your birthday records")
            else:
                return await utils.send_error(ctx, f"No **birthday records** found for **{ctx.author.display_name}**")
            
    @birthday.command(name='me', description='View your birthday and how long it is away!', aliases=['view', 'mine'], brief='None', help='```Example: birthday me```', usage='None')
    @commands.cooldown(2, 7)
    async def birthday_me(self, ctx):
        user_birthday = await self.db.find_one({"guild_id": ctx.guild.id, "user_id": ctx.author.id})
        if user_birthday:
            month, day = user_birthday["birthday"].split('/')
            month_name = datetime.datetime.strptime(str(month), "%m").strftime("%B")
            day = int(day)
            month = int(month)

            extension_s = self.get_day_suffix(day)
            formatted_birthday = f"{month_name} {day}{extension_s}"
            
            birthday_date = datetime.datetime(datetime.datetime.now().year, month, day)
            today = datetime.datetime.now().date()
            difference = (birthday_date.date() - today).days
            
            if difference < 0:
                difference = abs(difference)
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Your birthday was **{difference}** days ago!", color=discord.Color.blue()))
            elif difference == 0:
               return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Happy birthday, **{ctx.author.display_name}**! Have a great day 🎂", color=discord.Color.blue()))
            else:
                extension_s = self.get_day_suffix(day)
                formatted_birthday = f"{month_name} {day}{extension_s}"
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Your birthday is on **{formatted_birthday}** 🎂 It's in **{difference}** days!", color=discord.Color.blue()))
        else:
            return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: You haven't set your birthday  yet.", color=discord.Color.brand_red()))

async def setup(bot):
    await bot.add_cog(birthday(bot))
    
