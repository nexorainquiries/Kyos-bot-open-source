import discord
from discord.ext import commands
from discord.ui import View, Button
from typing import Optional, Union

RED = "🔴"
BLUE = "🔵"
BLANK = "⬛"


class ConnectFourGame:
    def __init__(self, red: discord.User, blue: discord.User):
        self.red_player = red
        self.blue_player = blue
        self.board: list[list[str]] = [[BLANK for _ in range(7)] for _ in range(6)]
        self.turn = self.red_player
        self.winner: Optional[discord.User] = None

    def board_string(self) -> str:
        return "\n".join("".join(row) for row in self.board)

    def current_piece(self, user: discord.User) -> str:
        return RED if user == self.red_player else BLUE

    def place_move(self, col: int, user: discord.User) -> bool:
        for row in reversed(self.board):
            if row[col] == BLANK:
                row[col] = self.current_piece(user)
                self.turn = self.red_player if self.turn == self.blue_player else self.blue_player
                return True
        return False  # Column is full

    def is_game_over(self) -> bool:
        def check_line(line):
            for i in range(len(line) - 3):
                if line[i] != BLANK and line[i] == line[i + 1] == line[i + 2] == line[i + 3]:
                    return self.emoji_to_player(line[i])

        # Horizontal
        for row in self.board:
            if winner := check_line(row):
                self.winner = winner
                return True

        # Vertical
        for col in range(7):
            column = [self.board[row][col] for row in range(6)]
            if winner := check_line(column):
                self.winner = winner
                return True

        # Diagonal /
        for x in range(3):
            for y in range(4, 7):
                line = [self.board[x + i][y - i] for i in range(4)]
                if winner := check_line(line):
                    self.winner = winner
                    return True

        # Diagonal \
        for x in range(3):
            for y in range(4):
                line = [self.board[x + i][y + i] for i in range(4)]
                if winner := check_line(line):
                    self.winner = winner
                    return True

        # Tie
        if all(cell != BLANK for row in self.board for cell in row):
            return True

        return False

    def emoji_to_player(self, emoji: str) -> discord.User:
        return {RED: self.red_player, BLUE: self.blue_player}[emoji]

    def get_status(self) -> str:
        if self.winner:
            return f"🎉 **{self.winner.name}** wins!"
        elif all(cell != BLANK for row in self.board for cell in row):
            return "It's a tie!"
        else:
            return f"**{self.turn.name}**'s turn ({self.current_piece(self.turn)})"


class ConnectFourView(View):
    def __init__(self, game: ConnectFourGame, ctx: commands.Context):
        super().__init__(timeout=60)
        self.game = game
        self.ctx = ctx
        self.message: Optional[discord.Message] = None

        for i in range(7):
            row = 0 if i < 5 else 1  # First 5 in row 0, last 2 in row 1
            self.add_item(ColumnButton(i, label=str(i + 1), row=row))
        
    async def update(self):
        content = self.game.board_string()
        embed = discord.Embed(description=self.game.get_status())
        await self.message.edit(content=content, embed=embed, view=self if not self.game.winner else None)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user == self.game.turn


class ColumnButton(Button):
    def __init__(self, column: int, label: str, row: int):
        super().__init__(style=discord.ButtonStyle.gray, label=label, row=row)
        self.column = column
        
    async def callback(self, interaction: discord.Interaction):
        view: ConnectFourView = self.view
        game = view.game

        if not game.place_move(self.column, interaction.user):
            await interaction.response.send_message("That column is full!", ephemeral=True)
            return

        await interaction.response.defer()
        if game.is_game_over():
            for item in view.children:
                item.disabled = True
        await view.update()