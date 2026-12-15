import discord
from http import client
from discord.ext import commands
import typing
from kyos import bot
import pytz
from helpers.ctxpaginator import Paginator
import asyncio
from helpers.context import Context
import datetime
from kyos_core import utils as utils
from _db_initiator import db
from discord.ext import tasks
import humanfriendly
from datetime import timedelta

class premium(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.prem_db = db['premium']
        self.prem_guilds = db['premium_servers']
        self.auto_reactions = db['autoreact']
        self.lf_mode_db = db['lastfmmode']
        self.lf_cc_db = db['lastfmcc']
        self.gu = db['guilds']
        self.sp = db['selfprefix']
        self.premium_cache = self.bot.prem_cache
        self.tier_3_role_id = 1341496939971215471
        self.tier_2_role_id = 1341496894647566387 
        self.tier_1_role_id = 1236159710697226350
        self.get_prem.start()
        self.premium_validater.start()
        self.cache_premium_guilds.start()

    async def get_perms(self):
        guild = self.bot.get_guild(1182163748153196635)
        tier_3_role, tier_2_role, tier_1_role = None, None, None
        if guild:
            tier_3_role = guild.get_role(self.tier_3_role_id)
            tier_2_role = guild.get_role(self.tier_2_role_id)
            tier_1_role = guild.get_role(self.tier_1_role_id)
        else:
            return {'tier_3': [], 'tier_2': [], 'tier_1': []} 

        tier_3_users = [member.id for member in tier_3_role.members] if tier_3_role else []
        tier_2_users = [member.id for member in tier_2_role.members] if tier_2_role else []
        tier_1_users = [member.id for member in tier_1_role.members] if tier_1_role else []

        tier_3_users.extend([
            1360369492735168612,
            954588920203595796
        ])
        return {'tier_3': tier_3_users, 'tier_2': tier_2_users, 'tier_1': tier_1_users}

    @tasks.loop(minutes=5)
    async def get_prem(self):
        premium_tiers = await self.get_perms()
        await self.prem_db.delete_many({})
        await self.prem_db.insert_one({"premium_tier_3": premium_tiers['tier_3'], "premium_tier_2": premium_tiers['tier_2'], "premium_tier_1": premium_tiers['tier_1']})
        self.premium_cache['premium_users_tier_3'] = set(premium_tiers['tier_3']) # Update cache for tier 3
        self.premium_cache['premium_users_tier_2'] = set(premium_tiers['tier_2']) # Update cache for tier 2
        self.premium_cache['premium_users_tier_1'] = set(premium_tiers['tier_1']) # Update cache for tier 1

    @get_prem.before_loop
    async def before_get_prem(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=20)
    async def prem_user_validater(self):
        fnd = await self.prem_db.find_one()
        if fnd and 'premium_tier_3' in fnd and 'premium_tier_2' in fnd and 'premium_tier_1' in fnd: # Ensure fnd and premium keys exists
            premium_users_tier_3 = set(fnd['premium_tier_3'])
            premium_users_tier_2 = set(fnd['premium_tier_2'])
            premium_users_tier_1 = set(fnd['premium_tier_1'])
            all_premium_users = premium_users_tier_3.union(premium_users_tier_2, premium_users_tier_1) # Create a set of all premium users for validation

            for i in await self.lf_cc_db.find().to_list(length=100):
                if i['user_id'] not in all_premium_users: # Use the combined cached set for faster check
                    await self.sp.delete_many({"user_id": i['user_id']})
                    await self.lf_cc_db.delete_one({"user_id": i['user_id']})
                    await self.lf_mode_db.delete_one({"user_id": i['user_id']})

    @prem_user_validater.before_loop
    async def before_prem_user_validater(self):
        await self.bot.wait_until_ready()

    async def clear_premium(self, guild_id):
        await self.auto_reactions.delete_many({"guild_id": int(guild_id)})
        await self.prem_guilds.delete_one({"guild_id": int(guild_id)})
        self.premium_cache['premium_guilds'].pop(guild_id, None)

    @tasks.loop(minutes=10)
    async def cache_premium_guilds(self):
        self.premium_cache['premium_guilds'].clear()
        cached_guilds = {}
        async for doc in self.prem_guilds.find({}):
            cached_guilds[doc['guild_id']] = {
                "payer": doc['payer'],
                "date": doc['date'],
                "authorizer": doc['authorizer'],
                "transfer_status": doc.get('transfer_status', False)
            }
        self.premium_cache['premium_guilds'] = cached_guilds

    @cache_premium_guilds.before_loop
    async def before_cache_premium_guilds(self):
        await self.bot.wait_until_ready()

    @tasks.loop(minutes=15)
    async def premium_validater(self):
        fnd_prem_users_db = await self.prem_db.find_one()
        if fnd_prem_users_db and 'premium_tier_3' in fnd_prem_users_db and 'premium_tier_2' in fnd_prem_users_db and 'premium_tier_1' in fnd_prem_users_db:
            premium_users_tier_3 = set(fnd_prem_users_db['premium_tier_3'])
            premium_users_tier_2 = set(fnd_prem_users_db['premium_tier_2'])
            premium_users_tier_1 = set(fnd_prem_users_db['premium_tier_1'])
            all_premium_users = premium_users_tier_3.union(premium_users_tier_2, premium_users_tier_1)

            for doc in await self.prem_guilds.find({}).to_list(length=100):
                if doc['date'] != "N/A" and doc['date'] <= datetime.datetime.now() and int(doc['payer']) not in all_premium_users:
                    await self.clear_premium(guild_id=doc['guild_id'])

    @premium_validater.before_loop
    async def before_premium_validater(self):
        await self.bot.wait_until_ready()

    def get_user_activations_allowed(self, user_id):
        if user_id in self.premium_cache['premium_users_tier_3']: 
            return 5
        elif user_id in self.premium_cache['premium_users_tier_2']: 
            return 3
        elif user_id in self.premium_cache['premium_users_tier_1']:
            return 1
        return
    
    def get_user_premium_tier(self, user_id):
        if user_id in self.premium_cache['premium_users_tier_3']: 
            return 3
        elif user_id in self.premium_cache['premium_users_tier_2']: 
            return 2
        elif user_id in self.premium_cache['premium_users_tier_1']:
            return 1
        return 1

    async def get_user_premium_guilds_count(self, user_id):
        """Count the number of premium guilds activated by a user from the cache."""
        count = 0
        for guild_data in self.premium_cache['premium_guilds'].values():
            if guild_data['payer'] == user_id:
                count += 1
        return count


    @commands.group(invoke_without_subcommand=True, name='auth', aliases=['authorize'], description='Authorize premium on a server or person', usage='owner', brief='subcommand', help='```Syntax: auth (subcommand)\nExample: auth server 1182163748153196635```')
    @commands.is_owner()
    async def auth(self, ctx):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
        



    @auth.command(name='server', aliases=['guild'], description='Authorize premium access on a server', help='```Syntax: auth guild (server id)\nExample: auth guild 1182163748153196635```', usage='owner', brief='server id, payment, length')
    @commands.is_owner()
    async def auth_server(self, ctx, guild_id, activater: discord.User, length = None):
        guild = self.bot.get_guild(int(guild_id))
        if guild is None:
            return await utils.send_error(ctx, f"could not find a **server** with the ID **{guild_id}**")
        checker = self.premium_cache['premium_guilds'].get(guild.id) or await self.prem_guilds.find_one({"guild_id": guild.id})
        if checker is not None:
            return await utils.send_error(ctx, f"**premium** is already **activated** on that server")
        guild_name = guild.name
        guild_owner = guild.owner_id
        guild_memb = len(guild.members)
        auth_logs = self.bot.get_channel(1403796079090073818)
        date = None
        if length:
            ggg = humanfriendly.parse_timespan(length)
            date = datetime.datetime.now() + timedelta(seconds=ggg)
        await self.prem_guilds.insert_one({"guild_id": guild.id, "payer": activater.id, "date": date if date else 'N/A', "authorizer": ctx.author.id, "transfer_status": False})
        self.premium_cache['premium_guilds'][guild.id] = {"payer": activater.id, "date": date if date else 'N/A', "authorizer": ctx.author.id, "transfer_status": False}
        await utils.send_blurple(ctx, f"authorized **premium** on server id **{guild_id}**")
        await auth_logs.send(embed=discord.Embed(title=f"⭐ Premium Activation", description=f"**Server:** {guild_name} ({guild.id})\n**Members:** {guild_memb}\n**Owner:** <@{guild_owner}>\n\n**Premium Purchaser:** {activater.name} (<@{activater.id}>)\n**Date: {discord.utils.format_dt(datetime.datetime.now())}**\n**Until:** {discord.utils.format_dt(date) if date else 'forever'}", color=discord.Color.gold()).set_footer(text=f'Type: server'))

    @auth.command(name='find', aliases=['lookup'], description='Lookup a premium guild authorization.', usage='owner', brief='server id', help='```Syntax: auth lookup (server id)```')
    @commands.is_owner()
    async def auth_find(self, ctx, guild_id):
        guild_id = int(guild_id)
        exsists = self.premium_cache['premium_guilds'].get(guild_id) or await self.prem_guilds.find_one({"guild_id": guild_id})
        if exsists is None:
            return await utils.send_error(ctx, f"premium was **not** authorized on **{guild_id}**")
        embed = discord.Embed(description=f"**Payment by:** <@{exsists['payer']}>\n**Authorized until:** {discord.utils.format_dt(exsists['date']) if exsists['date'] != 'N/A' else 'forever'}\n**Authorized by:** <@{exsists['authorizer']}>\n**Transfer Status:** {'Transferred' if exsists.get('transfer_status', False) else 'Not Transferred'}", color=discord.Color.gold())
        embed.set_author(name='⭐ premium lookup', icon_url=ctx.guild.me.avatar, url='https://discord.gg/h3sUxstPJW')
        embed.timestamp = ctx.message.created_at
        embed.set_footer(text=ctx.author.display_name, icon_url=ctx.author.avatar)
        return await ctx.send(embed=embed)

    @auth.command(name='remove', aliases=['revoke', 'rem', 'remv'], description='Revoke a servers premium manually', usage='owner', brief='server id', help='```Syntax: auth revoke (server id)```')
    @commands.is_owner()
    async def auth_revoke(self, ctx, guild_id):
        guild_id = int(guild_id)
        exsists = self.premium_cache['premium_guilds'].get(guild_id) or await self.prem_guilds.find_one({"guild_id": guild_id})
        if exsists is None:
            return await utils.send_error(ctx, f"premium was **not** authorized on **{guild_id}**")
        await self.prem_guilds.delete_many({"guild_id": guild_id})
        await self.clear_premium(guild_id=guild_id)
        return await utils.send_blurple(ctx, f"Successfully **revoked** premium inside of **{guild_id}**")

    @auth.command(name='removeuser', description='Revoke all premium servers activated by a user')
    @commands.is_owner()
    async def auth_remove_user(self, ctx, user: discord.User):
        docs = await self.prem_guilds.find({"payer": user.id}).to_list(length=500)
        if not docs:
            return await utils.send_error(ctx, f"{user.mention} has no active premium servers")

        removed_guild_ids = []
        for doc in docs:
            guild_id = doc.get("guild_id")
            if guild_id is None:
                continue
            await self.clear_premium(guild_id=guild_id)
            removed_guild_ids.append(guild_id)

        if not removed_guild_ids:
            return await utils.send_error(ctx, f"No valid premium server records were found for {user.mention}")

        remaining = await self.prem_guilds.count_documents({"payer": user.id})
        preview = ", ".join(str(gid) for gid in removed_guild_ids[:10])
        if len(removed_guild_ids) > 10:
            preview += f" (+{len(removed_guild_ids) - 10} more)"

        return await utils.send_blurple(
            ctx,
            f"Removed **{len(removed_guild_ids)}** premium server activations for {user.mention}"
            f"**Guild IDs:** {preview}\n"
        )

    @commands.group(invoke_without_command=True, name='premium', aliases=['mp'], description='Manage your premium subscription', usage='premium', brief='subcommand', help='```Syntax: premium (subcommand)```')
    @utils.premium_only()
    async def manage_premium(self, ctx):
        if ctx.invoked_subcommand is None:
            tier = self.get_user_premium_tier(ctx.author.id)
            return await ctx.send(embed=discord.Embed(description=f"❤️ {ctx.author.mention}: Thank you for **supporting** kyos! You're currently a **tier {tier}** supporter",color=discord.Color.dark_gray()))

    @manage_premium.command(name='add', description='Activate premium on a server', help='```Syntax: premium add (server id)```', brief='server id', usage='premium')
    @commands.cooldown(1, 12, commands.BucketType.user)
    @utils.premium_only()
    async def manage_premium_add(self, ctx, guild_id: int):
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return await utils.send_error(ctx, f"No server found with ID **{guild_id}**.")

        existing = self.premium_cache['premium_guilds'].get(guild.id) or await self.prem_guilds.find_one({"guild_id": guild.id})
        if existing:
            return await utils.send_error(ctx, "Premium is already activated on this server.")

        activations_allowed = self.get_user_activations_allowed(ctx.author.id)
        current_activations = await self.get_user_premium_guilds_count(ctx.author.id)

        if current_activations >= activations_allowed:
            return await utils.send_error(ctx, f"You have reached the maximum number of server activations for your premium tier (`{current_activations}/{activations_allowed}` activations).")

        await self.prem_guilds.insert_one({"guild_id": guild.id, "payer": ctx.author.id, "date": 'N/A', "authorizer": ctx.author.id})
        self.premium_cache['premium_guilds'][guild.id] = {"payer": ctx.author.id, "date": 'N/A', "authorizer": ctx.author.id}

        return await utils.send_blurple(ctx, f"Premium has been successfully activated for **{guild.name}** (**{guild_id}**).")

    @manage_premium.command(name='remove', description='Deactivate premium from a server', help='```Syntax: premium remove (server id)```', brief='server id', usage='premium')
    @commands.cooldown(1, 12, commands.BucketType.user)
    @utils.premium_only()
    async def manage_premium_remove(self, ctx, guild_id: int):
        existing = self.premium_cache['premium_guilds'].get(guild_id) or await self.prem_guilds.find_one({"guild_id": guild_id})
        if not existing:
            return await utils.send_error(ctx, "Premium is not activated on this server.")

        if existing['payer'] != ctx.author.id:
            return await utils.send_error(ctx, "You are not the payer of this premium subscription.")

        await self.prem_guilds.delete_one({"guild_id": guild_id})
        await self.clear_premium(guild_id=guild_id)
        return await utils.send_blurple(ctx, f"Premium has been successfully removed from server ID **{guild_id}**.")

    @manage_premium.command(name='list', description='View all servers where you have premium activated', help='```Syntax: premium list```', brief='none', usage='premium')
    @commands.cooldown(1, 12, commands.BucketType.user)
    @utils.premium_only()
    async def manage_premium_list(self, ctx: Context):
        user_prem_servers = [gid for gid, data in self.premium_cache['premium_guilds'].items() if data['payer'] == ctx.author.id]
        if not user_prem_servers:
            return await utils.send_error(ctx, "You do not have premium activated on any servers.")

        embed = discord.Embed(title="Your Premium Servers", timestamp=ctx.message.created_at, color=discord.Color.dark_gray())
        guild_descriptions = []
        for guild_id in user_prem_servers:
            guild = self.bot.get_guild(guild_id)
            if guild:
                guild_descriptions.append(f"**{guild.name}** (**{guild.id}**)")

        embed.description = '\n'.join(guild_descriptions)

        return await ctx.paginate(embed)

    @manage_premium.command(name='transfer', usage='premium', brief='current gid, new gid', description='Transfer premium to a new server', help='```Syntax: premium transfer (current guild id) (new guild id)```')
    @commands.cooldown(1, 12, commands.BucketType.user)
    @utils.premium_only()
    async def manage_premium_transfer(self, ctx, current_guild_id: int, new_guild_id: int):
        existing = self.premium_cache['premium_guilds'].get(current_guild_id) or await self.prem_guilds.find_one({"guild_id": current_guild_id})
        if not existing:
            return await utils.send_error(ctx, "Premium is not activated on this server.")

        if existing['payer'] != ctx.author.id:
            return await utils.send_error(ctx, "You are not the payer of this premium subscription.")

        if existing.get('transfer_status', False):
            return await utils.send_error(ctx, "You have already transferred this premium subscription once and cannot do so again.")

        new_guild = self.bot.get_guild(new_guild_id)
        if not new_guild:
            return await utils.send_error(ctx, f"No server found with ID **{new_guild_id}**.")

        if self.premium_cache['premium_guilds'].get(new_guild_id) or await self.prem_guilds.find_one({"guild_id": new_guild_id}):
            return await utils.send_error(ctx, "The new server already has premium activated.")
        
        await self.prem_guilds.delete_one({"guild_id": current_guild_id})
        self.premium_cache['premium_guilds'].pop(current_guild_id, None)

        await self.prem_guilds.insert_one({
            "guild_id": new_guild.id,
            "payer": ctx.author.id,
            "date": existing['date'],
            "authorizer": existing['authorizer'],
            "transfer_status": True
        })
        self.premium_cache['premium_guilds'][new_guild.id] = {
            "payer": ctx.author.id,
            "date": existing['date'],
            "authorizer": existing['authorizer'],
            "transfer_status": True
        }

        return await utils.send_blurple(ctx, f"Premium has been successfully transferred from **{current_guild_id}** to **{new_guild.name}** (**{new_guild_id}**).")


async def setup(bot):
    await bot.add_cog(premium(bot))