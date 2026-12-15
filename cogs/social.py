import discord
import os
from http import client
import requests
from discord import app_commands
import random
from discord.ext import commands, tasks
import kyos_core.utils as utils
from datetime import timedelta
import requests 
import datetime
from kyos import bot
import aiohttp

class social(commands.Cog):
    def __init__(self, bot):
        self.bot = bot  
    
    @commands.hybrid_command(name='roblox', aliases=['robloxlookup'], description='Lookup a Roblox account.', brief='username', usage='send_messages', help="```Syntax: roblox (username)\nExample: roblox epicrobloxian123```")
    @commands.cooldown(1, 20, commands.BucketType.user)
    async def roblox(self, ctx, username):
        async with ctx.typing():
            try:
                payload = {
                    "usernames": [username],
                    "excludeBannedUsers": True
                }
                headers = {
                    "accept": "application/json",
                    "Content-Type": "application/json"
                }

                async with aiohttp.ClientSession() as session:
                    async with session.post("https://users.roblox.com/v1/usernames/users", json=payload, headers=headers) as response:
                        user_data = await response.json()

                    if not user_data['data']:
                        return await utils.send_error(ctx, message=f"No data found for the username `{username}`")

                    userid = user_data['data'][0]['id']

                    async with session.get(f"https://users.roblox.com/v1/users/{userid}") as usersapi:
                        user_info = await usersapi.json()
                        created = user_info["created"].split("T")[0]
                        banned = user_info["isBanned"]
                        desc = user_info["description"]
                        verified = user_info["hasVerifiedBadge"]


                    async with session.get(f"https://friends.roblox.com/v1/users/{userid}/followers/count") as followers_api:
                        followers = (await followers_api.json())["count"]

                    async with session.get(f"https://friends.roblox.com/v1/users/{userid}/followings/count") as following_api:
                        following = (await following_api.json())["count"]

                user_url = f"https://www.roblox.com/users/{userid}/profile?friendshipSourceType=PlayerSearch"
                embed = discord.Embed(
                    description=f"**Username:** [{username}]({user_url})\n"
                                f"**Description:** {desc if desc else 'None'}\n"
                                f"**Created:** `{created}`\n"
                                f"**Account ID:** `{userid}`\n"
                                f"**Is banned?:** {'<:check:1340315223055269909>' if banned == 'true' else '<:cross:1340315221499187321>'}\n"
                                f"**Followers:** {followers}\n"
                                f"**Following:** {following}",
                                
                    color=discord.Color.dark_gray()
                )
                embed.set_footer(text='Roblox user lookup', icon_url="https://logos-world.net/wp-content/uploads/2020/10/Roblox-Icons-Logo-2015.png")
                embed.timestamp = ctx.message.created_at

                await ctx.send(embed=embed)

            except Exception as e:
                await utils.send_error(ctx, message=f"Error fetching Roblox account with name `{username}`")

    @commands.hybrid_command(name='xbox', description="Show a xbox account", brief='username', usage='send_messages', help="```Syntax: xbox (username)\nExample: xbox epicuser123```")
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def xbox(self, ctx, *, username=None):
        async with ctx.typing():
            try:
                try:
                    username=username.replace(" ", "%20")
                except:
                    pass
                async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as client:
                    async with client.get(f"https://playerdb.co/api/player/xbox/{username}") as r:
                        data = await r.json()
                        try:
                            embed=discord.Embed(title=data['data']['player']['username'], color=int("0f7c0f", 16), url=f"https://xboxgamertag.com/search/{username}").add_field(name='Gamerscore', value=data['data']['player']['meta']['gamerscore'], inline=True).add_field(name='Tenure', value=data['data']['player']['meta']['tenureLevel'], inline=True).add_field(name='Tier', value=data['data']['player']['meta']['accountTier'], inline=True).add_field(name='Rep', value=data['data']['player']['meta']['xboxOneRep'].strip("Player"), inline=True).set_author(name=f"Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url if ctx.author.display_avatar else None).set_footer(text="Xbox profile lookup", icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/f/f9/Xbox_one_logo.svg/1024px-Xbox_one_logo.svg.png")
                            embed.set_thumbnail(url=data['data']['player']['avatar']).add_field(name="ID", value=data['data']['player']['id'], inline=True)
                            if data['data']['player']['meta']['bio']:
                                embed.description=data['data']['player']['meta']['bio']
                            await ctx.reply(embed=embed)
                        except:
                            embed=discord.Embed(title=data['data']['player']['username'], color=int("0f7c0f", 16), url=f"https://xboxgamertag.com/search/{username}").add_field(name='Gamerscore', value=data['data']['player']['meta']['gamerscore'], inline=True).add_field(name='Tenure', value=data['data']['player']['meta']['tenureLevel'], inline=True).add_field(name='Tier', value=data['data']['player']['meta']['accountTier'], inline=True).add_field(name='Rep', value=data['data']['player']['meta']['xboxOneRep'].strip("Player"), inline=True).set_author(name=ctx.author, icon_url=ctx.author.display_avatar).set_footer(text="Xbox profile lookup", icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/f/f9/Xbox_one_logo.svg/1024px-Xbox_one_logo.svg.png").add_field(name="ID", value=data['data']['player']['id'], inline=True)
                            if data['data']['player']['meta']['bio']:
                                embed.description=data['data']['player']['meta']['bio']
                            await ctx.reply(embed=embed)
            except:
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: **Gamertag `{username}` not found**", color=discord.Color.blue()))
        
        
    @commands.hybrid_command(name='steam', aliases=['slookup', 'stm'], description='Lookup a user\'s Steam profile.', brief='username', usage='send_messages', help="```Syntax: steam (username)\nExample: steam epicsteamuser```")
    @commands.cooldown(1, 50, commands.BucketType.user)
    async def steam_lookup(self, ctx, *, username: str):
        try:
            url = f"https://playerdb.co/api/player/steam/{username}"
            headers = {
                "User-agent": "email: snowwy444@outlook.com"
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status != 200:
                        return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Error fetching Steam profile details, ensure the profile exists! If it does, it probably isn't public.", color=discord.Color.brand_red()))

                    data = await response.json()

            primary = data.get("data", {})
            primary2 = primary.get("player", {})
            primary3 = primary2.get("meta", {})

            avatar_url_steam = primary3.get("avatarfull")
            profile_url = primary3.get("profileurl")
            profile_name = primary3.get("personaname")
            time_created = primary3.get("timecreated")
            country_code = primary3.get("loccountrycode", "unknown").lower()

            steam_embed = discord.Embed(
                description=f"[{profile_name} Steam Profile]({profile_url})",
                color=discord.Color.blue()
            )

            if ctx.author.avatar:
                steam_embed.set_author(name=f"Requested by {ctx.author.display_name}", icon_url=ctx.author.avatar.url)
            else:
                steam_embed.set_author(name=f"Requested by {ctx.author.display_name}", icon_url=ctx.author.default_avatar.url)

            steam_embed.set_image(url=avatar_url_steam)
            steam_embed.add_field(name="Details", value=f">>> Country: :flag_{country_code}:\nRegistered: <t:{time_created}> (<t:{time_created}:R>)", inline=True)

            return await ctx.send(embed=steam_embed)

        except Exception:
            try:
                return await ctx.send(embed=discord.Embed(description=f"{ctx.author.mention}: Error fetching Steam profile details, ensure the profile exists! If it does, it probably isn't public.", color=discord.Color.brand_red()))
            except (discord.HTTPException, discord.Forbidden):
                return

    @commands.hybrid_command(name='boosters', aliases=['supporters'], description='List of all the current server boosters.', help="```Syntax: boosters\nExample: boosters```")
    @commands.cooldown(2, 20, commands.BucketType.user)
    async def boosters_lis(self, ctx):
        if not isinstance(ctx.channel, discord.TextChannel):
            return
        
        boosters = ctx.guild.premium_subscribers
        max_boosters_shown = 20

        embed = discord.Embed(
            title=f"<:Booster:1403970790151426159> Server Boosts - {ctx.guild.name}",
            color=discord.Color.pink()
        )

        boosters_list = "\n".join([f"`{index}.` {booster.name} **(Since:** {discord.utils.format_dt(booster.premium_since, style='R')}**)**" for index, booster in enumerate(boosters, start=1) if index <= max_boosters_shown])

        embed.add_field(name="Boosters", value=boosters_list, inline=False)
        total_boosters = len(boosters)
        embed.set_footer(text=f"Showing {min(max_boosters_shown, total_boosters)}/{total_boosters} boosters")
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='github', description='Show some info on a Github account.', help="```Syntax: github (username)\nExample: github kyosbot```")
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def github_lookup(self, ctx, user: str):
        try:
            url_for_request = f"https://api.github.com/users/{user}"

            async with aiohttp.ClientSession() as session:
                async with session.get(url_for_request) as response:
                    data = await response.json()

            pub_repos = data['public_repos']
            link = data['html_url']
            followers = data['followers']
            following = data['following']
            location = data.get('location', 'Not specified')  
            avatar_url = data['avatar_url']
            description = data.get('bio', 'No bio available')
            name = data.get('name', user)

            github_lookup_embed = discord.Embed(
                title=f"{name}'s Github Profile",
                description=(
                    f">>> <:github_kyos:1220549498418368562> [`Profile Link`]({link})\n"
                    f"<:arrow_kyos:1220549497281843231> [`Description:`]({link}) **{description}**\n"
                    f"<:unlock_kyos:1220549499546763304> [`Repositories:`]({link}) **{pub_repos}**\n"
                    f"<:marker_kyos:1220553170183389184> [`Location:`]({link}) **{location}**\n"
                    f"<:mail_kyos:1220549495801253898> [`Following:`]({link}) **{following}**"
                ),
                color=discord.Color.blue()
            )

            github_lookup_embed.set_thumbnail(url=avatar_url if avatar_url else None)

            if ctx.author.avatar:
                github_lookup_embed.set_author(name=f"Requested by {ctx.author.display_name}", icon_url=ctx.author.avatar.url)
            else:
                github_lookup_embed.set_author(name=f"Requested by {ctx.author.display_name}", icon_url=ctx.author.default_avatar.url)

            if ctx.guild.icon:
                github_lookup_embed.set_footer(text='Github user lookup', icon_url=ctx.guild.icon.url)
            
            github_lookup_embed.timestamp = datetime.datetime.now()

            await ctx.send(embed=github_lookup_embed)

        except Exception as e:
            await utils.send_error(ctx, message="An error occurred while fetching the GitHub account.")

async def setup(bot): 
   await bot.add_cog(social(bot))
