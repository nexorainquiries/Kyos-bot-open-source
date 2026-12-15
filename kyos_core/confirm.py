import discord
from discord.ext import commands
from discord.enums import ButtonStyle
from typing import Optional

async def confirm(
    cog: commands.Cog,
    ctx: commands.Context,
    msg: discord.Message,
    invoker: Optional[discord.User] = None,
    invoked: Optional[discord.User] = None,
    timeout: float = 180,
) -> Optional[bool]:
    """
    Waits for a yes/no button click before continuing.

    Returns True if confirmed, False if cancelled, None if timed out.
    """
    invoker = invoker or ctx.author
    invoked = invoked or ctx.author
    view = Confirm(invoker=invoker, invoked=invoked, timeout=timeout)
    await msg.edit(view=view)
    await view.wait()  # pause until timeout or stop()
    return view.value


class Confirm(discord.ui.View):
    def __init__(
        self,
        invoker: discord.User,
        invoked: discord.User,
        *,
        timeout: Optional[float] = None,
    ):
        super().__init__(timeout=timeout)
        self.value: Optional[bool] = None
        self.invoker = invoker
        self.invoked = invoked

    @discord.ui.button(emoji="✅", style=ButtonStyle.green, custom_id="confirm_yes")
    async def _yes(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self._handle(interaction, True)

    @discord.ui.button(emoji="❌", style=ButtonStyle.red, custom_id="confirm_no")
    async def _no(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self._handle(interaction, False)

    async def _handle(self, interaction: discord.Interaction, decision: bool):
        user = interaction.user

        # Only the invoker may confirm; invoker or invoked may cancel
        if decision:
            if user.id != self.invoker.id:
                await self._deny(interaction)
                return
        else:
            if user.id not in (self.invoker.id, self.invoked.id):
                await self._deny(interaction)
                return

        self.value = decision
        await interaction.response.defer()  # acknowledge without sending a message
        self.stop()

    async def _deny(self, interaction: discord.Interaction):
        embed = discord.Embed(
            description=f"⚠️ {interaction.user.mention}: You cannot interact with this.",
            color=0xFAA61A,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
