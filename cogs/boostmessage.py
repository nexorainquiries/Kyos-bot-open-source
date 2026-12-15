import kyos_core.utils as utils
from _db_initiator import db
import discord
from discord.ext import commands
def get_parts(params):
    params=params.replace('{embed}', '')
    return [p[1:][:-1] for p in params.split('$v')]

async def to_object(params):

    x={}
    fields=[]
    content=None
    view=discord.ui.View()

    for part in get_parts(params):
        
        if part.startswith('content:'):
            content=part[len('content:'):]
          
        if part.startswith('title:'):
            x['title']=part[len('title:'):]
        
        if part.startswith('description:'):
            x['description']=part[len('description:'):]

        if part.startswith('footer:'):
            x['footer']=part[len('footer:'):]

        if part.startswith('color:'):
            try:
                x['color']=int(part[len('color:'):].strip('#').strip(), 16)
            except:
                x['color']=0x2f3136

        if part.startswith('image:'):
            x['image']={'url': part[len('description:'):]}

        if part.startswith('thumbnail:'):
            x['thumbnail']={'url': part[len('thumbnail:'):]}
        
        if part.startswith('author:'):
            z=part[len('author:'):].split(' && ')
            try:
                name=z[0] if z[0] else None
            except:
                name=None
            try:
                icon_url=z[1] if z[1] else None
            except:
                icon_url=None
            try:
                url=z[2] if z[2] else None
            except:
                url=None

            x['author']={'name': name}
            if icon_url:
                x['author']['icon_url']=icon_url
            if url:
                x['author']['url']=url

        if part.startswith('field:'):
            z=part[len('field:'):].split(' && ')
            try:
                name=z[0] if z[0] else None
            except:
                name=None
            try:
                value=z[1] if z[1] else None
            except:
                value=None
            try:
                inline=z[2] if z[2] else True
            except:
                inline=True

            if isinstance(inline, str):
                if inline == 'true':
                    inline=True

                elif inline == 'false':
                    inline=False

            fields.append({'name': name, 'value': value, 'inline': inline})

        if part.startswith('footer:'):
            z=part[len('footer:'):].split(' && ')
            try:
                text=z[0] if z[0] else None
            except:
                text=None
            try:
                icon_url=z[1] if z[1] else None
            except:
                icon_url=None
            x['footer']={'text': text}
            if icon_url:
                x['footer']['icon_url']=icon_url
                
        if part.startswith('button:'):
            z=part[len('button:'):].split(' && ')
            try:
                label=z[0] if z[0] else None
            except:
                label='no label'
            try:
                url=z[1] if z[1] else None
            except:
                url='https://none.none'
            try:
                emoji=z[2] if z[2] else None
            except:
                emoji=None
                
            view.add_item(discord.ui.Button(style=discord.ButtonStyle.link, label=label, url=url, emoji=emoji))
            
    if not x: embed=None
    else:
        x['fields']=fields
        embed=discord.Embed.from_dict(x)
    return content, embed, view


async def embed_replacement(user, params):

    if '{user}' in params:
        params=params.replace('{user}', user)
    if '{user.mention}' in params:
        params=params.replace('{user.mention}', user.mention)
    if '{user.name}' in params:
        params=params.replace('{user.name}', user.name)
    if '{user.avatar}' in params:
        params=params.replace('{user.avatar}', user.display_avatar.url)
    if '{user.joined_at}' in params:
        params=params.replace('{user.joined_at}', discord.utils.format_dt(user.joined_at, style='R'))
    if '{user.created_at}' in params:
        params=params.replace('{user.created_at}', discord.utils.format_dt(user.created_at, style='R'))
    if '{user.discriminator}' in params:
        params=params.replace('{user.discriminator}', user.discriminator)
    if '{guild.name}' in params:
        params=params.replace('{guild.name}', user.guild.name)
    if '{guild.count}' in params:
        params=params.replace('{guild.count}', str(user.guild.member_count))
    if '{guild.count.format}' in params:
        params=params.replace('{guild.count.format}', len(user.guild.members))
    if '{guild.id}' in params:
        params=params.replace('{guild.id}', user.guild.id)
    if '{guild.created_at}' in params:
        params=params.replace('{guild.created_at}', discord.utils.format_dt(user.guild.created_at, style='R'))
    if '{guild.boost_count}' in params:
        params=params.replace('{guild.boost_count}', str(user.guild.premium_subscription_count))
    if '{guild.booster_count}' in params:
        params=params.replace('{guild.booster_count}', str(len(user.guild.premium_subscribers)))
    if '{guild.boost_count.format}' in params:
        params=params.replace('{guild.boost_count.format}', str(len(user.guild.premium_subscriber_count)))
    if '{guild.booster_count.format}' in params:
        params=params.replace('{guild.booster_count.format}', str(len(user.guild.premium_subscriber_count)))
    if '{guild.boost_tier}' in params:
        params=params.replace('{guild.boost_tier}', str(user.guild.premium_tier))
    if '{guild.icon}' in params:
        if user.guild.icon:
            params=params.replace('{guild.icon}', user.guild.icon.url)
        else:
            params=params.replace('{guild.icon}', '')
    return params

class boostmessage(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = db['boostmsg']

    @commands.group(invoke_without_command=True, help='```Syntax: boost (subcommand)```', aliases=['bm', 'boost', 'boostconfig', 'boosts', 'boostmsg'], description='Configure custom boost messages', brief='subcommand', usage='manage server')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 11, commands.BucketType.member)
    async def boostmessage(self, ctx):
        if ctx.invoked_subcommand is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        
    @boostmessage.command(aliases=['chan', 'chanel'], description='Configure the boost message channel', help='```Syntax: boost channel (channel)\nExample: boost channel #supporters```', brief='channel', usage='manage server')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 11, commands.BucketType.member)
    async def channel(self, ctx, channel: discord.TextChannel):
        try:
            channelData = await self.db.find_one({"guild": ctx.guild.id})
            if channelData:
                if channelData['channel'] == channel.id:
                    return await utils.send_error(ctx, f"boost channel is **already** set to {channel.jump_url}")
                await self.db.update_one({"guild": ctx.guild.id}, {"$set": {"channel": channel.id}})
                return await utils.send_blurple(ctx, f"boost **channel** is now: {channel.jump_url}")
            else:
                await self.db.insert_one({"guild": ctx.guild.id, "channel": channel.id, "message": None})
                return await utils.send_blurple(ctx, f"boost **channel** is now: {channel.jump_url}")
        except Exception as e:
            return

    @boostmessage.command(aliases=['msg', 'msge'], description='Set the boost message sent upon new boosts', help='```Syntax: boost message (message)\nExample: boost message thanks for boosting, (user)!```', usage='manage_server', brief='message')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(2, 11, commands.BucketType.member)
    async def message(self, ctx, *, message):
        try:
            starData = await self.db.find_one({"guild": ctx.guild.id})
            if starData:
                if starData['message'] == message:
                    return await utils.send_error(ctx, f"that is **already** the current boost **message**")
                if message == 'view':
                    return await utils.send_blurple(ctx, f"The current **boost message** is set to:\n```{starData['message']}```")
                await self.db.update_one({"guild": ctx.guild.id}, {"$set": {"message": message}})
                return await utils.send_blurple(ctx, f"Successfully set boost **message** to: **``{message}``**")
            else:
                await self.db.insert_one({"guild": ctx.guild.id, "channel": None, "message": message})
                return await utils.send_blurple(ctx, f"Successfully set boost **message** to: **``{message}``**")
        except Exception as e:
            return

    @boostmessage.command(aliases=['off'], description='Disable boosting', help='```Syntax: boost off```', usage='manage_server', brief='none')
    @utils.guild_perms(manage_guild=True)
    @commands.cooldown(1, 15, commands.BucketType.member)
    async def disable(self, ctx):
        try:
            await self.db.delete_one({"guild": ctx.guild.id})
            return await utils.send_error(ctx, f"boost message is now **disabled**")
        except Exception as e:
            return

    @commands.Cog.listener("on_member_boost")
    async def send_boost_message(self, member: discord.Member) -> None:
        try:
            data = await self.db.find_one({"guild": member.guild.id})
            if data and member.guild.premium_subscriber_role not in member.roles and member.guild.premium_subscriber_role in member.roles:
                boostchannel = self.bot.get_channel(data['channel'])
                boostmessage = data['message']
                if member.bot:
                    return
                else:
                    guild = str(member.guild)
                    username = str(member.name)
                    mention = str(member.mention)
                    guildicon = str(member.guild.icon.url)
                    user = f"{str(member.name)}"
                    guildbc = str((member.guild.premium_subscription_count))
                    useravatar = str(member.avatar.url if member.avatar else '')
                    new = boostmessage.replace(
                        '{guild}', guild).replace(
                        '{username}', username).replace(
                        '{mention}', mention).replace(
                        '{guildicon}', guildicon).replace(
                        '{user}', user).replace(
                        '{guildbc}', guildbc).replace(
                        '{useravatar}', useravatar)
                    x = await to_object(await embed_replacement(member, new))
                    await boostchannel.send(content=x[0], embed=x[1], view=x[2])
        except Exception as e:
            return

async def setup(bot):
    await bot.add_cog(boostmessage(bot))