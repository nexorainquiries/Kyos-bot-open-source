import pymongo
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from dotenv import load_dotenv
import os
import discord
from _db_initiator import *
load_dotenv()

collection = db["guilds"]
temp_vc = db["temp_vc"]

async def confess_blacklist(guildid):
    guild_db = collection.find_one({"guild_id": guildid})
    
    if not guild_db:
        return []
    elif guild_db:
        try:
            return guild_db.get("confess_blacklist", [])
        except Exception as e:
            return print("=== Weird ass function exception" + e)
        
async def tempvc_blacklist(guildid):
    guild_db = collection.find_one({"guild_id": guildid})
    
    if not guild_db:
        return []
    elif guild_db:
        try:
            return guild_db.get("tempvc_blacklist", [])
        except Exception as e:
            return print("=== Weird ass function exception" + e)

async def snipe_whitelist(guildid):
    gid = collection.find_one({"guild_id": guildid})
    if not gid:
        return []
    else:
        arr = gid["snipe_wl"]
        return arr
    
async def server_event(guildid):
    guild_db = collection.find_one({"guild_id": guildid})
    if not guild_db:
        return None
    else:
        log_chan = guild_db.get("server", None)
        if not log_chan:
            return None
        else:
            return log_chan
        
async def member_events(guildid):
    guild_db = collection.find_one({"guild_id": guildid})
    if not guild_db:
        return None
    else:
        log_chan = guild_db.get("member", None)
        if not log_chan:
            return None
        else:
            return log_chan
    
async def mod_log_chan(guildid):
    guild_db = collection.find_one({"guild_id": guildid})
    
    if not guild_db:
        return None
    elif guild_db:
        try:
            return guild_db.get("mod", None)
        except Exception as e:
            return print("== Weird function error" + e)

async def log_mod_event(embed: discord.Embed, guild: discord.Guild):
    if mod_log_chan(guild.id) is not None:
        try:
            logchan = guild.get_channel(mod_log_chan(guild.id))
            await logchan.send(embed=embed)
        except:
            pass;return

async def logging_chan(guildid):
    guild_db = collection.find_one({"guild_id": guildid})
    if not guild_db:
        return None
    else:
        log_chan = guild_db.get("log_channel_id", None)
        if not log_chan:
            return None
        else:
            return log_chan

    
async def snipe_check(guildid):
    gid = collection.find_one({"guild_id": guildid})
    if not gid:
        return False
    else:
        snipe_db_check = gid.get("snipe", False)
        if not snipe_db_check:
            return False
        else:
            return snipe_db_check
