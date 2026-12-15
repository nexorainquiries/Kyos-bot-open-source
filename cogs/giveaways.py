import kyos_core.utils as utils
from discord.ext.commands import CommandError
import json
import random
import datetime
import humanfriendly
from discord.ext import commands, tasks
from discord import Embed, TextChannel

class WrongMessageLink(CommandError):
    def __init__(self, message: str = "**invalid** message"):
        self.message = message
        super().__init__(self.message)

class ValidMessage(commands.MessageConverter):
    async def convert(self, ctx: commands.Context, argument: str):
        try:
            message = await super().convert(ctx, argument)
        except:
            raise commands.BadArgument("**invalid** message")

        if message.guild.id != ctx.guild.id:
            raise WrongMessageLink()

        return message

import discord

def strip_codeblock(content):
    if content.startswith('```') and content.endswith('```'):
        return content.strip('```')
    return content.strip('` \n')

class Flags(commands.FlagConverter, prefix='--', delimiter=' ', case_insensitive=True):
    @classmethod
    async def convert(cls, ctx, argument: str):
        argument = strip_codeblock(argument).replace(' —', ' --')
        
        if '--ping' in argument or '--pingall' in argument or '--notify' in argument:
            argument = argument.replace('--ping', '--ping on').replace('--pingall', '--pingall on').replace('--notify', '--notify on')
        
        return await super().convert(ctx, argument)

    prize: str
    duration: str = "1h"
    winners: int = 1
    ping: str = commands.Flag(
        name='ping',
        aliases=["pingall", "notify"],
        default=None
    )
    channel: discord.TextChannel = None

from _db_initiator import db
hrr = db['giveaways']

async def gwend_task(bot, result, date: datetime.datetime):
    global hrr
    winners = result["winners"]
    channel_id = result["channel_id"]
    message_id = result["message_id"]
    if channel := bot.get_channel(channel_id):
        if not channel.guild.chunked:
            await channel.guild.chunk(cache=True)

        try:
            message = await channel.fetch_message(message_id)
            if message.reactions:
                reaction = message.reactions[0]
                users = [user async for user in reaction.users() if not user.bot]
                wins = []
                if len(users) < winners:
                    embed = Embed(
                        color=discord.Color.dark_gray(),
                        title=message.embeds[0].title,
                        description=f"Hosted by: <@!{result['hoster']}>\n\nNot enough entries to determine the winners!",
                    )
                    await message.edit(embed=embed, view=None)
                    hrr.delete_many({"message_id": message_id}) 
                else:
                    wins = random.sample(users, winners)
                    embed = Embed(
                        color=discord.Color.dark_gray(),
                        title=message.embeds[0].title,
                        description=f"Ended <t:{int(date.timestamp())}:R>\nHosted by: <@!{result['hoster']}>",
                    ).add_field(
                        name="Winners",
                        value="\n".join([f"**{winner}** ({winner.id})" for winner in wins]),
                    )
                    await message.edit(embed=embed, view=None)
                    await message.reply(
                        f"Congratulations " + "\n".join([f"<@{winner.id}>" for winner in wins]) + f"! You've won the **{message.embeds[0].title}** giveaway!"
                    )
                    hrr.delete_many({"message_id": message_id}) 
        except Exception as e:
            hrr.delete_many({"message_id": message_id}) 
            print(f"Error in gwend_task: {e}")

class giveaway(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.emoji = "🎉"
        self.description = "Giveaway commands"
        self.data_b = db['giveaways']
        self.gw_loop.start()
        
    @tasks.loop(seconds=5)
    async def gw_loop(self):
        results = self.data_b.find({})
        date = datetime.datetime.now()
        for result in await results.to_list(length=999):
            if date > result["duration"]:
                await gwend_task(self.bot, result, date)
                
    @gw_loop.before_loop
    async def before_gw_loop(self):
        await self.bot.wait_until_ready()

    @commands.command(aliases=['gnew', 'gcr'], description='Create a new giveaway', brief='flags', help='```Syntax: gcreate (flags)\nExample: gcreate --prize Premium --duration 5h```', usage="manage server")
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 20, commands.BucketType.user)
    async def gcreate(self, ctx: commands.Context, *, flags: Flags):
        return await ctx.invoke(
            self.bot.get_command("giveaway create"), flags=flags
        )

    @commands.command(aliases=['gview', 'glistall', 'gall'], description='View all active giveaways', usage='manage server')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def glist(self, ctx: commands.Context):
        return await ctx.invoke(self.bot.get_command("giveaway list"))

    @commands.command(usage="manage_server", description='Delete an active giveaway', brief='message', aliases=['gcancel', 'gstop'], help='```Syntax: gend (message)```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def gend(self, ctx: commands.Context, message: ValidMessage):
        await ctx.invoke(self.bot.get_command("giveaway end"), message=message)

    @commands.command(usage="manage server", description='Redraw the winners of a giveaway', aliases=['gredraw', 'gredo'], brief='message', help='```Syntax: greroll (message)```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 20, commands.BucketType.user)
    async def greroll(self, ctx: commands.Context, message: ValidMessage):
        await ctx.invoke(self.bot.get_command("giveaway reroll"), message=message)

    @commands.group(invoke_without_command=True, aliases=["gw"], description='Commands for managing giveaways', usage='manage server', help='```Syntax: giveaway (subcommand)\nExample: giveaway list```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def giveaway(self, ctx: commands.Context): 
        return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)

    @giveaway.command(name="end", description='Delete an active giveaway', brief='message', aliases=['cancel', 'stop'], usage="manage server", help='```Syntax: giveaway end (message)```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def gw_end(self, ctx: commands.Context, message: ValidMessage):
        check = await self.data_b.find_one({"guild_id": ctx.guild.id, "message_id": message.id})
        if check is None:
            return await utils.send_error(ctx, f"that **giveaway** does not **exist**")
        await self.data_b.delete_one({"guild_id": ctx.guild.id, "message_id": message.id})
        return await utils.send_blurple(ctx, f"Successfully **deleted** the **{check['title']}** giveaway hosted by <@{check['hoster']}>")
        

    @giveaway.command(name="reroll", usage="manage server", description='Redraw the winners of a giveaway', aliases=['redraw', 'redo'], brief='message', help='```Syntax: giveaway reroll (message)```')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 20, commands.BucketType.user)
    async def gw_reroll(self, ctx: commands.Context, message: ValidMessage):
        check = await self.data_b.find_one({"guild_id": ctx.guild.id, "message_id": message.id})
        if check is None:
            return await utils.send_error(ctx, f"that **giveaway** does not **exist**")
        reaction = message.reactions[0]
        users = [user async for user in reaction.users() if not user.bot]
        if len(users) < check['winners']:
            return await utils.send_error(ctx, f"**insufficient** users entered the giveaway")
        wins = random.sample(users, check['winners'])
        congrats = "\n".join([f"<@{winner.id}>" for winner in wins])
        return await utils.send_blurple(ctx, f"Congratulations {congrats}! You won the **{message.embeds[0].title}** giveaway!")
        

    @giveaway.command(name="list", aliases=['view', 'listall', 'all'], description='View all active giveaways', usage='manage server')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def gw_list(self, ctx: commands.Context):
        results = self.data_b.find({"guild_id": ctx.guild.id})
        if results is None:
            return await utils.send_error(ctx, f"no **giveaways** found")
        rows = []
        for index, result in enumerate(await results.to_list(length=2), start=1):
            cid = result['channel_id']
            mid = result['message_id']
            hoster = result['hoster']
            title = result['title']
            ends = result['duration']
            dttime = discord.utils.format_dt(ends, style='R')
            rows.append(f"`{index}.` **{title}** by <@{hoster}> - Ends **{dttime}** - [Message](https://discord.com/channels/{ctx.guild.id}/{cid}/{mid})")
        if len(rows) == 0:
            return await utils.send_error(ctx, f"no **giveaways** found")
        embed = discord.Embed(color=discord.Color.dark_gray())
        embed.set_author(name='ongoing giveaways', icon_url=ctx.guild.icon if ctx.guild.icon else None)
        embed.timestamp = ctx.message.created_at
        embed.description = '\n'.join(rows)
        return await ctx.send(embed=embed)
    
    @giveaway.command(name="create", aliases=['new', 'cr'], description='Create a new giveaway', brief='flags', help='```Syntax: giveaway create (flags)\nExample: giveaway create --prize Premium --duration 5h```', usage="manage server")
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 20, commands.BucketType.user)
    async def gw_create(self, ctx: commands.Context, *, flags: Flags):
        rrr = await self.data_b.count_documents({"guild_id": ctx.guild.id})
        if rrr >= 1 and not await utils.is_server_premium2(ctx):
            return await utils.send_error(ctx, f"You **cannot** have more than **1** giveaway at a time")
        if await utils.is_server_premium2(ctx) and rrr >= 5:
            return await utils.send_error(ctx, f"You **cannot** have more than **5** giveaway at a time") 
        channel = ctx.channel
        try:
            seconds = humanfriendly.parse_timespan(flags.duration)
        except humanfriendly.InvalidTimespan:
            return await utils.send_error(ctx, f"Invalid **duration** flag, run `{ctx.prefix}help giveaway create`")
    
        try:
            winners = int(flags.winners)
        except ValueError:
            return await utils.send_error(ctx, f"Invalid **winners** flag, run `{ctx.prefix}help giveaway create`")

        embed = Embed(
            color=discord.Color.dark_gray(),
            title=flags.prize,
            description=f"React with 🎉 to **enter** the giveaway.\n**Ends:** <t:{int((datetime.datetime.now() + datetime.timedelta(seconds=seconds)).timestamp())}> (<t:{int((datetime.datetime.now() + datetime.timedelta(seconds=seconds)).timestamp())}:R>)\n**Winners:** {winners}\n**Hosted by:** {ctx.author.display_name}",
        )
        chan = ctx.channel if not flags.channel else flags.channel
        mes = await chan.send(content='@here' if flags.ping else '', embed=embed)
        await mes.add_reaction("🎉")
        await self.data_b.insert_one({"guild_id": ctx.guild.id, "title": flags.prize, "hoster": ctx.author.id, "message_id": mes.id, "channel_id": channel.id, "winners": winners, "duration": datetime.datetime.now() + datetime.timedelta(seconds=seconds)})
        return await ctx.message.add_reaction("✅")
    
async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(giveaway(bot))
