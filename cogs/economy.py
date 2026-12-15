from discord.ext import commands
import discord
from helpers.utilities.handler import ensure_future
from random import randint, choice
from pymongo import ReturnDocument
from _db_initiator import db
import kyos_core.confirm as cop_is_gae
from kyos import bot
import kyos_core.utils as utils
from helpers.context import Context
import kyos_core.confirm as confirm_
from discord.ext import tasks
from datetime import datetime, timezone
import random
async def send_confirm(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.green(), description=f"<:cashapp:1404360535390027856> {ctx.author.mention}: {message}"))
    return msg

def hasacc():
    async def predicate(ctx):
        eco_db = db['economy']
        user = await eco_db.find_one({"user_id": ctx.author.id})
        if user is None:
            await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No account found for **{ctx.author.display_name}** - run `{ctx.prefix}register` to create one", color=discord.Color.dark_gray()))
            return False
        return True
    return commands.check(predicate)
        

def account_age_check(days: int = 5):
    async def predicate(ctx: commands.Context):
        account_age = (datetime.now(timezone.utc) - ctx.author.created_at).days
        if account_age < days:
            await utils.send_issue(ctx, f"Your account must be **5 days** old to use economy!")
            return False
        return True
    return commands.check(predicate)

class economy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.eco_db = db['economy']
        self.eco_roles = db['economyroles']
        self.eco_roles_cache = {}
        self.cacheShop.start()

        with open("./texts/jobs.txt", "r") as file:
            self.jobs = file.read().splitlines()
    
    def is_prem(self, user_id: int) -> int:
        pc = getattr(self.bot, "prem_cache", {})
        if user_id in pc.get("premium_users_tier_3", set()):
            return True
        if user_id in pc.get("premium_users_tier_2", set()):
            return True
        if user_id in pc.get("premium_users_tier_1", set()):
            return True
        return False

    def is_sprem(self, gid) -> int:
        pc = getattr(self.bot, "prem_cache", {})
        if gid in pc.get("premium_guilds", set()):
            return True
        return False

    @commands.Cog.listener("on_eco_log")
    async def on_eco_log(self, message):
        
        gg = self.bot.get_channel(1403796139156832509)
        await ensure_future(gg.send(message))
        
    @tasks.loop(minutes=60)
    async def cacheShop(self):
        getShop = self.eco_roles.find({})
        

        for entry in await getShop.to_list(length=999):
            guild_id = entry['guild_id'] 
            self.eco_roles_cache[guild_id] = {}  

            for key, value in entry.items():
                if key == 'guild_id':  
                    continue

                self.eco_roles_cache[guild_id][key] = value

    @cacheShop.before_loop
    async def before_cacheShop(self):
        await self.bot.wait_until_ready()
                
    @commands.command(aliases=["bal"], description='View yours or another members balance', brief='member', help='```Syntax: balance (member)\nExample: balance @kap.v2```', usage='send_messages')
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.guild_only()
    async def balance(self, ctx, member: discord.Member = None):
        if member is None:
            member = ctx.author
        user_id = ctx.author.id if not member else member.id
        user = await self.eco_db.find_one({"user_id": user_id})
        if user is None:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No account found for **{member.name}** - run `{ctx.prefix}register` to create one", color=discord.Color.dark_gray()))

        money_balance = user.get("balance", 0)
        is_hidden = user.get("hidden", False)
        bank_balance = user.get("bank_balance", 0)
        embed = discord.Embed(title="Economy Balance", color=discord.Color.og_blurple())
        embed.add_field(name="> <:Wallet:1404356705612988556> Wallet", value=f"``{money_balance:,}``" if not is_hidden or member == ctx.author else "``[hidden]``", inline=True)
        embed.set_author(name=member.name, icon_url=member.avatar if member.avatar else None)
        embed.add_field(name="> <:icon_bank:1404356575182852177> Bank", value=f"``{bank_balance:,}``" if not is_hidden or member == ctx.author else "``[hidden]``", inline=True)

        embed.set_footer(text='Running low? You can purchase balance at discord.gg/h3sUxstPJW', icon_url="https://cdn.discordapp.com/icons/1182163748153196635/abfa135bf74139dab96f71ab5f63b833.png?size=1024")
        await ctx.send(embed=embed)

        
    @commands.command(name='daily', aliases=['dly'], description='Claim your daily reward', help='```Syntax: daily```', usage='none', brief='none')
    @commands.cooldown(1, 86400, commands.BucketType.user)
    @hasacc()
    async def daily(self, ctx: Context):
        am = randint(10000, 50000)
        await self.eco_db.update_one({"user_id": ctx.author.id}, {"$inc": {"bank_balance": am}})
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        return await utils.send_blurple(ctx, f"You claimed your daily <:moneywings:1404366345851768832>`{am:,}`, congratulations!")

    @commands.command(name='givecash', aliases=['addcash', 'ac'], hidden=True)
    @commands.is_owner()
    async def givecash(self, ctx, member: discord.User, amount: str):
        amount = amount.replace(",", "")
        try:
            amount = int(amount)
        except ValueError:
            await utils.send_error(ctx, "Please enter a valid number.")
            return
        await self.eco_db.update_one({"user_id": member.id}, {"$inc": {"balance": amount}}, upsert=True)
        
        return await utils.send_blurple(ctx, f"gave **{member.name}:** <:moneywings:1404366345851768832> {amount:,}")
    
    @commands.command(name='resetcash', aliases=['rescash', 'rec'], hidden=True)
    @commands.is_owner()
    async def rescash(self, ctx, member: discord.User):
        await self.eco_db.delete_one({"user_id": member.id})
        return await ctx.send("👍")
    
    @commands.command(name='clearab', aliases=['cab'])
    @commands.is_owner()
    async def clear_abnormal(self, ctx: commands.Context):
        getShop = self.eco_db.find({})
        deleted = []

        for entry in await getShop.to_list(length=999):
            if entry.get("bank_balance") > 10000000000 or entry.get("balance") > 10000000000:
                await self.eco_db.delete_one({"user_id": entry.get("user_id")})
                deleted.append(f"{entry.get("user_id")}")

        await utils.send_blurple(ctx, f"Deleted `{len(deleted)}` abnormal balances")

        
    @commands.command(name='forcehide', aliases=['forch'])
    @commands.is_owner()
    async def forc(self, ctx, member: discord.User):
        await self.eco_db.update_one({"user_id": member.id}, {"$set": {"hidden": True}})
        return await ctx.send("👍  - **hidden** their balance")
    
    @commands.command(name='forceunhide', aliases=['forcuh'])
    @commands.is_owner()
    async def forcu(self, ctx, member: discord.User):
        await self.eco_db.update_one({"user_id": member.id}, {"$set": {"hidden": False}})
        return await ctx.send("👍 - **unhidden** their balance")

    @commands.command(name='register', aliases=['account'], description='Setup your account', brief='none', help='```Syntax: register\nExample: register```', usage='send_messages')
    @commands.cooldown(1, 60, commands.BucketType.user)
    @commands.guild_only()
    @account_age_check(5)
    async def register(self, ctx):
        user_id = ctx.author.id
        username = ctx.author.display_name
        existing_user = await self.eco_db.find_one({"user_id": user_id})

        if existing_user:
            return await utils.send_error(ctx, f"you\'re **already** registered")

        await self.eco_db.insert_one({
            "user_id": user_id,
            "username": username,
            "balance": 1,
            "bank_balance": 1,
            "hidden": False
        })
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        return await send_confirm(ctx, "Successfully **created** your account!")

    @commands.command(name='claim', description='Claim some free cash from voting for kyos!', help='```Syntax: claim```', usage='None', brief='None')
    @commands.cooldown(1, 43200, commands.BucketType.user)
    @utils.check_voted2()
    @hasacc()
    async def vote_claim(self, ctx: commands.Context):
        await self.eco_db.update_one({"user_id": ctx.author.id}, {"$inc": {"balance": 50000}})
        return await utils.send_blurple(ctx, f"Added **50,000** to your balance! [Thank you for voting for **kyos**](https://top.gg/bot/1065596802235109426)")
        
    @commands.command(name='hidecash', aliases=['leaderboardhide', 'leardhide', 'hideleard', 'hideaccount'])
    @commands.cooldown(1, 10, commands.BucketType.user)
    @hasacc()
    async def hidecash(self, ctx):
        dbfind = await self.eco_db.find_one({"user_id": ctx.author.id})
        if dbfind is None:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No account found for **{ctx.author.display_name}** - run `{ctx.prefix}register` to create one", color=discord.Color.dark_gray()))
        if dbfind['hidden'] == True:
            return await utils.send_error(ctx, f"Your balance is **already** hidden, contact us **[here](https://discord.gg/h3sUxstPJW)** to unhide it")
        await self.eco_db.update_one({"user_id": ctx.author.id}, {"$set": {"hidden": True}})
        return await utils.send_blurple(ctx, f"Your balance will now be **hidden** from the leaderboard")
    
    @commands.command(
        name='rob', 
        aliases=['jump'], 
        description='Try and rob somebody...', 
        brief='member', 
        help='```Syntax: rob (member)\nExample: rob @kap.v2```', 
        usage='send_messages'
    )
    @commands.cooldown(1, 40, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def rob(self, ctx: Context, target: discord.Member):
        user_id = ctx.author.id
        target_id = target.id

        target_user = await self.eco_db.find_one(
            {"user_id": target_id}, {"_id": 0, "balance": 1}
        )
        if not target_user:
            await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No account found for **{target.name}** - run `{ctx.prefix}register` to create one", color=discord.Color.dark_gray()))
            return

        user = await self.eco_db.find_one(
            {"user_id": user_id}, {"_id": 0, "balance": 1}
        )

        target_balance = target_user.get("balance", 0)
        if target_balance <= 0:
            await utils.send_error(ctx, f"**{target.name}** has nothing to rob...")
            return
        rob_amount = int(target_balance / 6)

        chance = randint(0, 4)
        special_users = [1360369492735168612, 1333897567091818650, 1208800631444209786]
        
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        if chance <= 3 and target.id not in special_users or user_id in special_users and target.id not in special_users:

            await self.eco_db.update_one(
                {"user_id": user_id}, {"$inc": {"balance": rob_amount}}
            )
            await self.eco_db.update_one(
                {"user_id": target_id}, {"$inc": {"balance": -rob_amount}}
            )
            await send_confirm(
                ctx, f"You robbed **{rob_amount:,}** from **{target.name}** without getting caught!"
            )
        else:  
            await utils.send_error(ctx, f"You failed to rob **{target.name}**...")

    @commands.command(name='work', aliases=['shift'], description='Work and receive some cash!', brief='none', help='```Syntax: work\nExample: work```', usage='send_messages')
    @commands.cooldown(1, 120, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def work(self, ctx):
        user_id = ctx.author.id
        income = randint(2000, 12000)
        job = choice(self.jobs)
        await self.eco_db.update_one({"user_id": user_id}, {"$inc": {"balance": income}})
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        await send_confirm(ctx, f"You worked as a **{job}** and earned **<:moneywings:1404366345851768832> {income:,}!**")

    @commands.command(name='dumpsterdive', aliases=["dd"], description='Dumpster dive and try scrape what you can...', brief='none', help='```Syntax: work\nExample: work```', usage='send_messages')
    @commands.cooldown(1, 20, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def dumpsterdive(self, ctx):
        user_id = ctx.author.id
        income = randint(500, 5000)
        await self.eco_db.update_one({"user_id": user_id}, {"$inc": {"balance": income}})
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        await send_confirm(ctx, f"You decided to dumpster dive and found **<:moneywings:1404366345851768832> {income:,}**.... <:PepeCRY:1209563570325553263>")
        
    @commands.command(name='deposit', aliases=['depo'], description='Deposit some cash', brief='amount', help='```Syntax: deposit (amount)\nExample: deposit 1000```', usage='send_messages')
    @hasacc()
    @commands.cooldown(1, 10,commands.BucketType.user)
    @commands.guild_only()
    async def depcahs(self, ctx, amount: int):
        user_id = ctx.author.id
        if amount <= 0:
            await utils.send_error(ctx, "Amount must be positive.")
            return

        result = await self.eco_db.find_one_and_update(
            {"user_id": user_id, "balance": {"$gte": amount}},
            {"$inc": {"balance": -amount, "bank_balance": amount}},
            return_document=ReturnDocument.AFTER
        )
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        if result:
            await send_confirm(ctx, f"Deposited **{amount:,}** into your bank account!")
        else:
            await utils.send_error(ctx, "You don't have enough money to deposit.")

    @commands.command(aliases=["depall", 'depoall', 'dall'], description='Deposit all your current cash', brief='none', help='```Syntax: depositall (amount)\nExample: depositall```', usage='send_messages')
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def depositall(self, ctx):
        user_id = ctx.author.id
        result = await self.eco_db.find_one({"user_id": user_id})

        if not result or result["balance"] <= 0:
            return await utils.send_error(ctx, "You don't have any money to deposit.")
        
        balance = result["balance"]
        await self.eco_db.update_one({"user_id": user_id}, {"$inc": {"bank_balance": balance}})
        await self.eco_db.update_one({"user_id": user_id}, {"$set": {"balance": 0}})
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        await send_confirm(ctx, f"Deposited **<:moneywings:1404366345851768832> {balance:,}** into your bank account!")

    @commands.command(name='withdraw', aliases=['getcash', 'wdraw', 'wd'], description='Withdraw some cash from your account', brief='amount', help='```Syntax: withdraw (amount)\nExample: withdraw 2000```', usage='send_messages')
    @commands.cooldown(1, 6, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def withdraw(self, ctx, amount):
        amount = amount.replace(",", "")
        try:
            amount = int(amount)
        except ValueError:
            await utils.send_error(ctx, "Please enter a valid number.")
            return
        user_id = ctx.author.id
        user = await self.eco_db.find_one({"user_id": user_id}, {"_id": 0, "bank_balance": 1})

        if amount <= 0 or amount > user.get("bank_balance", 0):
            await utils.send_error(ctx, "**Invalid amount** or **insufficient balance** in the bank")
            return
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        await self.eco_db.update_one({"user_id": user_id}, {"$inc": {"balance": amount, "bank_balance": -amount}})
        await send_confirm(ctx, f"Withdrew **<:moneywings:1404366345851768832> {amount:,}** from your bank account!")

    @commands.command(
        name='wealthy',
        aliases=['rich', 'richest', 'wealthiest', 'lb', 'economyleaderboard'],
        description='View the richest people globally',
        brief='none',
        help='```Syntax: richest\nExample: richest```',
        usage='send_messages'
    )
    @commands.cooldown(2, 12, commands.BucketType.member)
    @commands.guild_only()
    async def wealthy(self, ctx: Context):
        people = self.eco_db.find({})

        sorted_people = sorted(await people.to_list(length=None), key=lambda person: person.get('bank_balance', 0), reverse=True)

        rows = []
        for person in sorted_people: 
            if not person.get('hidden', False) and person.get("bank_balance", 0) > 0: 
                us = self.bot.get_user(person.get('user_id')) if self.bot.get_user(person.get('user_id')) else 'Unknown User'
                rows.append(f" **{us}** -  `{person.get('bank_balance', 0):,}`")

        embed = discord.Embed(
            title='Economy Leaderboard',
            url='https://discord.gg/h3sUxstPJW',
            description='\n'.join(rows), 
            timestamp=ctx.message.created_at,
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        
        return await ctx.paginate(embed)
    
    
    @commands.command(
        name='guildrichest',
        aliases=['slb', 'glb', 'gwealthy'],
        description='View the richest people in the current server',
        brief='none',
        help='```Syntax: guildrichest\nExample: guildrichest```',
        usage='send_messages'
    )
    @commands.cooldown(2, 12, commands.BucketType.member)
    @commands.guild_only()
    async def weajlthyg(self, ctx: commands.Context):
        guild_member_ids = {member.id for member in ctx.guild.members}
        people = self.eco_db.find({"user_id": {"$in": list(guild_member_ids)}})

        sorted_people = sorted(await people.to_list(length=None), key=lambda person: person.get('bank_balance', 0), reverse=True)

        rows = []
        for person in sorted_people:
            if not person.get('hidden', False) and person.get('bank_balance', 0) > 0:
                name = self.bot.get_user(person.get('user_id')) if self.bot.get_user(person.get('user_id')) else 'Unknown User'

                rows.append(f" **{name}** -  `{person['bank_balance']:,}`")

        if not rows:
            return await ctx.send("No leaderboard data available for this server.")

        embed = discord.Embed(
            title='Economy Leaderboard',
            url='https://discord.gg/h3sUxstPJW',
            description='\n'.join(rows),
            timestamp=ctx.message.created_at,
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.display_avatar.url)

        return await ctx.paginate(embed)
    
    @commands.command(
        name='fw'
    )
    @commands.is_owner()
    async def fw(self, ctx: Context):
        people = self.eco_db.find({})

        sorted_people = sorted(await people.to_list(length=None), key=lambda person: person.get('bank_balance', 0), reverse=True)

        rows = []
        for person in sorted_people: 
            if person.get("bank_balance", 0) > 0: 
                rows.append(f" **{person.get('username', 'Unknown User')}** (`{person.get("user_id")}`) has  `{person['bank_balance']:,}`")

        embed = discord.Embed(
            title='Economy Leaderboard - Bank Balance',
            url='https://discord.gg/h3sUxstPJW',
            description='\n'.join(rows), 
            timestamp=ctx.message.created_at,
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        
        return await ctx.paginate(embed)
    
    @commands.command(
        name='fw2'
    )
    @commands.is_owner()
    async def fw2(self, ctx: Context):
        people = self.eco_db.find({})

        sorted_people = sorted(await people.to_list(length=50), key=lambda person: person['balance'], reverse=True)

        rows = []
        for person in sorted_people: 
            if person['balance'] > 0: 
                rows.append(f" **{person['username']}** -  `{person['balance']:,}`")

        embed = discord.Embed(
            title='Economy Leaderboard - Cash Balance',
            url='https://discord.gg/h3sUxstPJW',
            description='\n'.join(rows), 
            timestamp=ctx.message.created_at,
            color=discord.Color.dark_gray()
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        
        return await ctx.paginate(embed)
    

    @commands.command(
        name='ecoclear',
        aliases=['ecoc', 'cleareco'],
        hidden=True
    )
    @commands.is_owner()
    async def ecoc(self, ctx: commands.Context, user: discord.User):
        await self.eco_db.delete_many({"user_id": user.id})
        return await ctx.send("done")


    @commands.command(name='close', aliases=['deleteacc', 'closeacc'], description='Close your account', brief='none', help='```Syntax: close\nExample: close```', usage='send_messages')
    @commands.cooldown(1, 30 ,commands.BucketType.member)
    @commands.guild_only()
    @hasacc()
    async def close(self, ctx):
        checjer = await self.eco_db.find_one({"user_id": ctx.author.id})
        if checjer is None:
            return await utils.send_error(ctx, f"you don't **have** an account to close")
        user_id = ctx.author.id
        msg = await ctx.send(embed=discord.Embed(description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: Are you sure you wish to **close** your account? This action is **irreversible**", color=discord.Color.red()))
        confirmed = await confirm_.confirm(self, ctx, msg)
        async def confirm():
            await self.eco_db.delete_one({"user_id": user_id})
            await self.eco_db.delete_one({"user_id": user_id})
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: **closed** your account", color=discord.Color.green()))
        async def cancel():
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: your account will remain **open**", color=discord.Color.green()))
        if confirmed:
            await confirm()
        else:
            await cancel()
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")


    @commands.group(
        invoke_without_command=True,
        name='gamble',
        aliases=['gam', 'gmble'],
        description='Gamble some money...',
        brief='amount',
        help='```Syntax: gamble (amount)\nExample: gamble 2000```',
        usage='send_messages'
    )
    @commands.cooldown(1, 4, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def gamble(self, ctx, amount: str = None):
        if amount is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)

        amount = amount.replace(",", "")
        try:
            amount = int(amount)
        except ValueError:
            await utils.send_error(ctx, "Please enter a valid number.")
            return

        user_id = ctx.author.id
        user = await self.eco_db.find_one(
            {"user_id": user_id},
            {"_id": 0, "balance": 1}
        )

        if amount <= 0:
            await utils.send_error(ctx, "Amount must be positive.")
            return

        if amount > user.get("balance", 0):
            await utils.send_error(ctx, "You don't have enough money to gamble.")
            return

        self.bot.dispatch(
            'eco_log',
            f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`"
        )

        special_users = set()

        win_chance = 0.25

        try:
            if self.is_prem(user_id):
                win_chance += 0.35
        except Exception:
            pass

        try:
            if self.is_sprem(ctx.guild.id):
                win_chance += 0.45
        except Exception:
            pass

        if win_chance > 0.70:
            win_chance = 0.70

        win_chance = 0.4

        if ctx.author.id in special_users:
            won = True
        else:
            won = random.random() < win_chance

        if won:
            await self.eco_db.update_one(
                {"user_id": user_id},
                {"$inc": {"balance": amount, "money_gained": amount}}
            )
            await send_confirm(
                ctx,
                f"You won **<:moneywings:1404366345851768832> {amount:,}**! <:upvote:1404360507648901233>"
            )
        else:
            await self.eco_db.update_one(
                {"user_id": user_id},
                {"$inc": {"balance": -amount, "money_lost": amount}}
            )
            await utils.send_error(
                ctx,
                f"You lost **<:moneywings:1404366345851768832> {amount:,}**... <:downvote:1404360490217639977>"
            )

    @gamble.command(
        name='all',
        aliases=['max'],
        description='Gamble all of your wallet cash',
        brief='none',
        help='```Syntax: gamble all```',
        usage='send_messages'
    )
    @commands.cooldown(1, 4, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def gamble_all(self, ctx: commands.Context):
        user_id = ctx.author.id
        user = await self.eco_db.find_one(
            {"user_id": user_id},
            {"_id": 0, "balance": 1}
        )

        balance = user.get("balance", 0)

        if balance <= 0:
            return await utils.send_error(ctx, "You don't have any wallet cash to gamble.")

        self.bot.dispatch(
            'eco_log',
            f"{ctx.author.mention} used **{ctx.command.qualified_name}**: \n > `{ctx.message.content}`"
        )

        special_users = set()

        win_chance = 0.10

        try:
            if self.is_prem(user_id):
                win_chance += 0.35
        except Exception:
            pass

        try:
            if self.is_sprem(ctx.guild.id):
                win_chance += 0.45
        except Exception:
            pass

        if win_chance > 0.70:
            win_chance = 0.70

        win_chance = 0.4

        if ctx.author.id in special_users:
            won = True
        else:
            won = random.random() < win_chance

        if won:
            await self.eco_db.update_one(
                {"user_id": user_id},
                {"$inc": {"balance": balance, "money_gained": balance}}
            )
            await send_confirm(
                ctx,
                f"You gambled all your cash and won **<:moneywings:1404366345851768832> {balance:,}**! <:upvote:1404360507648901233>"
            )
        else:
            await self.eco_db.update_one(
                {"user_id": user_id},
                {"$inc": {"balance": -balance, "money_lost": balance}}
            )
            await utils.send_error(
                ctx,
                f"You gambled all your cash and lost **<:moneywings:1404366345851768832> {balance:,}**... <:downvote:1404360490217639977>"
            )


    @gamble.group(invoke_without_command=True, name='statistics', aliases=['stats'], description='View your gambling stats', brief='member', usage='none', help='```Syntax: gamble stats (member)```')
    @commands.cooldown(1, 4, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def gstats(self, ctx: commands.Context, member: discord.Member = None):
        if member is None:
            member = ctx.author
        sss = await self.eco_db.find_one({"user_id": member.id})
        embed = discord.Embed(color=discord.Color.dark_gray(), title=f"{member.name}'s Gambling Statistics")
        embed.add_field(name='<:upvote:1404360507648901233> Money Gained', value=f"`{sss.get("money_gained", 0):,}`", inline=True)
        embed.add_field(name='<:downvote:1404360490217639977> Money Lost', value=f"`{sss.get("money_lost", 0):,}`", inline=True)
        
        return await ctx.reply(embed=embed)
    
    @gstats.command(name='reset', aliases=['clear'], description='Reset your gambling stats', brief='none', help='```Syntax: gamble stats reset\nExample: gamble stats reset```', usage='send_messages')
    @commands.cooldown(1, 4, commands.BucketType.user)
    @commands.guild_only()
    @hasacc()
    async def gstats_reset(self, ctx: commands.Context):
        msg = await ctx.send(embed=discord.Embed(description=f"<:kyos_warning:1242604690852679741> {ctx.author.mention}: Are you sure you want to **reset** your gambling statistics? This action is **irreversible**.", color=discord.Color.red()))
        async def confirm():
            await self.eco_db.update_one({"user_id": ctx.author.id}, {"$set": {"money_gained": 0, "money_lost": 0}})
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Your gambling statistics have been **reset**.", color=discord.Color.dark_gray()))
        async def cancel():
            await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: The reset process has been **cancelled**.", color=discord.Color.dark_gray()))
        confirmed = await confirm_.confirm(self, ctx, msg)
        if confirmed:
            await confirm()
        else:
            await cancel()

    @commands.command(name='give', aliases=['givecsh', 'transfer'], description='Give somebody some cash', brief='member, amount', help='```Syntax: give (member) (amount)\nExample: give @kap.v2 2000```', usage='send_messages')
    @commands.guild_only()
    @hasacc()
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def give(self, ctx, member: discord.Member, amount: str):
        amount = amount.replace(",", "")
        try:
            amount = int(amount)
        except ValueError:
            await utils.send_error(ctx, "Please enter a valid number.")
            return
        
        if amount <= 0:
            await utils.send_error(ctx, "Invalid amount.")
            return

        sender_id = ctx.author.id
        recipient_id = member.id

        sender = await self.eco_db.find_one({"user_id": sender_id}, {"_id": 0, "balance": 1})
        if amount > sender.get("balance", 0):
            await utils.send_error(ctx, "You don't have enough balance to give.")
            return

        await self.eco_db.update_one({"user_id": sender_id}, {"$inc": {"balance": -amount}})
        await self.eco_db.update_one({"user_id": recipient_id}, {"$inc": {"balance": amount}})
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        await send_confirm(ctx, f"You gave **<:moneywings:1404366345851768832> {amount:,}** to **{member.name}**")

    @commands.group(invoke_without_subcommand=True, name='shop', description='Make custom role links to kyos economy that members can buy', aliases=['shp', 'store'], usage='none', brief='subcommand', help='```Syntax: shop (command)\nExample: shop view```')
    @commands.guild_only()
    @commands.cooldown(1, 3, commands.BucketType.member)
    async def shopp(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
    
    @shopp.command(name='buy', description='Buy a shop item', usage='none', brief='item name', help='```Syntax: shop buy (item name)\nExample: shop buy Rich```', aliases=['purchase', 'get'])
    @commands.guild_only()
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def shop_buy(self, ctx: commands.Context, *, name: str):
        shop_items = self.eco_roles_cache.get(ctx.guild.id)
        if not shop_items:
            return await utils.send_error(ctx, f"**Economy shop** has not been set up inside this guild.")
        
        if name not in self.eco_roles_cache.get(ctx.guild.id, {}):
            return await utils.send_error(ctx, f"No **shop item** found with the name: `{name}`")
        
        role = ctx.guild.get_role(self.eco_roles_cache[ctx.guild.id][f'{name}']['role'])
        if utils.dangerous_role(role):
            await self.eco_roles.update_one(
                {"guild_id": ctx.guild.id},
                {"$unset": {name: ""}}  
            )
            self.cacheShop.restart()
            return await utils.send_error(ctx, f"Role with **elevated permissions** detected, **sanitized** shop item!")
        user = await self.eco_db.find_one({"user_id": ctx.author.id})
        if self.eco_roles_cache[ctx.guild.id][f'{name}']['price'] > user.get("bank_balance"):
            return await utils.send_error(ctx, f"**Insufficient funds** (`{user.get("bank_balance")}/{self.eco_roles_cache[ctx.guild.id][f'{name}']['price']}`)!")
        
        await ctx.author.add_roles(role, reason=f"economy: user purchased shop item")
        await self.eco_db.update_one({"user_id": ctx.author.id}, {"$inc": {"bank_balance": -self.eco_roles_cache[ctx.guild.id][f'{name}']['price']}})
        self.bot.dispatch('eco_log', f"{ctx.author.mention} used **{ctx.command.name}**: \n > `{ctx.message.content}`")
        return await utils.send_blurple(ctx, f"Successfully purchased **{name}** for **<:moneywings:1404366345851768832>{self.eco_roles_cache[ctx.guild.id][f'{name}']['price']}**, your new bank balance is **:coin:{user.get("bank_balance") - self.eco_roles_cache[ctx.guild.id][f'{name}']['price']}**!")
        
    
    @shopp.command(
        name='view', 
        aliases=['vieww', 'list'], 
        description='View this server\'s economy shop', 
        help='```Syntax: shop view```', 
        usage='none', 
        brief='none'
    )
    @commands.guild_only()
    @commands.cooldown(1, 3, commands.BucketType.member)
    async def shop_view(self, ctx: commands.Context):
        try:
            shop_items = self.eco_roles_cache[ctx.guild.id]
        except KeyError:
            return await utils.send_error(ctx, f"**Economy shop** has not been setup inside this guild.")
        
        embed = discord.Embed(title='Economy Shop', url='https://kyosbot.xyz/', color=discord.Color.green())
    

        sorted_items = sorted(
            shop_items.items(), 
            key=lambda item: item[1].get('price', float('inf')) if isinstance(item[1], dict) else float('inf')
        )
        
        for name, details in sorted_items:
            if isinstance(details, dict) and 'price' in details:
                price = details['price']
                embed.add_field(name=f"> {name}", value=f"**Price:** <:moneywings:1404366345851768832>{price:,}", inline=True)

        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at

        return await ctx.send(embed=embed)


    @shopp.command(
        name='new', 
        aliases=['add', 'grant', 'make'], 
        description='Create a new shop item', 
        help='```Syntax: shop new (role) (price) (name)\nExample: shop new ... 5000 Peasant```', 
        usage='manage server, manage roles', 
        brief='role, price, name'
    )
    @commands.guild_only()
    @commands.cooldown(1, 3, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    async def shop_new(self, ctx: commands.Context, role: discord.Role, price: int, *, name: str):
        blacklisted_words = {
            'hello', 'yo', 'nigger', 'nigga', 'fat', 'fatass', 'diddy', 'wsg',
            'twin', 'fag', 'faggot', 'twat', 'fuck', 'shit', 'dick'
        }

        if price < 1:
            return await utils.send_error(ctx, f"Make the price **realistic!**")

        if utils.dangerous_role(role) or (role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id):
            return await utils.send_error(ctx, f"Roles with **elevated permissions** cannot be added.")
        
        if name.lower() in blacklisted_words:
            return await utils.send_error(ctx, f"`{name}` is a blacklisted name, you can't do that.")
        if len(name) > 50:
            return await utils.send_error(ctx, f"**Item name** cannot be longer than **50 characters** (`{len(name)}/50`)")

        if name in self.eco_roles_cache.get(ctx.guild.id, {}):
            return await utils.send_error(ctx, f"An **existing item** is already named `{name}`")

        await self.eco_roles.update_one(
            {"guild_id": ctx.guild.id},
            {"$set": {name: {"price": price, "role": role.id}}},
            upsert=True
        )
        self.cacheShop.restart()

        return await utils.send_blurple(ctx, f"Created new **shop item** (**name:** `{name}`, **price:** `{price}`, **role:** {role.mention})")

    @shopp.command(name='remove', aliases=['del', 'delete', 'rem', 'destroy'], description='Delete a shop item', usage='manage server, manage roles', brief='name', help='```Syntax: shop remove (name)\nExample: shop remove Peasant```')
    @commands.guild_only()
    @commands.cooldown(1, 3, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    async def shop_delete(self, ctx: commands.Context, *, name: str):
        if name not in self.eco_roles_cache.get(ctx.guild.id, {}):
            return await utils.send_error(ctx, f"No **shop item** found with the name: `{name}`")
        
        await self.eco_roles.update_one(
            {"guild_id": ctx.guild.id},
            {"$unset": {name: ""}}  
        )
        self.cacheShop.restart()
        return await utils.send_blurple(ctx, f"**Deleted** shop item with the name `{name}`")
    
        
    @shopp.group(invoke_without_subcommand=True, name='edit', description='Edit a shop item\'s attributes', usage='manage server, manage roles', brief='subcommand', help='```Syntax: shop edit (subcommand)```')
    @commands.guild_only()
    @commands.cooldown(1, 3, commands.BucketType.member)
    async def shopp_edit(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
            
    @shopp_edit.command(name='price', description='Edit the price of a shop item', usage='manage server, manage roles', help='```Syntax: shop edit price (new price) (item name)\nExample: shop edit price 1000 Peasant```')
    @commands.guild_only()
    @commands.cooldown(1, 3, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    async def shop_edit_price(self, ctx: commands.Context, price: int, *, name):
        if name not in self.eco_roles_cache.get(ctx.guild.id, {}):
            return await utils.send_error(ctx, f"No **shop item** found with the name: `{name}`")
        
        if price < 1:
            return await utils.send_error(ctx, f"Make the price **realistic!**")
        
        await self.eco_roles.update_one(
            {"guild_id": ctx.guild.id},
            {"$set": {name: {"price": price}}},
            upsert=True
        )
        self.cacheShop.restart()
        return await utils.send_blurple(ctx, f"**Shop item updated**, new price for `{name}` is `{price:,}`")

    @shopp_edit.command(name='role', description='Edit the role of a shop item', usage='manage server, manage roles', help='```Syntax: shop edit role (role) (item name)\nExample: shop edit role @Poor Peasant```')
    @commands.guild_only()
    @commands.cooldown(1, 3, commands.BucketType.member)
    @utils.guild_perms(manage_guild=True, manage_roles=True)
    async def shop_edit_role(self, ctx: commands.Context, role: discord.Role, *, name):
        if utils.dangerous_role(role) or (role.position >= ctx.author.top_role.position and ctx.author.id != ctx.guild.owner_id):
            return await utils.send_error(ctx, f"Roles with **elevated permissions** cannot be added.")
        
        if name not in self.eco_roles_cache.get(ctx.guild.id, {}):
            return await utils.send_error(ctx, f"No **shop item** found with the name: `{name}`")
        
        await self.eco_roles.update_one(
            {"guild_id": ctx.guild.id},
            {"$set": {name: {"role": role.id}}},
            upsert=True
        )
        self.cacheShop.restart()
        return await utils.send_blurple(ctx, f"**Shop item updated**, new role for `{name}` is {role.mention}")
           
async def setup(bot):
    await bot.add_cog(economy(bot)) 