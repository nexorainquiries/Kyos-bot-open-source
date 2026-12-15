__all__ = ['Paginator']

from discord import Interaction, SelectOption, User, ButtonStyle
from discord.ui import View, Select, Button
from typing import Optional, List, Union
from discord.ext import commands
import discord


class _select(Select):
    def __init__(self, pages: List[str]):
        options = [SelectOption(label=f"Page {i+1}", value=str(i)) for i in range(len(pages))]
        super().__init__(placeholder="📃 Page selector...", min_values=1, max_values=1, options=options, row=0)

    async def callback(self, interaction: Interaction):
        self.view.current_page = int(self.values[0])
        await self.view.update_children(interaction)
    
class _view(View):
    def __init__(self, author: User, pages: List[Union[str, discord.Embed]], embeded: bool):
        super().__init__(timeout=180)
        self.author = author
        self.pages = pages
        self.embeded = embeded
        self.current_page = 0
        self.first = Button(emoji="↩️", style=ButtonStyle.grey, row=1)
        self.previous = Button(emoji="<:previous:1309936476808548358>", style=ButtonStyle.green, row=1)
        self.next = Button(emoji="<:next:1309936475567292446>", style=ButtonStyle.green, row=1)
        self.last = Button(emoji="↪️", style=ButtonStyle.grey, row=1)
        self.exit = Button(emoji="<:cancel:1309936473180606474>", style=ButtonStyle.red, row=1)
        self.first.callback = self.first_page
        self.previous.callback = self.previous_page
        self.next.callback = self.next_page
        self.last.callback = self.last_page
        self.exit.callback = self.exit_page 

        self.add_item(self.first)
        self.add_item(self.previous)
        self.add_item(self.next)
        self.add_item(self.last)
        self.add_item(self.exit)
        self.update_buttons()
        
    def update_buttons(self):
        self.first.disabled = self.current_page == 0
        self.previous.disabled = self.current_page == 0
        self.next.disabled = self.current_page == len(self.pages) - 1
        self.last.disabled = self.current_page == len(self.pages) - 1

    async def interaction_check(self, interaction: Interaction) -> bool:
        return interaction.user.id == self.author.id

    async def update_children(self, interaction: Interaction):
        self.update_buttons()
        kwargs = {'content': self.pages[self.current_page]} if not self.embeded else {'embed': self.pages[self.current_page]}
        await interaction.response.edit_message(**kwargs, view=self)

    async def first_page(self, interaction: Interaction):
        self.current_page = 0
        await self.update_children(interaction)

    async def previous_page(self, interaction: Interaction):
        self.current_page -= 1
        await self.update_children(interaction)

    async def next_page(self, interaction: Interaction):
        self.current_page += 1
        await self.update_children(interaction)

    async def last_page(self, interaction: Interaction):
        self.current_page = len(self.pages) - 1
        await self.update_children(interaction)
        
    async def exit_page(self, interaction: Interaction):
        try:
            await interaction.message.delete()
        except:
            return


class Paginator:
    def __init__(self, ctx: commands.Context, pages: List[Union[str, discord.Embed]], custom_children: Optional[List[Union[Button, Select]]] = []):
        self.custom_children = custom_children
        self.interaction = ctx
        self.pages = pages

    async def start(self, embeded: Optional[bool] = False, quick_navigation: bool = True) -> None:
        """Starts the paginator - Sinmo.dev roles bot"""
        
        if not self.pages:
            raise ValueError("Missing pages")

        view = _view(self.interaction.author, self.pages, embeded)

        if quick_navigation:
            options = [SelectOption(label=f"Page {index+1}", value=str(index)) for index, page in enumerate(self.pages)]
            view.add_item(_select(options))

        for child in self.custom_children:
            view.add_item(child)

        kwargs = {'content': self.pages[view.current_page]} if not embeded else {'embed': self.pages[view.current_page]}
        kwargs['view'] = view
        await self.interaction.send(**kwargs)