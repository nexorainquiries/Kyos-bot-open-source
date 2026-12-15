from http import client
import motor.motor_asyncio, datetime, asyncio
import discord
from discord.ext import commands
import kyos_core.utils as utils
from _db_initiator import *
list = [493545772718096386, 386192601268748289, 236522835089031170]
errorcol = discord.Color.brand_red() # error color
urgecolor = discord.Color.green() # exclamation color
success = discord.Colour.blurple() #theme
checkmoji = "<:blurple_check:921544108252741723>" # success emoji
xmoji = "<:yy_yno:921559254677200957>" # unsuccessful emoji
urgentmoji = "<:n_:921559211366838282>"
from helpers.antinuke.limiter import ratelimiter
from discord import (
    Embed,
    Guild,
    Interaction,
    InteractionResponded,
    InviteTarget,
    Member,
    Role,
    SelectOption,
    VoiceChannel,
    WebhookMessage,
)
from typing import List, Optional, Sequence

from discord.ui import Button, Select, View, button


class plural:
    def __init__(self, value: int | List, number: bool = True, code: bool = False):
        self.value: int = len(value) if isinstance(value, list) else value
        self.number: bool = number
        self.code: bool = code

    def __format__(self, format_spec: str) -> str:
        v = self.value
        singular, sep, plural = format_spec.partition("|")
        plural = plural or f"{singular}s"
        if self.number:
            result = f"`{v}` " if self.code else f"{v} "
        else:
            result = ""

        if abs(v) != 1:
            result += plural
        else:
            result += singular

        return result
    
class LimitInput(discord.ui.Modal, title='voicemaster: channel limit'):
    def __init__(self, bot):
        super().__init__()
        self.bot=bot
        self.userdb = db['voicemasterUser']

    renamee = discord.ui.TextInput(label='rename', placeholder="Input here - Example: 5")

    async def on_submit(self, interaction: discord.Interaction) -> None:
        find = await self.userdb.find_one({"userID": interaction.user.id})
        if find:
            data = find['channelID']
            channel = self.bot.get_channel(data)
            if int(self.renamee.value) > 25:
                embed = discord.Embed(description=f"{urgentmoji} {interaction.user.mention}: Your limit must be below `25`", color=urgecolor)
                return await interaction.response.send_message(embed=embed, ephemeral=True)
            await channel.edit(user_limit=int(self.renamee.value), reason=f"voicemaster: limit edited by {interaction.user.name}")
            embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {interaction.user.mention}: Your **voicemaster** channel **limit** has been set to `{self.renamee.value}`", color=discord.Color.green())
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed=discord.Embed(description=f"{urgentmoji} {interaction.user.mention} You're not connected to a **voicemaster** channel", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)

class DisconnectMembers(Select):
    def __init__(self, member: Member) -> None:
        self.member: Member = member
        self.guild: Guild = member.guild
        self.channel: VoiceChannel = member.voice.channel
        super().__init__(
            placeholder="Select members...",
            min_values=1,
            max_values=len(self.channel.members),
            options=[
                SelectOption(
                    value=member.id,
                    label=f"{member}",
                    emoji="<:hammer:1288174309218582559",
                )
                for member in self.channel.members
            ],
        )

    async def callback(self, interaction: discord.Interaction) -> discord.WebhookMessage:
        await interaction.response.defer()

        disconnected, failed = 0, 0
        
        lists = []
        for member_id in self.values:
            if member := self.guild.get_member(int(member_id)):
                if member == self.member:
                    failed += 1
                elif not member.voice or member.voice.channel != self.channel:
                    failed += 1
                else:
                    try:
                        await member.move_to(None)
                        lists.append(member.name)
                    except:
                        failed += 1
                    else:
                        disconnected += 1
        await interaction.response.send_message(embed=discord.Embed(color=discord.Color.dark_gray(), description=f"<a:discordon:1341497622581743756> {interaction.user.mention}: Successfully disconnected {'**, **'.join(lists)} ({disconnected} successful, {failed} failed)"), ephemeral=True)

class RenameInput(discord.ui.Modal, title='VoiceMaster: Channel Rename'):
    def __init__(self, bot):
        super().__init__()
        self.bot=bot
        self.userdb = db['voicemasterUser']

    renamee = discord.ui.TextInput(label='rename', placeholder="what would you like to name it?")

    async def on_submit(self, interaction: discord.Interaction) -> None:
        find = await self.userdb.find_one({"userID": interaction.user.id})
        if find:
            data = find['channelID']
            channel = self.bot.get_channel(data)
            await channel.edit(name=self.renamee.value)
            embed = discord.Embed(description=f"{urgentmoji} {interaction.user.mention}: Your channel **name** has been set to `{self.renamee.value}`", color=urgecolor)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed=discord.Embed(description=f"{urgentmoji} {interaction.user.mention}: You're not currently in a **voicemaster channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)

async def buildEmbed(url):
    embed = discord.Embed(title="Voicemaster Interface", url="https://kyos-bot.com", description='Use the buttons below to control your voice channel.', color=discord.Color.dark_gray())
    embed.add_field(name='Buttons', value='>>> <:lock:1289662634660200520> *—* [`Locks your voice channel`](https://kyos-bot.com)\n<:unlock:1289662632848134289> *—* [`Unlocks your voice channel`](https://kyos-bot.com)\n<:limit:1289662630494994452> *—* [`Set the user limit for your voice channel`](https://kyos-bot.com)\n<:user_:1289662622165369004> *—* [`Claim a voice channel`](https://kyos-bot.com)\n<:hammer:1289662636413288569> *—* [`Disconnect members`](https://kyos-bot.com)')
    embed.set_author(name='kyos', icon_url='https://images-ext-1.discordapp.net/external/2efJYRelIlXZTiNy0smjaVTVNntTL55l3aWJnPhtkUk/%3Fsize%3D1024/https/cdn.discordapp.com/avatars/1403828562397761546/d3a96e9e764691c0fc1551f933b114b2.png?format=png&quality=lossless&width=960&height=960', url='https://discord.gg/h3sUxstPJW')
    embed.timestamp = datetime.datetime.now()
    return embed

class PersistentView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.value = 0
        self.bot = bot
        self.userdb = db["voicemasterUser"]
        self.guilddb = db["voicemasterGuild"] 
        self.success = discord.Colour.blurple() 
        self.checkmoji = "<:blurple_check:921544108252741723>" 
        self.xmoji = "<:yy_yno:921559254677200957>" 
        self.urgentmoji = "<:n_:921559211366838282>" 

    @discord.ui.button(emoji="<:lock:1289662634660200520>", custom_id="Lock_Button", style=discord.ButtonStyle.gray)
    async def lock(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.voice:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voice channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        find = await self.userdb.find_one({"userID": interaction.user.id})
        if find:
            data = find['channelID']
            channel = self.bot.get_channel(data)
            await channel.set_permissions(interaction.guild.default_role, connect=False, reason=f"voicemaster: channel locked by {interaction.user.name}")
            embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {interaction.user.mention}: Successfully **locked** your **voicemaster channel.**", color=discord.Color.green())
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voicemaster channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(emoji="<:unlock:1289662632848134289>", custom_id="Unlock_Button", style=discord.ButtonStyle.gray)
    async def unlock(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.voice:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voice channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        find = await self.userdb.find_one({"userID": interaction.user.id})
        if find:
            data = find['channelID']
            channel = self.bot.get_channel(data)
            await channel.set_permissions(interaction.guild.default_role, connect=True, reason=f"voicemaster: channel unlocked by {interaction.user.name}")
            embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {interaction.user.mention}: Successfully **unlocked** your **voicemaster channel.**", color=discord.Color.green())
            
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voicemaster channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(emoji="<:limit:1289662630494994452>", custom_id="Limit_Button", style=discord.ButtonStyle.gray)
    async def limit(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.voice:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voice channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        find = await self.userdb.find_one({"userID": interaction.user.id})
        if find:
            await interaction.response.send_modal(LimitInput(self.bot))
        else:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voicemaster channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(emoji="<:user_:1289662622165369004>", custom_id="Claim_Button",style=discord.ButtonStyle.gray)
    async def claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.voice:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voice channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        
        try:
            find = await self.userdb.find_one({"guildID": interaction.guild.id})
            if find:
                data = find['channelID']
                ownerscrap = find['userID']
                channel = self.bot.get_channel(data)
                owner = interaction.guild.get_member(ownerscrap)
                if owner in channel.members:
                    embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You **can't** claim this channel since it's **owner** (**{owner.name}**) is still here.", color=errorcol)
                    return await interaction.response.send_message(embed=embed, ephemeral=True)
                else:
                    embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {interaction.user.mention}: you now **own** this channel", color=discord.Color.green())
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    await channel.edit(name=f"{interaction.user}'s channel", reason=f"voicemaster: claimed by {interaction.user.name}")
                    await self.userdb.update_one({ "guildID": interaction.guild.id}, { "$set": { "userID": interaction.user.id}})
            else:
                embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voicemaster channel.**", color=errorcol)
                return await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            print(e)
            
    @button(
        emoji="<:hammer:1289662636413288569>",
        custom_id="voicemaster:disconnect",
    )
    async def disconnect(
        self, interaction: Interaction, button: Button
    ) -> WebhookMessage:

        if not interaction.user.voice:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voice channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        
        find = await self.userdb.find_one({"guildID": interaction.guild.id})
        if not find:
            embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {interaction.user.mention}: You're not currently in a **voicemaster channel.**", color=errorcol)
            return await interaction.response.send_message(embed=embed, ephemeral=True)
        
        view = View(timeout=None)
        view.add_item(DisconnectMembers(interaction.user))

        return await interaction.response.send_message(embed=discord.Embed(description="Select members from the **dropdown** to **disconnect** from your voice channel.", color=discord.Color.dark_gray()),
            view=view, ephemeral=True
        )
from discord.ext import tasks
class voicemaster(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.userdb = db["voicemasterUser"]
        self.guilddb = db["voicemasterGuild"]
        self.checkmoji = "<:blurple_check:921544108252741723>" 
        self.xmoji = "<:yy_yno:921559254677200957>" 
        self.urgentmoji = "<:n_:921559211366838282>"
        self.active_channels = []
        self.activeChanCache.start()
    
    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        if not isinstance(channel, discord.VoiceChannel):
            return
        
        if channel.id in self.active_channels:
            await self.userdb.delete_many({"channelID": channel.id})
        
    @tasks.loop(minutes=30)
    async def activeChanCache(self):
        get_servers = self.userdb.find({})
        for i in await get_servers.to_list(length=999):
            self.active_channels.append(i['channelID'])
    
    @activeChanCache.before_loop
    async def before_activeChanCache(self):
        await self.bot.wait_until_ready()
        
    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        retry_after = ratelimiter(
            "voicemaster:create",
            key=member.guild.id,
            rate=1,
            per=5,
        )
        
        if retry_after:
            return
        try:
            guildID = member.guild.id
            check = await self.guilddb.find_one({"guild_id": guildID})

            if check:
                data = await self.guilddb.find_one({"guild_id": guildID})
                findit = data['voiceChannelID']
                if after.channel.id == findit:

                    categ = await self.guilddb.find_one({ "guild_id": member.guild.id })
                    category = categ['voiceCategoryID']
                    category2 = self.bot.get_channel(category)
                    name = f"{member}'s channel"
                    channel2 = await member.guild.create_voice_channel(name, category=category2, reason=f"voicemaster: new temporary voice channel for {member.name}")
                    await member.move_to(channel2)
                    await channel2.set_permissions(self.bot.user, connect=True,read_messages=True)
                    await self.userdb.insert_one({
                        "userID": member.id,
                        "channelName": None,
                        "channelID": channel2.id,
                        "channelLimit": None,
                        "owner": None,
                        "guildID": member.guild.id
                    })
                    await asyncio.sleep(1)
                    self.activeChanCache.restart()

                    def check(a,b,c):
                        return len(channel2.members) == 0
                    await self.bot.wait_for('voice_state_update', check=check)
                    await self.userdb.delete_many({ "userID": member.id})
                    await channel2.delete(reason="voicemaster: channel was empty")
            else:
                return
        except Exception as e:
            return

    @commands.group(
        invoke_without_subcommand=True,
        aliases = ['voice', 'voicem', 'vm', 'vc'],
        usage = "administrator",
        description = "Create your own temporary voice channels through kyos.",
        brief = "subcommand",
        help = "```Syntax: voicemaster (subcommand)\nExample: voicemaster setup```"
    )
    @commands.cooldown(2, 5, commands.BucketType.member)
    @commands.guild_only()
    async def voicemaster(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
        except Exception as e:
            print(e)

    @voicemaster.command(
        usage = "administrator",
        description = "Setup the voicemaster module ",
        brief = "None",
        help = "```Example: voicemaster setup```"
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 30, commands.BucketType.member)
    async def setup(self, ctx):
        try:
            embed = discord.Embed(description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Setting up the **Voicemaster module...**", color=discord.Color.dark_gray())
            msg = await ctx.send(embed=embed)
            new_cat = await ctx.guild.create_category_channel("voice channels", reason=f"voicemaster: setup executed by {ctx.author.display_name}")
            await asyncio.sleep(1)
            interface = await ctx.guild.create_text_channel("interface", category=new_cat, reason=f"voicemaster: setup executed by {ctx.author.display_name}")
            await asyncio.sleep(0.5)
            channel = await ctx.guild.create_voice_channel("Join To Create", category=new_cat, reason=f"voicemaster: setup executed by {ctx.author.display_name}")
            await self.guilddb.update_one(
                {"guild_id": ctx.guild.id},
                {"$set": {
                    "voiceCategoryID": new_cat.id, 
                    "channelLimit": None, 
                    "voiceChannelID": channel.id
                }}, 
                upsert=True
            )
            await interface.send(embed=await buildEmbed(url=ctx.me.display_avatar.url), view=PersistentView(bot=self.bot))
            embed2 = discord.Embed(description=f"<a:discordon:1341497622581743756> {ctx.author.mention}: **Voicemaster** has been setup successfully.", color=discord.Color.dark_gray()) 
            await msg.edit(embed=embed2)
        except Exception as e:
            return await utils.send_error(ctx, f"Error setting up the **Voicemaster**, ensure I have the correct permissions. If this continues, contact the developers [here](https://discord.gg/h3sUxstPJW)")

    @voicemaster.command(
        usage = "administrator",
        description = "Lock's your channel so that other members cannot join it.",
        brief = "None",
        help = "```Example: voicemaster lock```"
    )
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def lock(self, ctx):
        if not ctx.author.voice:
            return await utils.send_error(ctx, f"You're not currently in a **voice channel.**")
        check2 = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check2:
            find = await self.userdb.find_one({"userID": ctx.author.id})
            if find:
                channel = self.bot.get_channel(find['channelID'])
                await channel.set_permissions(ctx.guild.default_role, connect=False, reason=f"voicemaster: channel locked by {ctx.author.display_name}")
                return await ctx.send(embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {ctx.author.mention}: Successfully **locked** your **voicemaster channel.**", color=discord.Color.green()))
            else:
                return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: You're not currently in a **voicemaster channel.**", color=errorcol))
        else:
            return await ctx.send(embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: **Voicemaster** hasn't been setup in **this server.**", color=errorcol))

    @voicemaster.command(
        usage= "none",
        brief='member', 
        help='```Syntax: voicemaster add (member)\nExample: voicemaster add @kap.v2```',
        name='add', 
        aliases=['permit', 'allow'],
        description='Permit a member to join your voice channel.'
    )
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def vm_add(self, ctx: commands.Context, member: discord.Member):
        if not ctx.author.voice:
            return await utils.send_error(ctx, f"You're not currently in a **voice channel.**")
        check2 = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check2:
            find = await self.userdb.find_one({"userID": ctx.author.id})
            if find:
                channel = self.bot.get_channel(find['channelID'])
                await channel.set_permissions(
                    member,
                    connect=True,
                    view_channel=True,
                    reason=f"voicemaster: {ctx.author} added {member} to their voice channel",
                )
                return await utils.send_blurple(ctx, f"Permitted **{member.name}** to join your **voicemaster channel.**")
            else:
                return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: You're not currently in a **voicemaster channel.**", color=errorcol))
        else:
            return await ctx.send(embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: **Voicemaster** hasn't been setup in **this server.**", color=errorcol))
    
    
    @voicemaster.command(name='reject', desription='Reject a members connect permissions to your voice channel', help='```Syntax: voicemaster reject (member)\nExample: voicemaster reject @kap.v2```', usage='none', brief='member', aliases=['remove'])
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def vm_reject(self, ctx: commands.Context, member: discord.Member):
        if not ctx.author.voice:
            return await utils.send_error(ctx, f"You're not currently in a **voice channel.**")
        check2 = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check2:
            find = await self.userdb.find_one({"userID": ctx.author.id})
            if find:
                channel = self.bot.get_channel(find['channelID'])
                await channel.set_permissions(
                    member,
                    connect=False,
                    view_channel=True,
                    reason=f"voicemaster: {ctx.author} rejected {member} from their voice channel",
                )
                return await utils.send_blurple(ctx, f"Rejected **{member.name}** from joining your **voicemaster channel.**")
            else:
                return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: You're not currently in a **voicemaster channel.**", color=errorcol))
        else:
            return await ctx.send(embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: **Voicemaster** hasn't been setup in **this server.**", color=errorcol))
        
    @voicemaster.command(
        usage = "administrator",
        description = "Unlock's your channel so others may join it.",
        brief = "None",
        help = "```Example: voicemaster unlock```"
    )
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def unlock(self, ctx):
        if not ctx.author.voice:
            return await utils.send_error(ctx, f"You're not currently in a **voice channel.**")
        check2 = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check2:
            find = await self.userdb.find_one({"userID": ctx.author.id})
            if find:
                channel = self.bot.get_channel(find['channelID'])
                await channel.set_permissions(ctx.guild.default_role, connect=True, reason=f"voicemaster: channel unlocked by {ctx.author.display_name}")
                return await ctx.send(embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {ctx.author.mention}: Successfully **unlocked** your **voicemaster channel.**", color=discord.Color.green()))
            else:
                return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention} You're not currently in a **voicemaster channel.**", color=errorcol))
        else:
            return await ctx.send(embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: **Voicemaster** hasn't been setup in **this server.**", color=errorcol))

    @voicemaster.command(
        aliases=['lim', 'lmit'],
        usage = "administrator",
        description = "Set a limit to your channel so only a certain amount may join.",
        brief = "limit",
        help = "```Syntax: voicemaster limit (limit)\nExample: voicemaster limit 7```"
    )
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def limit(self, ctx, limit: int):
        if not ctx.author.voice:
            return await utils.send_error(ctx, f"You're not currently in a **voice channel.**")
        
        check2 = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check2:

            find = await self.userdb.find_one({"userID": ctx.author.id})
            if find:
                channel = self.bot.get_channel(find['channelID'])
                if limit < 25:
                    await channel.edit(user_limit=limit, reason=f"voicemaster: limit edited by {ctx.author.display_name}")
                    embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {ctx.author.mention}: Your **voicemaster** channel **limit** has been set to `{limit}`", color=discord.Color.green())
                    return await ctx.send(embed=embed)
            

                else:
                    return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: **Limit** must be **smaller** than 25.", color=errorcol))
            else:         
                return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: You're not currently in a **voicemaster channel.**", color=errorcol))
        else:
            return await ctx.send(embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: **Voicemaster** hasn't been setup in **this server.**", color=errorcol))

    @voicemaster.command(
        aliases=['clm'],
        usage = "administrator",
        description = "Claim the voice channel if the previous owner leaves.",
        brief = "None",
        help = "```Syntax: voicemaster claim```"
    )
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def claim(self, ctx):
        if not ctx.author.voice:
            return await utils.send_error(ctx, f"You're not currently in a **voice channel.**")
        
        check2 = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check2:
            find = await self.userdb.find_one({"guildID": ctx.guild.id})
            if find:
                ownerscrap = find['userID']
                channel = self.bot.get_channel(find['channelID'])
                owner = ctx.guild.get_member(ownerscrap)
                if owner == ctx.author:
                    return await ctx.send(embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {ctx.author.mention}: You **already** own this **voicemaster channel.**", color=discord.Color.green()))
                if owner == channel.members[0]:
                    return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: You **can't** claim this channel since it's **owner** (**{owner.name}**) is still here.", color=errorcol))
                if not owner == channel.members[0]:
                    await ctx.send(embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {ctx.author.mention}: Successfully **claimed** this **voicemaster channel.**", color=discord.Color.green()))
                    await channel.edit(name=f"{ctx.author}'s channel", reason=f"voicemaster: claimed by {ctx.author.display_name}")
                    await self.userdb.update_one({ "guildID": ctx.guild.id}, { "$set": { "userID": ctx.author.id}})
            else:            
                return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: You're not currently in a **voicemaster channel.**", color=errorcol))
        else:
            return await ctx.send(embed=discord.Embed(description=f"{xmoji} {ctx.author.mention}: **Voicemaster** hasn't been setup in **this server.**", color=errorcol))
    
    @voicemaster.command(
        name='reset',
        usage = 'administrator',
        aliases=['forcereset', 'delete', 'rem', 'del', 'res'],
        description = 'Reset the Voicemaster module entirely.',
        brief = 'None',
        help = "```Example: voicemaster reset```"
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(2, 15, commands.BucketType.member)
    async def forcereset(self, ctx):
        check = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check:
            await self.guilddb.delete_many({"guild_id": ctx.guild.id})
            try:
                await self.userdb.delete_many({"guild_id": ctx.guild.id})
            except:
                pass
            await ctx.send(embed=discord.Embed(description=f"<a:discordon:1341497622581743756> {ctx.author.mention}: **Voicemaster** has been **reset** successfully.", color=discord.Color.green()))
            
        else:
            return await ctx.send(embed=discord.Embed(description=f"<a:discordoff:1341497623479193742> {ctx.author.mention}: **Voicemaster** hasn't been setup in **this server.**", color=errorcol))

    @voicemaster.command(
        usage = 'administrator',
        description = "Resend the voicemaster interface.",
        brief = "None",
        aliases=['int', 'inter', 'panel', 'pan'],
        help = "```Example: voicemaster panel```"
    )
    @utils.guild_perms(administrator=True)
    @commands.cooldown(1, 15, commands.BucketType.member)
    async def interface(self,ctx):
        check = await self.guilddb.find_one({"guild_id": ctx.guild.id})
        if check:
            await ctx.channel.send(embed=await buildEmbed(url=ctx.me.display_avatar.url), view=PersistentView(bot=self.bot))
        else:
            return await utils.send_error(ctx, f"The **voicemaster module** hasn't been setup, run ``voicemaster setup`` to set it up!")

async def setup(bot):
    bot.add_view(PersistentView(bot=bot))
    await bot.add_cog(voicemaster(bot))