import json
import typing
from helpers.context import Context
import discord, datetime, asyncio, time, string, random, os
from discord.ext import commands, tasks
from colorama import Fore as f
from humanfriendly import format_timespan
from typing import Literal
from discord.ext.commands import Flag, Range
import kyos_core.utils as utils
from helpers.antinuke.flags import Status
from discord import app_commands
import copy 
from helpers import ctxpaginator as Paginator
from helpers.kyos import Kyos
from helpers.kyos import db
import kyos_core.confirm as cop_is_gae
checkmoji = "<:check:1340315223055269909>"
xmoji = "<:kyos_denied:1242605543114408027>"
today = datetime.date.today()
from helpers.antinuke.limiter import ratelimiter
d2 = today.strftime("%B %d, %Y") 
developers = [954588920203595796, 1230715330733805609, 1213192205758504970]
jail_cache = bot.jail_cache
jail_role_cache = bot.jail_role_cache

async def do_jail(guild: discord.Guild, member: discord.Member):
    try:
        jail_info = jail_cache.get(guild.id)
        # if not jail_info:
        #     print('no jail info')
        #     return
        print(jail_info)
        jail_role = guild.get_role(jail_info['role'])
        if not jail_role:
            return
        if guild.id not in jail_role_cache:
            jail_role_cache[guild.id] = {}

        if jail_info.get("toggle") == 'on':
            assignable_roles = [role for role in member.roles if role.is_assignable()]
            jail_role_cache[guild.id][member.id] = assignable_roles

            

            try:
                return await member.edit(roles=[jail_role], reason="jailed (roles stripped)")
            except Exception as e:
                return
        jail_role = guild.get_role(jail_info['role'])
        return await member.edit(roles=[jail_role + member.roles], reason="jailed")
    except Exception as e:
        print(e)
        return