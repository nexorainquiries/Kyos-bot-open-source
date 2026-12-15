from __future__ import annotations

import random
import asyncio
from typing import ClassVar, Optional

import discord
from discord.ext import commands

from .utils import DiscordColor, DEFAULT_COLOR


class RockPaperScissorsView(discord.ui.View):
    def __init__(self, ctx: commands.Context, bot_choice: str, timeout: float = 15.0):
        super().__init__(timeout=timeout)
        self.ctx = ctx
        self.user = ctx.author
        self.bot_choice = bot_choice
        self.user_choice: Optional[str] = None
        self.message: Optional[discord.Message] = None
        self.done_event = asyncio.Event()

    OPTIONS: ClassVar[dict[str, str]] = {
        "🪨": "Rock",
        "✂️": "Scissors",
        "📰": "Paper",
    }

    BEATS: ClassVar[dict[str, str]] = {
        "🪨": "✂️",
        "✂️": "📰",
        "📰": "🪨",
    }

    def check_win(self, bot_choice: str, user_choice: str) -> bool:
        return self.BEATS[user_choice] == bot_choice

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user == self.user

    async def disable_all(self):
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        await self.message.edit(view=self)

    async def handle_result(self, emoji: str, interaction: discord.Interaction):
        self.user_choice = emoji
        result = None

        if self.user_choice == self.bot_choice:
            result = f"**Tie!** We both picked {emoji}"
        elif self.check_win(self.bot_choice, self.user_choice):
            result = f"**You won!** You picked {emoji} and I picked {self.bot_choice}."
        else:
            result = f"**You lost!** I picked {self.bot_choice} and you picked {emoji}."

        embed = discord.Embed(
            title="Rock Paper Scissors",
            description=result,
            color=discord.Color.green(),
        )
        await interaction.response.edit_message(embed=embed, view=self)
        self.done_event.set()
        self.stop()

    @discord.ui.button(label="Rock", emoji="🪨", style=discord.ButtonStyle.secondary)
    async def rock_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_result("🪨", interaction)

    @discord.ui.button(label="Scissors", emoji="✂️", style=discord.ButtonStyle.secondary)
    async def scissors_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_result("✂️", interaction)

    @discord.ui.button(label="Paper", emoji="📰", style=discord.ButtonStyle.secondary)
    async def paper_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_result("📰", interaction)


class RockPaperScissors:
    @staticmethod
    async def start(
        ctx: commands.Context,
        *,
        timeout: Optional[float] = 15.0,
        embed_color: DiscordColor = DEFAULT_COLOR,
    ) -> discord.Message:
        """
        Starts the Rock Paper Scissors game using buttons.
        """
        bot_choice = random.choice(("🪨", "✂️", "📰"))
        view = RockPaperScissorsView(ctx, bot_choice, timeout=timeout)

        embed = discord.Embed(
            title="Rock Paper Scissors",
            description="Click a button to play!",
            color=embed_color,
        )
        embed.set_author(name=f"{ctx.author.name.lower()} vs kyos", icon_url=ctx.me.avatar.url)

        view.message = await ctx.send(embed=embed, view=view)

        try:
            await asyncio.wait_for(view.done_event.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            await view.disable_all()
            timeout_embed = discord.Embed(
                title="Rock Paper Scissors",
                description="Timed out! You took too long to respond.",
                color=discord.Color.red(),
            )
            await view.message.edit(embed=timeout_embed, view=view)

        return view.message
