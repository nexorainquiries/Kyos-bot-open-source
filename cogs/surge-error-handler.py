import discord
from discord.ext import commands
from kyos import bot

class ExceptionHandler(commands.Cog):
	def __init__(self, bot):
		self.bot = bot

		bot.tree.error(coro = self.__dispatch_to_app_command_handler)

	async def __dispatch_to_app_command_handler(self, interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
		self.bot.dispatch("app_command_error", interaction, error)

	@commands.Cog.listener("on_app_command_error")
	async def get_app_command_error(self, interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
		if isinstance(error, discord.app_commands.MissingPermissions):
			cmdmissingperms = discord.Embed(
				description=f"⚠️: You are missing the `{', '.join(error.missing_permissions)}` permission(s)",
				color=discord.Color.blue()
			)
			await interaction.followup.send(embed=cmdmissingperms)
			return
		elif isinstance(error, discord.app_commands.BotMissingPermissions):
			botcmdmissingperms = discord.Embed(
				description=f"⚠️️: Kyos is missing the following permissions in order to run this command: `{', '.join(error.missing_permissions)}`",
				color=discord.Color.blue()
			)
			await interaction.followup.send(embed=botcmdmissingperms)
			return     
		elif isinstance(error, discord.app_commands.errors.CommandInvokeError):
			cmdinvokeerr = discord.Embed(
				description="❗ Invalid command usage or there is an internal error. If an interal error, please contact the developers [here](https://discord.gg/h3sUxstPJW)",
				color=discord.Color.blue()
			)
			await interaction.followup.send(embed=cmdinvokeerr)
			return 
		
async def setup(bot):
    await bot.add_cog(ExceptionHandler(bot))