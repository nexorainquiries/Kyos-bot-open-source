import discord, typing
from discord.ext import commands
import kyos_core.utils as utils
from datetime import datetime, date
from _db_initiator import db
from helpers.context import Context
import kyos_core.confirm as confirmation

class fakepermissions(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.fakeperms_db = db['fakeperms']
        self.errorcol = discord.Color.red() # error color
        self.urgecolor = discord.Color.red() # exclamation color
        self.success = discord.Colour.dark_gray() #theme
        self.checkmoji = "<:check:1340315223055269909>" # success emoji
        self.xmoji = "<:cross:1340315221499187321> " # unsuccessful emoji
        self.urgentmoji = "⚠️" # exclamation emoji

    @commands.group(aliases = ['fp', 'fake', 'f', 'fakepermissions'], description='Give a user and/or role moderator permissions solely through kyos', help='```Syntax: fakepermissions (subcommand) (argument)\nExample: fakepermissions add @kk.apo ban members```')
    @utils.server_owner()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def fakeperms(self,ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            print(e)

    @fakeperms.command(
        aliases = ['create', 'grant'],
        description = 'Allow a certain user a role to have perms through the bot rather than the server',
        brief = 'member or role, permission',
        usage = 'server owner',
        help = '```Syntax: fakepermissions add (argument) (permission)\nExample: fakepermissions add @kapo ban members```'
    )
    @commands.cooldown(2, 5, commands.BucketType.member)
    @utils.server_owner()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def add(self, ctx, arg: typing.Union[discord.Role, discord.Member], *, permission):
        permissions = ['ban members', 'kick members', 'administrator', 'manage roles', 'manage channels', 'moderate members', 'manage nicknames', 'manage messages', 'manage threads']
        if permission.lower() not in permissions:
            perms_format = "\n".join(permissions)
            return await utils.send_issue(ctx, f'Invalid fake permission. Choose from these:\n```{perms_format}```')
        check = await self.fakeperms_db.find_one({"guild_id": ctx.guild.id, 'object': arg.id})
        if check:
            if permission.lower() in check['fakeperms']:
                return await utils.send_error(ctx, f"{arg.mention} already has the **{permission.lower()}** permission.")
            else:
                await self.fakeperms_db.update_one({"guild_id": ctx.guild.id, 'object': arg.id}, { "$push": { "fakeperms": str(permission.lower())}})
                return await utils.send_blurple(ctx, f"{arg.mention} has been **granted** the **{permission.lower()}** permission.")
        else:
            await self.fakeperms_db.insert_one({"guild_id": ctx.guild.id, 'object': arg.id, "fakeperms": [str(permission.lower())], "creator": ctx.author.id, 'time': datetime.now()})
            return await utils.send_blurple(ctx, f"{arg.mention} has been **granted** the **{permission.lower()}** permission.")

    @fakeperms.command(
        aliases = ['rem', 'del', 'delete'],
        description = "Removes a certain fake permission from the role or member provided.",
        brief = 'member, role, permission',
        usage = 'server owner',
        help = '```Syntax: fakepermissions remove (object) (permission)\nExample: fakepermissions remove @kapo ban members```'
    )
    @utils.server_owner()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def remove(self, ctx, arg: typing.Union[discord.Role, discord.Member, str], *, permission = None):
        permissions = ['ban members', 'kick members', 'administrator', 'manage roles', 'manage channels', 'moderate members', 'manage nicknames', 'manage messages', 'manage threads']
        if arg == "all":
            await self.fakeperms_db.delete_many({"guild_id": ctx.guild.id})
            return await utils.send_blurple(ctx, f"Successfully removed **all** fakeperms.")
        if permission is None:
            raise commands.MissingRequiredArgument(["permission"])
        check = await self.fakeperms_db.find_one({"guild_id": ctx.guild.id, 'object': arg.id})
        if permission.lower() in check['fakeperms']:
            await self.fakeperms_db.update_one({ "guild_id": ctx.guild.id, 'object': arg.id}, {"$pull": {"fakeperms": str(permission.lower())}})
            return await utils.send_blurple(ctx, f"revoked **{permission.lower()}** for {arg.mention}")
        if permission == "all":
            await self.fakeperms_db.delete_one({ "guild_id": ctx.guild.id, 'object': arg.id})
            return await utils.send_blurple(ctx, f"revoked **all** fake permissions for {arg.mention}")
        else:
            perms_format = "\n".join(permissions)
            return await utils.send_error(ctx, f'Invalid fake permission. Choose from these:\n```{perms_format}```')

    @fakeperms.command(name='clear', aliases=['remall', 'rall', 'delall'], description='Delete all fake permissions', usage = 'server owner', brief='none', help='```Syntax: fakepermissions clear```')
    @utils.server_owner()
    @commands.cooldown(1, 15, commands.BucketType.member)
    async def fp_clear(self, ctx: commands.Context):
        check = await self.fakeperms_db.count_documents({ "guild_id": ctx.guild.id })
        if check >= 1:
            yes = discord.Embed(description=f"{ctx.author.mention}: Are you sure you\'d like to delete **all** fake permissions?", color=discord.Color.red())
            msg = await ctx.send(embed=yes)
            async def confirm():
                await self.fakeperms_db.delete_many({ "guild_id": ctx.guild.id })
                await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Deleted **{check}** fakepermission(s)", color=discord.Color.green()))

            async def cancel():
                await msg.edit(view=None, embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Process cancelled...", color=discord.Color.dark_gray()))
                pass

            confirmed:bool = await confirmation.confirm(self, ctx, msg)
            if confirmed:
                await confirm()
            else:
                await cancel()
        else:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **fake permissions** have been setup", color=discord.Color.dark_gray()))

    @fakeperms.command(
        aliases=['list', 'all'],
        description='View all the fake permissions in your server.',
        brief='None',
        usage='administrator',
        help='```Example: fakepermissions view```'
    )
    @utils.server_owner()
    @commands.cooldown(2, 7, commands.BucketType.member)
    async def view(self, ctx: Context):
        check = await self.fakeperms_db.find_one({"guild_id": ctx.guild.id})
        if check:
            check_existing = self.fakeperms_db.find({"guild_id": ctx.guild.id})
            objects = []
            permissions = []
            for thing in await check_existing.to_list(length=50):
                obj = thing['object']
                perm = thing['fakeperms']
                try:
                    get_arg = ctx.guild.get_role(thing['object'])
                    objects.append(str(get_arg.mention))
                except:
                    objects.append(f"<@{thing['object']}>")
                permissions.append(perm)

            response = [f"{obj} has **{', '.join(perm)}**" for obj, perm in zip(objects, permissions)]
            rows = []
            content = discord.Embed(title='Fake Permissions', description="", color=discord.Color.blue())
            content.set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.guild.me.avatar.url)
            content.timestamp = ctx.message.created_at

            for count, i in enumerate(response, start=1):
                rows.append(f"{i}")
            
            content.description = "\n".join(rows)
            await ctx.paginate(content)
        else:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **fake permissions** have been setup", color=discord.Color.dark_gray()))

async def setup(bot):
    await bot.add_cog(fakepermissions(bot))