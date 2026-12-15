

from kyos_core.utils import *
from ast import List
from asyncio import Queue
from discord.ext import commands
from urllib.parse import quote_plus
from discord import (Attachment, Embed, HTTPException, Member, Message,
                     VoiceState)
from pomice.enums import LogLevel
from contextlib import suppress
import random
from humanfriendly import parse_timespan
import discord
from helpers.context import Context
from asyncio import Queue, TimeoutError
from datetime import datetime, timedelta
import asyncio
import kyos_core.utils as utils
from time import time
from typing import Literal
import traceback
from async_timeout import timeout
from _db_initiator import db
from discord import Attachment, Embed, Member, Message, VoiceState
from discord.ext.commands import Cog, CommandError, command
from pomice import (NodePool, NoNodesAvailable, Player, Playlist, QueueEmpty,
                    Track)
from helpers.converters import Percentage, Position
from helpers.utilities import format_duration, human_timedelta, shorten
import logging
logger = logging.getLogger('discord')

async def send_music(ctx, message):
    msg=await ctx.send(embed=discord.Embed(color=discord.Color.dark_blue(), description=f"🎵  {ctx.author.mention}: {message}"))
    return msg


class KyosPlayer(Player):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._is_playing = False  # Internal private attribute
        self.queue: Queue = Queue()
        self.track: Track = None
        self.loop: Literal["track", "queue", False] = False
        self.waiting: bool = False
        self.invoke_id: int = None

    @property
    def is_playing(self):
        return self._is_playing

    @is_playing.setter
    def is_playing(self, value):
        self._is_playing = value  # Setter method for the property
        
    async def insert(self, track: Track, bump: bool = False) -> Track:
        if bump:
            queue = self.queue._queue
            queue.insert(0, track)
        else:
            await self.queue.put(track)

        return track

    async def next(self) -> Track:
        if self.is_playing or self.waiting:
            return

        self.waiting = True
        if self.loop == "track" and self.track:
            pass

        else:
            try:
                async with timeout(180):
                    self.track = await self.queue.get()
            except TimeoutError:
                return await self.destroy()

        self.waiting = False

        if self.loop == "queue":
            await self.queue.put(self.track)

        await self.play(self.track)
        if (
            text_channel := self.guild.get_channel(self.invoke_id)
        ) and self.loop != "track":
            await text_channel.send(embed=discord.Embed(description=f"{self.track.requester.mention}: Now playing [`{self.track.title}`](https://kyosbot.xyz)", color=discord.Color.dark_gray()))


    async def skip(self) -> Track:
        if self.is_paused:
            await self.set_pause(False)

        return await self.stop()

import pomice
logger = logging.getLogger('discord')
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
file_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))
logger.addHandler(file_handler)
from builtins import bot
class music(Cog):
    def __init__(self, bot) -> None:
        self.bot = bot
        self.pomice = pomice.NodePool()
        self.playerlists = db['playlists']
        bot.loop.create_task(self.start_nodes())
        
    async def start_nodes(self):
        self.bot.node = await self.pomice.create_node(
            bot=self.bot,
            identifier="kyos",
            host='127.0.0.1',
            port=2333,
            password="youshallnotpass",
            spotify_client_id="9864877681784d7e886e974164c6bea4",
            spotify_client_secret="a7cae40538874aeca276bbfedf840863"
        )
        logger.info("Initialized pomice node")
            
    @Cog.listener()
    async def on_pomice_track_end(
        self,
        player: KyosPlayer,
        track: Track,
        reason: str,
    ) -> None:
        await player.next()

    @Cog.listener()
    async def on_voice_state_update(
        self, member: Member, before: VoiceState, after: VoiceState
    ) -> None:
        if not member.id == self.bot.user.id:
            return

        if not hasattr(self.bot, "node") or not (
            player := self.bot.node.get_player(member.guild.id)
        ):
            return

        if not after.channel:
            await player.destroy()

    async def get_player(self, ctx: Context, *, connect: bool = False) -> KyosPlayer:
        if not hasattr(self.bot, "node"):
            raise CommandError(
                "The **connection** to the **node** hasn't been established!"
            )

        if not (voice := ctx.author.voice):
            return await send_error(ctx, "You're not connected to a **voice channel**")

        elif (bot_voice := ctx.guild.me.voice) and (
            voice.channel.id != bot_voice.channel.id
        ):
            return await send_error(ctx, f"You're not connected to my **voice channel** ({ctx.guild.me.voice.channel.jump_url})")

        if not ctx.guild.me.voice or not (
            player := self.bot.node.get_player(ctx.guild.id)
        ):
            if not connect:
                return await send_error(ctx, "I'm not connected to a **voice channel**.")
            else:
                try:
                    await ctx.author.voice.channel.connect(
                        cls=KyosPlayer, self_deaf=True
                    )
                except NoNodesAvailable:
                    raise CommandError(
                        "The **connection** to the **node** hasn't been established!"
                    )

                player = self.bot.node.get_player(ctx.guild.id)
                player.invoke_id = ctx.channel.id
                await player.set_volume(50)

        return player

    @command(name="current", description='View the current track', usage='none', brief='none', help='```Syntax: current```')
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def current(self, ctx: Context) -> Message:

        player: KyosPlayer = await self.get_player(ctx)

        if not player.current:
            return await send_error(ctx, f"Nothing is **currently** playing.")

        return await send_music(ctx, f"{player.current.requester.mention}: Currently playing [`{player.current.title}`](https://kyosbot.xyz)")
    
    @command(name="loop", aliases=["repeat"], description='Loop the current track', usage='none', brief='none', help='```Syntax: loop```')
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def loop(self, ctx: Context) -> Message:
        player: KyosPlayer = await self.get_player(ctx)

        if not player.current:
            return await send_error(ctx, "Nothing is **currently** playing.")

        if player.loop == "track":
            player.loop = False
            return await send_music(ctx, f"Looping is **disabled**.")

        player.loop = "track"
        return await send_music(ctx, f"Looping [`{player.current.title}`](https://kyosbot.xyz)")

    @command(
        name="play",
        help='```Syntax: play (song/playlist)\nExample: play goliath```',
        usage="None",
        brief="song/playlist",
        aliases=[
            "queue",
            "q",
            "p",
        ],
        description='Queue/play a song/playlist'
    )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def play(self, ctx: Context, *, query: str | Attachment = None) -> None:

        player: KyosPlayer = await self.get_player(ctx, connect=True)

        if not query and ctx.invoked_with in ("queue", "q"):
            # if not (queue := player.queue._queue):
            #     return await ctx.send_help()
            
            

            tracks = list()
            if track := player.current:
                tracks.append(
                    f"🎧 **Listening to:** [**{shorten(track.title, 23)}**](https://kyosbot.xyz) "
                    + (
                        f"by **{track.author}** " if track.track_type.value == "spotify" else ""
                    )
                    + (
                        f"| `{format_duration(player.position)}` / `{format_duration(track.length)}`"
                        if not track.is_stream
                        else ""
                    )
                )

            if queue := player.queue._queue:
                for track in queue:
                    tracks.append(
                        f"`{len(tracks)}` [**{shorten(track.title, 30)}**](https://kyosbot.xyz) - **{track.requester.name}**"
                    )

            return await ctx.paginate(
                Embed(
                    title=f"Music Queue",
                    color=discord.Color.dark_gray(),
                    description="\n".join(tracks) if tracks else "No songs in the queue.",
                ),
                chunk_after=15,
                entry_difference=0,
                display_entries=False,
                text="track queued|tracks queued",
            )

        elif not query:
            return await ctx.send_help()

        elif not isinstance(query, str):
            query = query.url

        try:
            result: list[Track] | Playlist = await player.get_tracks(
                query=query, ctx=ctx
            )
        except:
            return await ctx.send(embed=discord.Embed(color=discord.Color.dark_gray(), description=f"🔎 {ctx.author.mention}: No results found for `{query}...`"))

        if not result:
            return await ctx.send(embed=discord.Embed(color=discord.Color.dark_gray(), description=f"🔎 {ctx.author.mention}: No results found for `{query}...`"))

        if isinstance(result, Playlist):
            for track in result.tracks:
                await player.insert(track)

            await send_music(ctx, 
                f"Queuing **{result.track_count} tracks** from [**{result.name}**](https://kyosbot.xyz)"
            )

        else:
            track = result[0]
            await player.insert(track)
            await ctx.guild.me.voice.channel.edit(status=track.title)
            if player.is_playing:
                await send_music(ctx, f"Queued [`{track.title}`](https://kyosbot.xyz)")

        if not player.is_playing:
            await player.next()
            await ctx.guild.me.voice.channel.edit(status=track.title)
            if player.invoke_id != ctx.channel.id:
                await ctx.message.add_reaction('✅')

    @command(
        name="seek",
        usage="none",
        brief='time',
        help='```Syntax: seek (time)\nExample: seek +30s```',
        aliases=[
            "rw"
        ]
    )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def seek(self, ctx: Context, position: Position) -> None:


        player: KyosPlayer = await self.get_player(ctx)

        if not player.current:
            return await ctx.send("Nothing is **currently** playing!")

        await player.seek(max(0, min(position, player.current.length)))
        await ctx.message.add_reaction('✅')
        
    @command(
        name="skip",
        aliases=["sk"],
        description='Skip to the next track in queue',
        usage='None',
        brief='index',
        help='''```Syntax: skip (index)
    - No index: Skips to the next track
    - With index: Skips to the specified track in the queue```'''
    )
    @check_voted()
    @commands.cooldown(1, 3, commands.BucketType.guild)
    async def skip(self, ctx: Context, index: int = None) -> None:
        player: KyosPlayer = await self.get_player(ctx)

        queue_length = len(player.queue._queue)
        if queue_length == 0:
            return await send_error(ctx, "The **queue** is empty!")

        if index is None:
            await player.skip()
            await ctx.message.add_reaction('⏭️')
        else:
            if index < 1 or index > queue_length:
                return await send_error(ctx, f"Please provide an index between **1** and **{queue_length}**")

            for _ in range(index - 1):
                player.queue._queue.popleft()

            await player.skip()
            await ctx.message.add_reaction('⏭️')

        if player.track:
            await ctx.guild.me.voice.channel.edit(status=f"{player.track.title[:90]}")

    @command(name="pause", aliases=["stop", "ps"], description='Pause the track', usage='none', brief='none', help='```Syntax: pause```'  )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def pause(self, ctx: Context) -> None:

        player: KyosPlayer = await self.get_player(ctx)

        if player.is_paused:
            return await send_error(ctx, "There isn't a **track** playing")

        await player.set_pause(True)
        await ctx.message.add_reaction("⏸️")

    @command(
        name="resume",
        aliases=["unpause","res"],
        description='Resume the track',
        usage='none',
        brief='none',
        help='```Syntax: resume```'     
    )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def resume(self, ctx: Context) -> None:

        player: KyosPlayer = await self.get_player(ctx)

        if not player.is_paused:
            return await send_error(ctx, "The **track** isn't paused.")

        await player.set_pause(False)
        await ctx.message.add_reaction("⏯️")

    @command(
        name="shuffle",
        aliases=["mix"],
        description='Shuffle the music queue',
        brief='none', 
        usage='none',
        help='```Syntax: shuffle```'
    )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def shuffle(self, ctx: Context) -> None:

        player: KyosPlayer = await self.get_player(ctx)

        if not (queue := player.queue._queue):
            return await send_error(ctx, "The **queue** is empty.")

        random.shuffle(queue)
        await ctx.message.add_reaction("🔀")

    @command(
        name="move",
        aliases=['mv','mov', 'mve'],
        usage="none",
        brief='index, new index',
        description='Move a track in the queue',
        help='```Syntax: move (index) (new index)\nExample: move 1 4```'
    )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def move(self, ctx: Context, index: int, new_index: int) -> Message:

        player: KyosPlayer = await self.get_player(ctx)

        if not (queue := player.queue._queue):
            return await send_error(ctx, "The **queue** is empty.")

        if index < 1 or index > len(queue):
            return await send_error(ctx, 
                f"The **index** must be between `1` and `{len(queue)}`"
            )

        if new_index < 1 or new_index > len(queue):
            return await send_error(ctx, 
                f"The **new index** must be between `1` and `{len(queue)}`"
            )

        track = queue[index - 1]
        del queue[index - 1]
        queue.insert(new_index - 1, track)

        return await send_music(ctx, 
            f"Moved [**{track.title}**](https://kyosbot.xyz) to index placement `#{new_index}`"
        )

    @command(
        name="remove",
        aliases=['rem', 'remtrack', 'remqueue', 'rmv'],
        brief="index",
        usage="none",
        description='Remove a track from the queue',
        help='```Syntax: remove (index)\nExample: remove 3```'
    )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def remove(self, ctx: Context, index: int) -> Message:

        player: KyosPlayer = await self.get_player(ctx)

        if not (queue := player.queue._queue):
            return await send_error(ctx, "The **queue** is empty.")

        if index < 1 or index > len(queue):
            return await send_error(ctx, 
                f"The **index** must be between `1` and `{len(queue)}`"
            )

        track = queue[index - 1]
        del queue[index - 1]

        return await send_music(ctx, 
            f"Removed [`{track.title}`](https://kyosbot.xyz) from the queue"
        )

    @command(
        name="volume",
        usage="none",
        brief="volume",
        aliases=[
            "vol",
            "v",
        ],
        description='Adjust the volume of the music player',
        help='```Syntax: volume (volume)\nExample: volume 50```'
    )
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def volume(self, ctx: Context, volume: Percentage = None) -> Message:
        player: KyosPlayer = await self.get_player(ctx)

        if not player.is_playing:
            return await send_error(ctx, "There isn't a **song** playing!")

        elif not volume:
            return await send_music(ctx, f"The volume is **currently**: `{player.volume}%`")

        await player.set_volume(volume)
        await send_music(ctx, f"Set the **volume** to `{volume}%`")


    @command(name="clearqueue", aliases=['clr', 'cler'], description='Clear the queue', help='```Syntax: clear```', usage='none', brief='none')
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def clear(self, ctx: Context) -> None:

        player: KyosPlayer = await self.get_player(ctx)

        if not (queue := player.queue._queue):
            return await send_error(ctx, "The **queue** is empty.")

        queue.clear()
        await ctx.message.add_reaction("✅")

    @command(name="disconnect", aliases=["dc", "dsc"], description='Disconnect the music player', usage='none', brief='none', help='```Syntax: disconnect```')
    @check_voted()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def disconnect(self, ctx: Context) -> None:

        player: KyosPlayer = await self.get_player(ctx)

        await player.destroy()
        await ctx.message.add_reaction('🚪')

    @commands.group(name="playlist", aliases=["pl"], description='Manage your music playlist', usage='none', brief='none', help='```Syntax: playlist (subcommand)```')
    @utils.premium_only()
    async def playlist(self, ctx: Context) -> None:
        if ctx.invoked_subcommand is None:
            await utils.send_command_help(ctx=ctx, command=ctx.command.qualified_name)
    
    @playlist.command(name="create", aliases=["cr"], description='Create a new playlist', usage='none', brief='none', help='```Syntax: playlist create (name)```')
    @utils.premium_only()
    async def playlist_create(self, ctx: Context):

        if await self.playerlists.find_one({"user_id": ctx.author.id}):
            return await send_error(ctx, f"You already have **personal playlist!**")

        await self.playerlists.insert_one({"user_id": ctx.author.id})
        await send_music(ctx, f"Created your **personal playlist**")
    
    def serialize_track(self, track: Track) -> dict:
        return {
            "title": track.title,
            "uri": track.uri,
            "identifier": track.identifier,
            "author": track.author,
            "length": track.length,
            "is_stream": track.is_stream,
            "thumbnail": getattr(track, "thumb", None),  
        }


    @playlist.command(name="add", aliases=["a"], description='Add a track to your playlist', usage='none', brief='none', help='```Syntax: playlist add (song/playlist)```')
    @utils.premium_only()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def playlist_add(self, ctx: Context, *, query: str | Attachment = None) -> None:

        try:
            player: KyosPlayer = await self.get_player(ctx, connect=True)
            if not query:
                return await send_error(ctx, "No **track** or **playlist** specified.")

            if not isinstance(query, str):
                query = query.url

            try:
                result: list[Track] | Playlist = await player.get_tracks(
                    query=query, ctx=ctx
                )
            except:
                return await send_error(ctx, f"No results found for `{query}...`")

            if not result:
                return await send_error(ctx, f"No results found for `{query}...`")

            if isinstance(result, Playlist):
                serialized_tracks = [self.serialize_track(t) for t in result.tracks]
                await self.playerlists.update_one(
                    {"user_id": ctx.author.id}, {"$push": {"playlist": {"$each": serialized_tracks}}}, upsert=True
                )
                return await send_music(ctx, 
                    f"Added **{result.track_count} tracks** from [**{result.name}**](https://kyosbot.xyz) to your playlist"
                )

            else:
                track = result[0]
                serialized = self.serialize_track(track)
                await self.playerlists.update_one(
                    {"user_id": ctx.author.id}, {"$push": {"playlist": serialized}}, upsert=True
                )
                return await send_music(ctx, f"Added [`{track.title}`](https://kyosbot.xyz) to your playlist")
        except Exception as e:
            await ctx.send(e)
        
    @playlist.command(name="remove", aliases=["rm", "rem"], description='Remove a track from your playlist', usage='none', brief='none', help='```Syntax: playlist remove (index)```')
    @utils.premium_only()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def playlist_remove(self, ctx: Context, index: int) -> Message:

        if not (playlist := await self.playerlists.find_one({"user_id": ctx.author.id})):
            return await send_error(ctx, "You don't have a **playlist**")

        if not (tracks := playlist.get("playlist")):
            return await send_error(ctx, "Your **playlist** is empty.")

        if index < 1 or index > len(tracks):
            return await send_error(ctx, 
                f"The **index** must be between `1` and `{len(tracks)}`"
            )

        track = tracks[index - 1]
        await self.playerlists.update_one({"user_id": ctx.author.id}, {"$pull": {"playlist": track}})

        return await send_music(ctx, 
            f"Removed [`{track.get("title")}`]({track.get("uri") if track.get("uri") else "https://kyosbot.xyz"}) from your playlist"
        )
        
    @playlist.command(name="list", aliases=["ls"], description='View your playlist', usage='none', brief='none', help='```Syntax: playlist list```')
    @utils.premium_only()
    @commands.cooldown(1,3 ,commands.BucketType.guild)
    async def playlist_list(self, ctx: Context) -> Message:

        try:
            if not (playlist := await self.playerlists.find_one({"user_id": ctx.author.id})):
                return await send_error(ctx, "You don't have a **playlist**")

            if not (tracks := playlist.get("playlist")):
                return await send_error(ctx, "Your **playlist** is empty.")


            tracks = [f"`{i+1}` [**{shorten(track.get("title"), 30)}**]({track.get("uri") if track.get("uri") else "https://kyosbot.xyz"}) by **{track.get("author", "Not Found")}**" for i, track in enumerate(tracks)]

            return await ctx.paginate(
                Embed(
                    title=f"Your Playlist",
                    color=discord.Color.dark_gray(),
                    description="\n".join(tracks),
                ),
                chunk_after=15,
                entry_difference=0,
                display_entries=False,
                text="track queued|tracks queued",
            )
        except Exception as e:
            await ctx.send(e)
        

    @playlist.command(
        name="play",
        aliases=["pl"],
        description='Play the tracks from your playlist',
        usage='none',
        brief='none',
        help='```Syntax: playlist play```'
    )
    @commands.cooldown(1, 3, commands.BucketType.guild)
    @utils.premium_only()
    @commands.guild_only()
    async def playlist_play(self, ctx: Context) -> None:
        player: KyosPlayer = await self.get_player(ctx, connect=True)

        data = await self.playerlists.find_one({"user_id": ctx.author.id})
        if not data or not data.get("playlist"):
            return await send_error(ctx, "Your **playlist** is empty or doesn't exist.")

        playlist_tracks = data["playlist"]

        player.queue._queue.clear()
        await player.stop()

        async def fetch_track(data: dict):
            results = await player.node.get_tracks(data["uri"])
            return results[0] if results else None

        fetched_tracks = await asyncio.gather(*[fetch_track(t) for t in playlist_tracks])
        tracks = [track for track in fetched_tracks if track is not None]

        if not tracks:
            return await send_error(ctx, "Failed to load any tracks from your playlist.")

        for track in tracks:
            await player.insert(track)

        player.invoke_id = ctx.channel.id

        await send_music(ctx, f"Playing **your playlist** with `{len(tracks)}` tracks")

        if not player.is_playing:
            await player.next()

        if player.invoke_id != ctx.channel.id:
            await ctx.message.add_reaction('✅')



async def setup(bot):
    await bot.add_cog(music(bot))