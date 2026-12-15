import contextlib
import discord, re, aiohttp, io
from discord.ext import commands
import kyos_core.exceptions as exceptions
import kyos_core.utils as utils, math, asyncio
from _db_initiator import db
import datetime
import kyos_core.lastfm_embed as LFMEmbed
from kyos import bot
from helpers.context import Context

import typing
from io import BytesIO
def remove_mentions(text):
	"""Remove mentions from string"""
	return (re.sub(r"<@\!?[0-9]+>", "", text)).strip()


def ordinal(num) -> str:
    """Convert from number to ordinal (10 -> 10th)""" 
    num = str(num)
    
    if num[-2:] in ["11", "12", "13"]:
        return f"{int(num):,}th"

    if num.endswith("1"):
        return f"{int(num):,}st"
    elif num.endswith("2"):
        return f"{int(num):,}nd"
    elif num.endswith("3"):
        return f"{int(num):,}rd"
    
    return f"{int(num):,}th"

from asyncspotify import Client as SpotifyClient
from asyncspotify import ClientCredentialsFlow as SpotifyClientCredentialsFlow
class lastfm(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.icon = "🎵"
        self.lastfm_db = db["lastfm"]  
        self.lf_mode_db = db['lastfmmode']
        self.lf_cc_db = db['lastfmcc']
        self.cache = {}
        self.cover_base_urls = [
            "https://lastfm.freetls.fastly.net/i/u/34s/{0}",
            "https://lastfm.freetls.fastly.net/i/u/64s/{0}",
            "https://lastfm.freetls.fastly.net/i/u/174s/{0}",
            "https://lastfm.freetls.fastly.net/i/u/300x300/{0}",
            "https://lastfm.freetls.fastly.net/i/u/{0}",
        ]
        self.spotify_client: SpotifyClient = SpotifyClient(
            SpotifyClientCredentialsFlow(
                client_id="f84df8d70f774c31b86c5abc9b50247a",
                client_secret="b9fff21601fd40589d09c1db6d997d69",
            )
        )
    
    async def cog_load(self) -> None:
        await self.spotify_client.authorize()
    
    @commands.command(
        name="spotifyalbum",
        usage="none",
        aliases=["spalbum", "spa"],
        brief="query",
        description="Finds album results from the Spotify API",
        help="```Syntax: spotifyalbum (query)\nExample: spotifyalbum HIGHJACK A$AP```",
    )
    @commands.cooldown(1, 5, commands.BucketType.user)
    @utils.premium_only()
    async def spotifyalbum(self, ctx: Context, *, query: str = None) -> discord.Message:
 
        if not query:
            return await ctx.send_help()

        data = await self.spotify_client.search_album(q=query)
        if not data:
            return await ctx.warn(f"No results found on Spotify for **{query}**")

        return await ctx.send(data.link)
    
    @commands.command(
        name="spotifytrack",
        usage="none",
        brief="query",
        aliases=[
            "sptrack",
            "spotify",
            "sp",
        ],
        help="```Syntax: spotifytrack (query)\nExample: spotifytrack Full Round Table```",
        description="Finds track results from the Spotify API",
    )
    @commands.cooldown(1, 5, commands.BucketType.user)
    @utils.premium_only()
    async def spotifytrack(self, ctx: Context, *, query: str = None) -> discord.Message:

        if not query:
            return await ctx.send_help()

        data = await self.spotify_client.search_track(q=query)
        if not data:
            return await ctx.warn(f"No results found on Spotify for **{query}**")

        return await ctx.send(data.link)
 
    
    @commands.group(
        aliases=['lf', 'lfm'],
        help='```Syntax: lastfm (subcommand) (argument)```',
        description='View your LastFM data all through Discord commands!',
        usage='send_messages'
    )
    async def lastfm(self, ctx):
        try:
            if ctx.invoked_subcommand is None:
                return await utils.send_command_help(ctx=ctx, command=ctx.command.name)
        except Exception as e:
            print(e)


    @lastfm.command(aliases=['ms', 'mlst'], descriptio='View the track played from your scrobble count', usage='none', brief='scrobble number', help="```Syntax: lastfm milestone (scrobble)\nExample: lastfm milestone 40000```")
    @commands.guild_only()
    @commands.cooldown(1, 15,  commands.BucketType.member)
    async def milestone(self, ctx: commands.Context, n: int):
        try:
            n_display = ordinal(n)
            if n < 1:
                raise exceptions.Warning(
                    "Please give a number between 1 and your total amount of listened tracks."
                )
            per_page = 100
            dd = await utils.index_user(author=ctx.author.id)
            pre_data = await utils.api_req(self, params=
                {"user": dd, "method": "user.getrecenttracks", "limit": per_page}
            )
            total = int(pre_data["recenttracks"]["@attr"]["total"])
            if n > total:
                raise exceptions.Warning(
                    f"You have only listened to **{total}** tracks! Unable to show {n_display} track"
                )

            remainder = total % per_page
            total_pages = int(pre_data["recenttracks"]["@attr"]["totalPages"])
            if n > remainder:
                n = n - remainder
                containing_page = total_pages - math.ceil(n / per_page)
            else:
                containing_page = total_pages

            final_data = await utils.api_req(self, params=
                {
                    "user": dd,
                    "method": "user.getrecenttracks",
                    "limit": per_page,
                    "page": containing_page,
                }
            )

            tracks = list(reversed(final_data["recenttracks"]["track"]))[:100]
            nth_track = tracks[(n % 100) - 1]
            return await ctx.send(embed=discord.Embed(description=f"<:lastfm:1350547549424980059> {ctx.author.mention}: Your **{n_display}** scrobble was **{nth_track['name']}** by **[{nth_track['artist']['#text']}](https://last.fm/music/{nth_track['artist']['#text']})**"))
        except Exception as e:
            raise commands.errors.CommandInvokeError()
        
    @lastfm.command(
        name='taste',
        aliases=['compare'],
        description='Compare music taste with someone else',
        help='```Syntax: lastfm taste (user)\nExample: lastfm taste @kapo```',
        brief='user',
        usage='none'
    )
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def fm_taste(self, ctx, user: discord.User):
        existing = await utils.index_user(author=user.id)
        if not existing:
            return await utils.send_error(ctx, f"You haven't set your **Last.FM username**. Visit **[here](https://kyosbot.xyz/commands/#lastfm)**")
    
        
        if user == ctx.author:
            return await utils.send_error(ctx, "You need to compare with someone **other** than yourself.")
        
        msg = await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: **Indexing** and gathering lists..."))
        
        author_data = await utils.api_req(self, params=
            {
                "user": await utils.index_user(author=ctx.author.id),
                "method": "library.getartists",
                "period": "overall",
                "limit": 1000,
            }
        )
        
        user_data = await utils.api_req(self, params=
            {
                "user": await utils.index_user(author=user.id),
                "method": "library.getartists",
                "period": "overall",
                "limit": 1000,
            }
        )
        
        l = {}
        tt = []
        mm = []
        n = []
        t = []
        m = []
        
        for artist in author_data["artists"]["artist"]:
            l.update({artist['name']: int(artist['playcount'])})
        
        for artist in user_data['artists']['artist']:
            if artist['name'] in l:
                t.append(artist['name'])
                m.append(int(l.get(artist['name'])))
                n.append(artist['url'])
                mm.append(int(artist['playcount']))
        
        data = {"artists": t, ctx.author: m, user: mm, "urls": n}
        
        if not t:
            await utils.send_error(ctx, "You haven't listened to any artists yet.")
        
        rows = []
        ddddd = 0
        loopamount = len(data['artists'])
        amount = len(max(t, key=len))
        dd = []
        
        for i, artist_name in enumerate(t, start=0):
            authp = int(data[ctx.author][i])
            userp = int(data[user][i])
            artist = data['artists'][i]
            ddddd += 1
            if ddddd == 9:
                break
            if i == loopamount:
                break
            sym = " > " if authp > userp else " < "
            spaces_needed = int(amount) - int(len(data['artists'][i])) + 1
            spaces = " " * int(spaces_needed)
            dd.append(spaces_needed)
            rows.append(f"**{artist}:**{spaces}{authp}{sym}{userp}\n")
        
        desc = "".join(r for r in rows)
        embed = discord.Embed(
            title=f"Music Taste Comparison {ctx.author.display_name} vs {user.name}",
            description=f">>> {desc}",
            color=discord.Color.dark_gray()
        ).set_author(name=ctx.author.display_name, icon_url=ctx.author.avatar if ctx.author.avatar else None)
        embed.timestamp = ctx.message.created_at
        
        with contextlib.suppress(discord.NotFound):
            await ctx.send(embed=embed)
            await msg.delete()
            
    @lastfm.command(
        aliases=["wk", "whomstknows"],
        usage='send_messages',
        description='Find out who knows the specified artist the most',
        brief='artist',
        help="```Syntax: lastfm whoknows (artist)\nExample: lastfm whoknows Lil Skies```"
    )
    @commands.guild_only()
    @commands.cooldown(1, 15,  commands.BucketType.member)
    async def whoknows(self, ctx, *, artistname=None):
        async with ctx.typing():
            try:
                if artistname is None:
                    laying = {"artist": None, "album": None, "track": None}
                    data = await utils.api_req(self, params=
                        {"user": await utils.index_user(author=ctx.author.id), "method": "user.getrecenttracks", 'limit': 1}, ignore_errors=True)
                    if data is None:
                        return None
                    tracks = data["recenttracks"]["track"]
                    playing = {"artist": None, "album": None, "track": None}
                    artistname = playing["artist"] = tracks[0]["artist"]["#text"]

                listeners = []
                tasks = []
                for user_id, lastfm_username in await utils.server_lastfm_usernames(self, ctx=ctx):
                    member = ctx.guild.get_member(user_id)
                    if member is None:
                        continue

                    tasks.append(self.get_playcount(artistname, lastfm_username, member))

                if tasks:
                    data = await asyncio.gather(*tasks)
                    for playcount, member, name in data:
                        artistname = name
                        if playcount > 0:
                            listeners.append((playcount, member))
                else:
                    return await utils.send_error(ctx, f"LastFM accounts have not been set ")

                artistname = discord.utils.escape_markdown(artistname)

                rows = []
                total = 0
                artisi = artistname.title()
                content = discord.Embed(
                    title=f"Top listeners for {artisi}",
                    description="",
                    url=f"https://discord.gg/kyos",
                    color=discord.Color.dark_gray()
                )
                for i, (playcount, member) in enumerate(
                    sorted(listeners, key=lambda p: p[0], reverse=True), start=1
                ):
                    if i == 1:
                        rank = '👑'
                    else:
                        rank = f"`{i:1}.`"
                    rows.append(
                        f"{rank} **[{utils.displayname(member)}](https://www.last.fm/user/{await utils.index_user(member.id)})** with **{playcount:,}** {utils.format_plays(playcount)}"
                    )
                    total += playcount
                content.set_author(name=f"{ctx.author}", icon_url=ctx.author.display_avatar)
                content.set_footer(text=f"{len(rows)} entries")
                if len(rows) <= 24:
                    content.description = "\n".join(rows)
                    return await ctx.send(embed=content)
                if not rows:
                    return await utils.send_error(ctx, f"LastFM accounts have not been setup.")
                else:
                    await utils.send_as_pages(ctx, content, rows)
            except Exception as e:
                print(e)

    @lastfm.command(
        name='mostcrowns',
        aliases=['mc', 'mstcrowns'],
        description='View the people with the most artist crowns',
        brief='none',
        help='```Syntax: lastfm mostcrowns```',
        usage='send_messages'
    )
    @commands.cooldown(2, 12, commands.BucketType.member)
    @commands.guild_only()
    async def lfmc(self, ctx: Context):
        guild_user_ids = [member.id for member in ctx.guild.members]

        people_cursor = self.lastfm_db.find({"user_id": {"$in": guild_user_ids}})
        people = await people_cursor.to_list(length=50)
        if not people:
            return await utils.send_error(ctx, "No data found for artist crowns.")

        sorted_people = sorted(people, key=lambda person: len(person.get("crowns", [])), reverse=True)

        

        rows = []
        for person in sorted_people:
            m = self.bot.get_user(person['user_id'])
            if m:
                rows.append(
                    f"**[{m.name}](https://last.fm/user/{person['lastfm_username']})** - `{len(person.get("crowns", [])):,}` crowns"
                )
            else:
                rows.append(
                    f"**[Unknown User](https://last.fm/user/{person['lastfm_username']})** - `{len(person.get("crowns", [])):,}` crowns"
                )


        if not rows:
            return await utils.send_error(ctx,"No data found for artist crowns.")

        embed = discord.Embed(
            title='Most Artist Crowns',
            url='https://discord.gg/kyos',
            description='\n'.join(rows[:10]), 
            timestamp=ctx.message.created_at,
            color=discord.Color.dark_gray()
        )


        await ctx.paginate(embed)

    
    @lastfm.command(
        usage='send_messages',
        description='Claim all available crowns in the server.',
        brief='none',
        help="```Syntax: lastfm claimcrowns```"
    )
    @commands.guild_only()
    @commands.cooldown(1, 43200, commands.BucketType.member)
    async def claimcrowns(self, ctx):
        async with ctx.typing():
            try:
                msg = await ctx.send(embed=discord.Embed(description=f"⚙️ {ctx.author.mention}: Indexing **Last.fm library...**", color=discord.Color.dark_gray()))
                user_lastfm = await utils.index_user(author=ctx.author.id)
                if not user_lastfm:
                    return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **lastfm** account found for **{ctx.author.display_name}**", color=discord.Color.dark_gray()))

                members_lastfm = await utils.server_lastfm_usernames(self, ctx=ctx)
                if not members_lastfm:
                    return await utils.send_error(ctx, "No LastFM accounts are linked in this server.")

                top_artists_data = await utils.api_req(
                    self, 
                    params={"user": user_lastfm, "method": "user.gettopartists", "period": "overall", "limit": 200}
                )
                if not top_artists_data or "topartists" not in top_artists_data:
                    return await utils.send_error(ctx, "Failed to fetch your top artists.")

                top_artists = top_artists_data["topartists"]["artist"]
                claimed_crowns = []
                lost_crowns = []
                await msg.edit(embed=discord.Embed(description=f"⚙️ {ctx.author.mention}: Indexing **Last.fm track count...**", color=discord.Color.dark_gray()))
                for artist_data in top_artists:
                    artist_name = artist_data["name"]
                    user_playcount = int(artist_data["playcount"])


                    tasks = []
                    for user_id, lastfm_username in members_lastfm:
                        member = ctx.guild.get_member(user_id)
                        if member is None:
                            continue
                        tasks.append(self.get_playcount(artist_name, lastfm_username, member))

                    if tasks:
                        results = await asyncio.gather(*tasks)
                        listeners = [
                            (playcount, member) 
                            for playcount, member, _ in results if playcount > 0
                        ]
                        listeners = sorted(listeners, key=lambda x: x[0], reverse=True)

                        if listeners and listeners[0][1] == ctx.author and listeners[0][0] == user_playcount:

                            current_crown_holder = await self.lastfm_db.find_one({"crowns": artist_name})
                            if current_crown_holder and current_crown_holder["user_id"] != ctx.author.id:
    
                                await self.lastfm_db.update_one(
                                    {"user_id": current_crown_holder["user_id"]}, 
                                    {"$pull": {"crowns": artist_name}}
                                )
                                lost_crowns.append((artist_name, current_crown_holder["user_id"]))

                            await self.lastfm_db.update_one(
                                {"user_id": ctx.author.id},
                                {"$addToSet": {"crowns": artist_name}},
                                upsert=True
                            )
                            claimed_crowns.append(artist_name)

                await msg.edit(embed=discord.Embed(description=f"⚙️ {ctx.author.mention}: Appending **to lists...**", color=discord.Color.dark_gray()))

                try:
                    await msg.delete()
                except:pass
                
                return await utils.send_blurple(ctx, f"**Successfully claimed** `{len(claimed_crowns)}` artist crowns!")

            except Exception as e:
                print(e)
                raise commands.errors.CommandError("Failed to claim crowns.")

    @lastfm.command(name='crowns', aliases=['crownss', 'mycrowns', 'viewcrowns'], description='View your artist crowns', brief='none', usage='none', help='```Syntax: lastfm crowns```')
    @commands.guild_only()
    @commands.cooldown(1, 5,  commands.BucketType.member)
    async def lfcrowns(self, ctx: Context, member: discord.Member = None):
        if member is None:
            member = ctx.author
        inderr = await self.lastfm_db.find_one({"user_id": member.id})
        if inderr is None:
            return await ctx.send(embed=discord.Embed(description=f"🔎 {ctx.author.mention}: No **Last.fm** account found for **{member.name}**", color=discord.Color.dark_gray()))
        else:
            if not inderr.get("crowns") or len(inderr.get("crowns")) == 0:
                return await ctx.send(embed=discord.Embed(description=f"📖 {ctx.author.mention}: No **crowns** found for **[{inderr.get("lastfm_username")}](https://last.fm/user/{inderr.get("lastfm_username")})**", color=discord.Color.dark_gray()))
            embed=discord.Embed(color=discord.Color.dark_gray(), description="\n".join([f"[{gg}](https://last.fm/music/{gg.replace(" ", "+")})" for gg in inderr.get("crowns")]), title=f"{member.name}'s Crowns")
            return await ctx.paginate(embed)
            
            
    @lastfm.command(
        aliases=['prof', 'whois'],
        usage='send_messages',
        description='View yours or another members lastfm profile',
        brief='member',
        help="```Syntax: lastfm profile (member)\nExample: lastfm profile @kapo,,```"
    )
    @commands.cooldown(1, 5,  commands.BucketType.member)
    async def profile(self, ctx, user: discord.User = None):
        async with ctx.typing():
            if user == None:
                user = ctx.author
            existing = await utils.index_user(author=user.id)
            if existing is None:
                return await ctx.send(f"No Lastfm account has been set for, **{user}**")
            message = await ctx.send(embed=await utils.get_userinfo_embed(self, username=existing))
            
    @lastfm.command(
        aliases=['np', 'fm'],
        usage='send_messages',
        description="See what you're playing on lastfm",
        brief='member',
        help="```Syntax: lastfm (subcommand) (member)\nExample: lastfm fm @kapo,,```"
    )
    @commands.cooldown(1, 7, commands.BucketType.user)
    async def nowplaying(self, ctx, member: discord.Member = None):
        async with ctx.typing():
            if member is None:
                member = ctx.author
                
            finderr = await self.lf_mode_db.find_one({"user_id": member.id})
            if finderr is not None:
                embed_params = await utils.lastfm_replacements(self, await utils.index_user(member.id), finderr['embed'], member)
                if embed_params:
                    x = await LFMEmbed.EmbedScript.convert(self, ctx, embed_params)
                    return await ctx.send(**x)
                else:
                    raise commands.CheckFailure

            existing = await utils.index_user(author=member.id)
            if existing is None:
                return await utils.send_error(ctx, f'No Lastfm account has been set for **{member}**. Use `lf set (username)` to set it up.')

            message = await ctx.send(
                embed=await utils.now_playing(self, username=existing, avatar=member.avatar.url if member.avatar else None)
            )
            if message:
                try:
                    await message.add_reaction("👍")
                    await message.add_reaction("👎")
                except discord.HTTPException:
                    pass
            else:
                return await utils.send_error(ctx, "track is **unrecognized**")
            return
            
    @lastfm.group(invoke_without_subcommand=True, name='mode', description='Commands for configuring your custom lastfm mode')
    async def lfmode(self, ctx):
        try:
            return await utils.send_command_help(ctx, ctx.command.name)
        except:return
            
    @lfmode.command(name='set', aliases=['embed', 'em'], description='Set your custom nowplaying embed', usage='premium', brief='embed', help='```Syntax: lf mode set (embed code)```')
    @utils.server_premium()
    @commands.cooldown(2, 15, commands.BucketType.user)
    async def lfmodeset(self, ctx, *, embed: str):
        await self.lf_mode_db.update_one({"user_id": ctx.author.id}, {"$set": {"embed": embed}}, upsert=True)
        return await utils.send_blurple(ctx, f"Your **lastfm** mode embed is now set to:\n```{embed}```")
    
    @lfmode.command(name='view', aliases=['current'], description='View your current custom embed', usage='premium', brief='none', help='```Syntax: lf mode current```')
    @utils.server_premium()
    @commands.cooldown(2, 15, commands.BucketType.user)
    async def lfmodecurrent(self, ctx):
        finderr = await self.lf_mode_db.find_one({"user_id": ctx.author.id})
        if finderr is None:
            return await utils.send_error(ctx, f"You don\'t **currently** have one set, run `lf mode set (embed)` to set it")
        return await utils.send_blurple(ctx, f"Your **current** lastfm custom embed is set to:\n```{finderr['embed']}```")
    
    @lfmode.command(name='steal', aliases=['stl'], description='Steal someones nowplaying custom embed', usage='premium', brief='member', help='```Syntax: lf mode steal (member)\nExample: lf mode steal @kap.v2```')
    @utils.server_premium()
    @commands.cooldown(1, 60, commands.BucketType.user)
    async def lfmodesteal(self, ctx, member: discord.Member):
        finderr = await self.lf_mode_db.find_one({"user_id": member.id})
        if finderr is None:
            return await utils.send_error(ctx, f"**{member.name}** does not have a **custom embed** set")
        
        finderr2 = await self.lf_mode_db.find_one({"user_id": ctx.author.id})
        if finderr2 is None:
            return await utils.send_error(ctx, f"You don\'t **currently** have a **custom embed** set, run `lf mode set (embed)` to set it")
        await self.lf_mode_db.update_one({"user_id": ctx.author.id}, {"$set": {"embed": finderr['embed']}})
        return await utils.send_blurple(ctx, f"Suucessfully stole **{member.name}'s** custom embed:\n```{finderr['embed']}```")
        
    
    @lastfm.command(
        aliases=['yt'],
        usage='send_messages',
        description='Fetch your now playing song on youtube',
        brief='member',
        help='```Syntax: lf yt```'
    )
    @commands.cooldown(1, 9, commands.BucketType.user)
    async def youtube(self, ctx, user: discord.User = None):
        async with ctx.typing():
            if user == None:
                user = ctx.author
            existing = await utils.index_user(author=user.id)
            if existing is None:
                return await ctx.send(f'No Lastfm account has been set for, **{user}**')
            try:
                return await ctx.reply(await utils.scrape_np_to_yt(self, username=existing))
            except:
                return await utils.send_issue(ctx, "No results found... rip")

    @lastfm.command(
        aliases=['cv'],
        usage='send_messages',
        description='Fetch the cover for your currently playing song.',
        brief='member',
        help='```Syntax: lf cover```'
    )
    @commands.cooldown(1, 9, commands.BucketType.user)
    async def cover(self, ctx, user: discord.User = None):
        async with ctx.typing():
            if user == None:
                user = ctx.author
            existing = await utils.index_user(author=user.id)
            if existing:
                data = await utils.api_req(self, params=
                {"user": existing, "method": "user.getrecenttracks", "limit": 1}
                )
                image_url = data["recenttracks"]["track"][0]["image"][-1]["#text"]
                image_hash = image_url.split("/")[-1].split(".")[0]
                big_image_url = self.cover_base_urls[4].format(image_hash)
                artist_name = data["recenttracks"]["track"][0]["artist"]["#text"]
                album_name = data["recenttracks"]["track"][0]["album"]["#text"]
                async with aiohttp.ClientSession() as session:
                    async with session.get(big_image_url) as response:
                        buffer = io.BytesIO(await response.read())
                        return await ctx.reply(
                            file=discord.File(fp=buffer, filename=image_hash + ".jpg"),
                            embed=await utils.now_playing3(self, username=existing,
                                                            avatar=user.avatar.url if user.avatar else None)
                        )
    
    @commands.command(
        aliases=['np'],
        usage='send_messages',
        description="See what you're playing on lastfm",
        brief='member',
        help="```Syntax: fm (member)\nExample: fm @kapo```"
    )
    @commands.cooldown(1, 7, commands.BucketType.user)
    async def fm(self, ctx, member: discord.Member = None):
        async with ctx.typing():
            if member is None:
                member = ctx.author
                
            finderr = await self.lf_mode_db.find_one({"user_id": member.id})
            if finderr is not None:
                embed_params = await utils.lastfm_replacements(self, await utils.index_user(member.id), finderr['embed'], member)
                if embed_params:
                    x = await LFMEmbed.EmbedScript.convert(self, ctx, embed_params)
                    return await ctx.send(**x)
                else:
                    raise commands.CheckFailure

            existing = await utils.index_user(author=member.id)
            if existing is None:
                return await utils.send_error(ctx, f'No Lastfm account has been set for **{member}**. Use `lf set <username>` to set it up.')

            message = await ctx.send(
                embed=await utils.now_playing(self, username=existing, avatar=member.avatar.url if member.avatar else None)
            )
            if message:
                try:
                    await message.add_reaction("👍")
                    await message.add_reaction("👎")
                except discord.HTTPException:
                    pass
            else:
                return await utils.send_error(ctx, "track is **unrecognized**")
            return

    async def file(self, url: str, filename: str = 'kyos_lfm_collage_srg.png'):
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                data = await resp.read()
                return discord.File(BytesIO(data), filename=filename)
            
    @lastfm.command(aliases=['clg', 'colage', 'collagee'], name='collage', description='Generate a collage of your LastFM tracks!', usage='none', brief='member', help='```Syntax: lastfm collage (member)\nExample: lastfm collage @kap.v2```')
    @commands.cooldown(1, 15, commands.BucketType.user)
    async def lf_collage(self, ctx: commands.Context, member: discord.Member = None, length: typing.Literal["7day", "1month", "3month", "6month", "12month", "overall"] = "7day", size: typing.Literal["2x2", "3x3", "5x5", "10x10"] = "3x3"):
        if member is None:
            member = ctx.author
            
        existing = await utils.index_user(author=member.id)
        if existing is None:
            return await utils.send_error(ctx, f"**{member.name}** has not set their **LastFM** account with us")
        
        msg = await utils.send_blurple(ctx, f"Generating **LastFM collage** for **{existing}**...")
        collage_f = await self.file(f"https://tapmusic.net/collage.php?user={existing}&type={length}&size={size}&caption=true")
        await asyncio.sleep(2)
        await msg.delete()
        await ctx.send(file=collage_f)

    @lastfm.command(
        aliases = ['login'],
        usage = 'send_messages',
        description = "Login to your Lastfm account",
        brief = 'member',
        help = "```Syntax: lastfm set (username)\nExample: lastfm set rnnr_```"
    )
    @commands.cooldown(1, 5,  commands.BucketType.member)
    async def set(self, ctx, username = None):
        if username is None:
            return await ctx.send(embed=discord.Embed(description=f"<:lastfm:1267706193959456889> {ctx.author.mention}: Steps to setup a **Lastfm** account:\n1) create an account at https://last.fm\n2) link your **spotify** account to your **last.fm** account in the **applications** tab\n3) use the command `{ctx.prefix}lf login (username)`\n4) you're all done, now check out our **[lastfm commands](https://docs.kyosbot.xyz/server/server-fun/lastfm)** to view your data through kyos!", color=discord.Color.dark_embed()))
        check = await self.lastfm_db.find_one({"user_id": ctx.author.id})
        check_taken = await self.lastfm_db.find_one({"lastfm_username": username})
        if check_taken is not None:
            return await utils.send_issue(ctx, f"This username has **already** been set by someone as their own. If this is your account, [contact us here](https://discord.gg/kyos). Be prepared to show proof of account ownership if claiming it yours.")
        if check is None:
            await self.lastfm_db.insert_one({
                "user_id": ctx.author.id,
                "lastfm_username": str(username)})
            return await utils.send_blurple(ctx, f"Set your **lastfm** account link as **[{username}](https://last.fm/user/{username})**")
        else:
            return await utils.send_error(ctx, f"You already have a **LastFM username set to your Discord account,** please use **lf unset** if you'd like to remove it.")

    @lastfm.command(
        aliases = ['logout'],
        usage = 'send_messages',
        description = "Logout of your lastfm account",
        brief = 'member',
        help = "```Syntax: lastfm (subcommand)\nExample: lastfm unset```"
        )
    @commands.cooldown(1, 7, commands.BucketType.user)
    async def unset(self, ctx):
        check = await self.lastfm_db.find_one({"user_id": ctx.author.id})
        if check:
            await self.lastfm_db.delete_many({"user_id": ctx.author.id})
            return await utils.send_blurple(ctx, f"Your LastFM username has been **removed.**")
        else:
            return await utils.send_issue(ctx, "There is no lastfm data for you. Please use **lastfm set (username)** to set it.")

    @lastfm.command(
        aliases=["ta"],
        usage = 'send_messages',
        description = "See what your topartists on LastFM",
        brief = 'member',
        help = "```Syntax: lastfm (subcommand) (member)\nExample: lastfm ta @kapo,,```"
        )
    @commands.cooldown(1, 7, commands.BucketType.user)
    async def topartists(self, ctx, user: discord.User=None):
        """See your most listened to artists"""
        async with ctx.typing():
            try:
                if user == None:
                    user = ctx.author
                existing = await utils.index_user(author=user.id)
                if existing is None:
                    return await utils.send_issue(ctx, f'{user.mention} has not setup a LastFM account.')
                else:

                    data = await utils.api_req(self, params=
                            {
                                "user": existing,
                                "method": "user.gettopartists",
                                "limit": 10,
                            }
                        )
                user_attr = data["topartists"]["@attr"]
                artists = data["topartists"]["artist"][: 10]

                if not artists:
                    return await utils.send_error(ctx, f"You haven't **listened** to anything yet!")

                description = ""
                for i, artist in enumerate(artists, start=1):
                    name = discord.utils.escape_markdown(artist["name"])
                    plays = artist["playcount"]
                    description += (f"{f'`{i}.`' if i > 1 else ':crown:'} **{name}** - **x{plays}** {utils.format_plays(plays)}\n")


                
                content = discord.Embed(title=f"{existing}'s — All time top artists", color=discord.Color.dark_gray())
                content.description = description
                content.set_thumbnail(url=ctx.author.avatar.url if ctx.author.avatar else None)
                content.set_author(
                    name=ctx.author.display_name,
                    icon_url=ctx.author.avatar.url if ctx.author.avatar else None,
                )

                return await ctx.send(embed=content)
            except Exception as e:
                print(e)

    @commands.Cog.listener("on_message")
    async def cc_listener(self, message: discord.Message):
        user_id = message.author.id
        prem_cache = self.bot.prem_cache

        is_prem = (
            user_id in prem_cache.get('premium_users_tier_3', set()) or
            user_id in prem_cache.get('premium_users_tier_2', set()) or
            user_id in prem_cache.get('premium_users_tier_1', set())
        )
        if message.guild and not message.author.bot and is_prem:
            check = await self.lf_cc_db.find_one({"user_id": message.author.id, "command": message.content})
            if check:
                ctx = await self.bot.get_context(message)
                await ctx.invoke(self.bot.get_command("np"))
    
    @lastfm.command(name='customcommand', aliases=['cc'], description='Set a custom nowplaying command for only yourself', help = "```Syntax: lastfm cc (command)\nExample: lastfm cc kapofm```")
    @utils.server_premium()
    @commands.cooldown(2, 30, commands.BucketType.user)
    async def lf_cc(self, ctx: commands.Context, command: str = None):
        if command is None:
            return await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
        if len(command) >= 6:
            return await utils.send_error(ctx, f"Command cannot **exceed** 7 characters")
        finder = await self.lf_cc_db.find_one({"user_id": ctx.author.id})
        if finder is not None and command == 'view':
            return await utils.send_blurple(ctx, f"Your **current** lastfm custom command is: `{finder.get("command")}`")

        await self.lf_cc_db.update_one({"user_id": ctx.author.id},{"$set": {"command": command}}, upsert=True)
        return await utils.send_blurple(ctx, f"**LastFm custom command** is now: `{command}`")
        
    @lastfm.command(
        aliases=["talb", 'tab'],
        usage = 'send_messages',
        description = "View your topalbums on LastFM",
        brief = 'member',
        help = "```Syntax: lastfm (subcommand) (member)\nExample: lastfm ta @kapo,,```"
        )
    @commands.cooldown(1, 12, commands.BucketType.user)
    async def topalbums(self, ctx, user: discord.User=None):
        async with ctx.typing():
            if user == None:
                user = ctx.author
            existing = await utils.index_user(author=user.id)
            if existing is None:
                return await ctx.send(f'No Lastfm account has been set for, **{user}**')
            else:
                data = await utils.api_req(self, params=
                    {
                        "user": existing,
                        "method": "user.gettopalbums",
                        "limit": 10,
                    }
                )
            user_attr = data["topalbums"]["@attr"]
            albums = data["topalbums"]["album"][: 10]

            if not albums:
                return await utils.send_error(ctx, f"You haven't **listened** to anything yet!")

            description = ""
            for i, album in enumerate(albums, start=1):
                name = discord.utils.escape_markdown(album["name"])
                artist_name = discord.utils.escape_markdown(album["artist"]["name"])
                plays = album["playcount"]
                description += (
                    f"{f'`{i}.`' if i > 1 else ':crown:'} **{name}** by {artist_name} (Plays: **{plays}** {utils.format_plays(plays)})\n"
                )
 
            image_url = albums[0]["image"][-1]["#text"]
            content = discord.Embed(color=discord.Color.dark_gray())
            content.description = description
            content.set_thumbnail(url=image_url)
            content.set_author(
                name=f"{user}'s — All time top album's",
                icon_url=user.avatar.url if user.avatar else None,
            )

            return await ctx.send(embed=content)

    @lastfm.command(
        aliases=["tt"],
        usage = 'send_messages',
        description = "View your toptracks using LastFM",
        brief = 'member',
        help = "```Syntax: lastfm (subcommand) (member)\nExample: lastfm toptracks @kapo,,```"
        )
    @commands.cooldown(1, 12, commands.BucketType.user)
    async def toptracks(self, ctx, user: discord.User=None):
        async with ctx.typing():
            if user == None:
                user = ctx.author
            existing = await utils.index_user(author=user.id)
            if existing is None:
                return await ctx.send(f'No Lastfm account has been set for, **{user}**')
            else:
                data = await utils.api_req(self, params=
                    {
                        "user": existing,
                        "method": "user.gettoptracks",
                        "limit": 10,
                    }
                )
            user_attr = data["toptracks"]["@attr"]
            tracks = data["toptracks"]["track"][: 10]

            if not tracks:
                return await utils.send_error(ctx, f"You haven't **listened** to anything yet!")
            
            description = ""
            for i, track in enumerate(tracks, start=1):
                name = discord.utils.escape_markdown(track["name"])
                artist_name = discord.utils.escape_markdown(track["artist"]["name"])
                plays = track["playcount"]
                description += (
                    f"{f'`{i}.`' if i > 1 else ':crown:'} **x{plays}** {utils.format_plays(plays)}: **{name}** by **{artist_name}**\n"
                )


            color = discord.Color.dark_gray()
            content = discord.Embed(title=f"{existing}'s Top Tracks", color=color)
            content.set_thumbnail(url=ctx.author.avatar.url if ctx.author.avatar else None)
            content.description = description
            content.set_author(
                name=ctx.author.display_name,
                icon_url=ctx.author.avatar.url if ctx.author.avatar else None,
            )
            return await ctx.send(embed=content)

    @lastfm.command(
        aliases=["recents", "re", 'latest', 'last', 'rec'],
        usage = 'none',
        description = "View the last songs you played using LastFm",
        brief = 'member',
        help = "```Syntax: lastfm (subcommand) (member)\nExample: lf recent @kapo.v2```"
        )
    @commands.cooldown(1, 12, commands.BucketType.user)
    async def recent(self, ctx, user: discord.User=None):
        async with ctx.typing():
            if user == None:
                user = ctx.author
            existing = await utils.index_user(author=user.id)
            if existing is None:
                return await ctx.send(f'No Lastfm account has been set for, **{user}**')
            else:

                data = await utils.api_req(self, params=
                    {"user": await utils.index_user(author=user.id), "method": "user.getrecenttracks", "limit": 10}
                )
                user_attr = data["recenttracks"]["@attr"]
                tracks = data["recenttracks"]["track"][:10]

                if not tracks:
                    return await utils.send_error(ctx, f"You haven't **listened** to anything yet!")
                
  
                description = ""
                for track in tracks:
                    name = discord.utils.escape_markdown(track["name"])
                    artist_name = discord.utils.escape_markdown(track["artist"]["#text"])
                    description += (f"***{name}*** by **{artist_name}**\n")

                image_url = tracks[0]["image"][-1]["#text"]
                color = discord.Color.dark_gray()
                content = discord.Embed(url=f"https://www.last.fm/user/{existing}",title=f"{existing}'s recent tracks", color=color)
                content.description = description
                content.set_thumbnail(url=image_url)
                content.set_author(
                    name=f"{ctx.author.display_name}",
                    icon_url=ctx.author.avatar if ctx.author.avatar else '',
                )

                return await ctx.send(embed=content)


    async def get_playcount(self, artist, username, reference=None):
        data = await utils.api_req(self, params=
			{
				"method": "artist.getinfo",
				"user": username,
				"artist": artist,
				"autocorrect": 1,
			}
		)
        try:
            count = int(data["artist"]["stats"]["userplaycount"])
        except (KeyError, TypeError):
            count = 0

        name = data["artist"]["name"]

        if reference is None:
            return count, None, None
        return count, reference, name

    @lastfm.command(name='plays', aliases=['plys', 'pls', 'playcount'], description='View your plays for the current artist.', help='```Syntax: lastfm plays (artist)\nExample: lastfm plays cigarettes after sex```', brief='artist')
    @commands.cooldown(1, 12, commands.BucketType.user)
    async def lf_plays(self, ctx: commands.Context, *, artist: str = None) -> discord.Message:
        async with ctx.typing():
            user = ctx.author
            existing = await utils.index_user(author=user.id)
            if existing is None:
                return await utils.send_error(ctx, f"You haven't linked a **last.fm account**, execute `{ctx.prefix}lastfm login`")
            else:
                if artist is None:
                    data = await utils.api_req(self, params={
                        "user": await utils.index_user(author=user.id),
                        "method": "user.getrecenttracks",
                        "limit": 1
                    })
                    track = data["recenttracks"]["track"][0]  # Access the first track directly
                    artist = discord.utils.escape_markdown(track["artist"]["#text"])
                    
                playcount, _, artist_name = await self.get_playcount(artist, existing)
                return await ctx.send(
                    embed=discord.Embed(
                        description=f"🎵 {ctx.author.mention}: You have `{playcount:,}` {utils.format_plays(playcount)} for **[{artist.title()}](https://last.fm/music/{artist.replace(' ', '+')})**",
                        color=discord.Color.blue()
                    )
                )


async def setup(bot):
    await bot.add_cog(lastfm(bot))
