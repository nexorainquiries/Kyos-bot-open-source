import discord_games as games
import discord
import kyos_core.utils as utils
from discord.ext import commands
from discord_games.rps import RockPaperScissors
from _db_initiator import db

async def predicate(ctx):
    eco_db = db['economy']
    user = await eco_db.find_one({"user_id": ctx.author.id})
    if user is None:
        await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No account found for **{ctx.author.display_name}**", color=discord.Color.dark_gray()))
        return False
    return True


from discord_games.connect_four import ConnectFourGame, ConnectFourView
class games(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.dbb = db['economy']

    @commands.group(invoke_without_subcommand=True, description='Play games all through kyos!', usage='none', brief='subcommand', aliases=['games'], help='```Syntax: game (subcommand)\nExample: game c4 @kapo```')
    @commands.cooldown(1, 7, commands.BucketType.member)
    async def game(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, commands=ctx.command.qualified_name)
        except Exception as e:
            print(e) 

    @commands.hybrid_command(
        name="connect4",
        aliases = ['c4'],
        description='Start a game of connect 4 with another member!',
        help='```Syntax: game c4 (member)\nExample: game c4 @kapo```',
        brief='member',
        with_app_command=True,
        usage='none'
    )
    @commands.cooldown(1, 60, commands.BucketType.guild)
    async def connect4(self, ctx: commands.Context[commands.Bot], opponent: discord.Member):

        if opponent.bot or opponent == ctx.author:
            return await ctx.deny("Please choose a valid human opponent.")

        await self.dbb.update_one({"user_id": ctx.author.id}, {"$inc": {"bank_balance": int(50000)}})
        game = ConnectFourGame(ctx.author, opponent)
        view = ConnectFourView(game, ctx)
        embed = discord.Embed(description=game.get_status())
        view.message = await ctx.send(game.board_string(), embed=embed, view=view)

    @commands.hybrid_command(
        name="rockpaperscissors",
        description="Play rock paper scissors!",
        with_app_command=True,
        help='```Syntax: rockpaperscissors\nExample: rockpaperscissors```',
        aliases=["rps"]
    )
    @commands.cooldown(2, 10, commands.BucketType.guild)
    async def rockpaperscissors(self, ctx: commands.Context):
        await self.dbb.update_one({"user_id": ctx.author.id}, {"$inc": {"bank_balance": int(50000)}})
        await RockPaperScissors.start(ctx)


async def setup(bot):
    await bot.add_cog(games(bot))