import discord, asyncio, kyos_core.confirm as cop_is_gae
from discord.ext import commands, tasks
from _db_initiator import db
from typing import List
import discord.ui
from helpers.utilities.handler import ensure_future
import kyos_core.utils as utils
from helpers.context import Context

checkmoji = "<:check:1340315223055269909>"
xmoji = "<:cross:1340315221499187321> "
loading = "<a:kyos_loading:1221900467135582331>"
lock = "<:lock_kyos:1220549500863778876>"
errorcol = discord.Color.brand_red()
normalcol = discord.Color.dark_gray()

class autoroles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.database_autoroles = db['autorole']
        self.cache = {}
        self.cacheAutoroles.start()
        self.jail_guilddb = db["guildJail"]

    @tasks.loop(minutes=60)
    async def cacheAutoroles(self):
        getAutoroles = self.database_autoroles.find({})
        guild_ids = []
        autoroles = []
        for i in await getAutoroles.to_list(length=999):
            get_guilds = i['guild_id']
            get_autoroles = i['autoroles']
            guild_ids.append(get_guilds)
            autoroles.append(get_autoroles)
        self.cache = {guild_ids: {'autoroles': autoroles} for (guild_ids, autoroles) in zip(guild_ids, autoroles)}

    @cacheAutoroles.before_loop
    async def before_cacheAutoroles(self):
        await self.bot.wait_until_ready()

    @commands.group(
        aliases = ['auto', 'autoroles', 'jr', 'joinroles', 'joinrole'],
        usage = 'manage_roles',
        description = 'Set a role that users will automatically be added to upon joining.',
        brief = 'role',
        help = "```Syntax: autorole (subcommand) (argument)\nExample: autorole add @Users```"
    )
    @commands.guild_only()
    async def autorole(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            print(e)

    @autorole.command(
        name='add',
        usage='manage_roles',
        description='Set a role that users will automatically be added to upon joining',
        brief='role',
        help="""```Syntax: autorole add (role)\nExample: autorole add @Users```"""
    )
    @commands.cooldown(1, 4, commands.BucketType.user)
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    async def autorole_add(self, ctx, role: discord.Role):
        guild_id = ctx.guild.id
        author = ctx.author
        
        if await utils.an_dangerous_role(role):
            return await utils.send_issue(ctx, f"**Dangerous** roles cannot be set as **autoroles** ({role.mention})")
        cached_roles = self.cache.get(guild_id, {}).get('autoroles', [])
        
        if len(cached_roles) >= 2:
            return await utils.send_issue(ctx, f"A **maximum** of `2` autoroles may be set. Sorry.")
        
        if role.id in cached_roles:
            return await utils.send_issue(ctx, f"{role.mention} is already an **existing** autorole")
        
        if role.position >= author.top_role.position and author != ctx.guild.owner:
            return await utils.send_issue(ctx, f"You cannot set {role.mention} as an autorole - you're too **low** on the hierachy")
        
        if role.position >= ctx.guild.me.top_role.position:
            return await utils.send_issue(ctx, f"{role.mention} is higher than me on the hierachy - it cannot be set as an autorole")
        

        self.cache.setdefault(guild_id, {'autoroles': []})['autoroles'].append(role.id)
        
        await ensure_future(self.database_autoroles.update_one({"guild_id": guild_id}, {"$push": {"autoroles": role.id}}, upsert=True))
        
        return await utils.send_blurple(ctx, f"{role.mention} will now be assigned to **new members**")


    @autorole.command(
        name='remove',
        usage='manage_roles',
        description='Remove a current existing autorole',
        brief='role',
        help="```Syntax: autorole remove (role)\nExample: autorole remove @Users```",
        aliases=['del', 'rem', 'dele']
    )
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def autorole_remove(self, ctx, role: discord.Role):
        guild_id = ctx.guild.id

        if guild_id not in self.cache or "autoroles" not in self.cache[guild_id]:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoroles** have been setup", color=discord.Color.dark_gray()))

        role_list = self.cache[guild_id]['autoroles']

        if role.id not in role_list:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: {role.mention} is not as **existing** autorole", color=discord.Color.dark_gray()))

        role_list.remove(role.id)

        await ensure_future(self.database_autoroles.update_one({"guild_id": guild_id}, {"$pull": {"autoroles": role.id}}))

        return await utils.send_blurple(ctx, f"{role.mention} will no longer be assigned to new members")

    @autorole.command(
        name='clear',
        usage = 'manage_roles',
        description = 'Clear all existing autoroles in your server',
        brief = 'None',
        aliases=['removeall'],
        help = "```Syntax: autorole clear\nExample: autorole clear```"
        )
    @utils.guild_perms(manage_roles=True, manage_guild=True)
    @commands.cooldown(1, 12, commands.BucketType.user)
    async def autorole_clear(self, ctx):
        if ctx.guild.id not in self.cache:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoroles** have been setup", color=discord.Color.dark_gray()))

        yes = discord.Embed(description=f"{ctx.author.mention}: **Are you sure you want to clear all autoroles in your server?**", color=normalcol)
        msg = await ctx.send(embed=yes)
        async def confirm():
            await self.database_autoroles.delete_many({ "guild_id": ctx.guild.id })
            del self.cache[ctx.guild.id]
            await msg.edit(view=None, embed=discord.Embed(description=f"{checkmoji} {ctx.author.mention}: **Reset** autorole - no longer giving roles to new members", color=normalcol))

        async def cancel():
            await msg.edit(view=None, embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: Process cancelled", color=normalcol))
            pass

        confirmed:bool = await cop_is_gae.confirm(self, ctx, msg)
        if confirmed:
            await confirm()
            self.cacheAutoroles.restart()
        else:
            await cancel()

    @autorole.command(
        name='view',
        usage = 'manage_roles',
        description = 'View all the currently existing autoroles',
        brief = 'None',
        help = "```Syntax: autorole view\nExample: autorole view```",
        aliases=['list', 'ls', 'viewall']
    )
    @utils.guild_perms(manage_roles=True)
    @commands.cooldown(1, 5, commands.BucketType.member)
    async def autorole_list(self, ctx: Context):
        if ctx.guild.id not in self.cache:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoroles** have been setup", color=discord.Color.dark_gray()))
        rows = []
        content = discord.Embed(title='Autoroles List', color=discord.Color.dark_gray(), timestamp=ctx.message.created_at)

        cache_r = self.cache.get(ctx.guild.id, {}).get('autoroles', [])
        if len(cache_r) == 0:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **autoroles** have been setup", color=discord.Color.dark_gray()))
        content.description = '\n'.join([f"<@&{i}>" for i in cache_r])
        await ctx.paginate(content)



    @commands.Cog.listener("on_member_join")
    async def autorole_events(self, member):
        # jail_role_find = discord.utils.find(lambda r: r.name == 'jailed', member.guild.roles)
        # if await utils.is_jailed(guild=member.guild, member=member) == True and jail_role_find:
        #     try:
        #         await member.add_roles(jail_role_find, reason='automation: previously jailed')
        #         return
        #     except Exception as e:
        #         print(f"\nJail autoroling error in {member.guild.id}: {e}\n");return
            
        try:
            check = self.cache[member.guild.id]
        except KeyError:
            return
        data = self.cache[member.guild.id]
        results = data['autoroles']
        for i in results:
            role = member.guild.get_role(i)
            if role is None:
                await self.database_autoroles.update_one({ "guild_id": member.guild.id }, { "$pull": { "autoroles": i }})
                self.cacheAutoroles.restart()
            if await utils.an_dangerous_role(role):
                await member.guild.owner.send(embed=discord.Embed(description=f"An autorole inside the server **{member.guild.name}** has been detected with **moderation permissions!** - This has now been `removed`\n**Role ID:** {role.id}", color=errorcol))
                await self.database_autoroles.update_one({ "guild_id": member.guild.id }, { "$pull": { "autoroles": role.id }})
                self.cache.setdefault(member.guild.id, {'autoroles': []})['autoroles'].remove(role.id)
            else:
                await ensure_future(member.add_roles(role, reason="autoroles: gave role"))

async def setup(bot):
    await bot.add_cog(autoroles(bot))