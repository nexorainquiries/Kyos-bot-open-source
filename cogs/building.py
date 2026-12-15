import discord
from discord.ext import commands
from discord import app_commands
from helpers.context import Context
from _db_initiator import db
import time
import random
import kyos_core.utils as utils


class BuildingSystem(commands.Cog):
    CACHE_DURATION = 3600  # 1 hour

    def __init__(self, bot):
        self.bot = bot
        self.db2 = db['economy']
        self.cache = {}

    BUILDING_TYPES = {
        "house": {"price": 500, "max_health": 100, "minimum_amount": 500, "base": 300, "exponent": 1.3, "multiplier": 10},
        "hotel": {"price": 2000, "max_health": 250, "minimum_amount": 1000, "base": 1500, "exponent": 1.5, "multiplier": 15},
        "skyscraper": {"price": 10000, "max_health": 1000, "minimum_amount": 3000, "base": 5000, "exponent": 1.7, "multiplier": 25},
    }

    def get_upgrade_cost(self, b_type: str, level: int) -> int:
        b = self.BUILDING_TYPES[b_type]
        return int(b["base"] * ((level ** b["exponent"]) + level * b["multiplier"]))

    async def get_data(self, user_id):
        now = time.time()

        if user_id in self.cache:
            data, expiry = self.cache[user_id]
            if expiry > now:
                return data
            else:
                del self.cache[user_id]

        # Fetch or create user record
        user = await self.db2.find_one({"user_id": user_id})
        if not user:
            user = {
                "user_id": user_id,
                "username": self.bot.get_user(user_id).name,
                "buildings": [],
                "bank_balance": 0,
                "balance": 1,
                "hidden": False
            }
            await self.db2.insert_one(user)

        # Ensure essential fields
        updates = {}
        for field, default in [("bank_balance", 0), ("buildings", []), ("balance", 1), ("hidden", False)]:
            if field not in user:
                updates[field] = default
        if updates:
            await self.db2.update_one({"user_id": user_id}, {"$set": updates})
            user.update(updates)

        # Migrate existing buildings to include shields
        changed = False
        for b in user.get("buildings", []):
            if "shields" not in b:
                b["shields"] = 3
                changed = True
        if changed:
            await self.db2.update_one({"user_id": user_id}, {"$set": {"buildings": user["buildings"]}})

        self.cache[user_id] = (user, now + self.CACHE_DURATION)
        return user

    async def update_data_cache(self, user_id: str, new_data: dict):
        await self.db2.replace_one({"user_id": user_id}, new_data, upsert=True)
        self.cache[user_id] = (new_data, time.time() + self.CACHE_DURATION)

    def embed_buildings(self, buildings, coins):
        embed = discord.Embed(title="🏘 Your Buildings", color=discord.Color.blue())
        embed.set_footer(text=f"Coins: {coins:,}")
        if not buildings:
            embed.description = "You have no buildings. Use `/build new` to start!"
        else:
            for i, b in enumerate(buildings, 1):
                b_type = b['type']
                max_hp = self.BUILDING_TYPES[b_type]['max_health']
                shields = b.get('shields', 0)
                shield_display = '<:health_shield:1376697536017989683>' * shields
                embed.add_field(
                    name=f"{i}. {b_type.title()}",
                    value=(f"Lvl: **{b['level']}** | HP: **{b['health']}/{max_hp}** | Shields: {shield_display}"),
                    inline=True
                )
        return embed

    @commands.hybrid_group(name="property", aliases=['build', 'estate', 'building'], brief='subcommand', with_app_command=True, invoke_without_command=True, help='```Syntax: property (subcommand)```')
    async def property(self, ctx: commands.Context):
        await ctx.send(
            "Use `/build new` to create a building, `/build view` to upgrade, `/build earn` to earn coins, or `/build attack` to challenge others.",
            ephemeral=True
        )

    @property.command(name='sync', description='Sync your cash to cache', usage='none', brief='none', help='```Syntax: property sync```')
    @commands.cooldown(2, 30, commands.BucketType.user)
    async def sync(self, ctx: Context):
        msg = await ctx.send(embed=discord.Embed(description=f"<a:1221900467135582331:1375608335415640245> {ctx.author.mention}: Syncing your data to cache...", color=discord.Color.dark_gray()))
        
        if ctx.author.id not in self.cache:
            await msg.edit(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: No **data** found in cache", color=discord.Color.dark_gray()))
            return
        db = await self.db2.find_one({"user_id": ctx.author.id})
        data = await self.get_data(ctx.author.id)
        if data['bank_balance'] != db['bank_balance']:
            data['bank_balance'] = db['bank_balance']
            await self.update_data_cache(ctx.author.id, data)
            await msg.edit(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Data **synced** to cache successfully", color=discord.Color.dark_gray()))
        else:
            await msg.edit(embed=discord.Embed(description=f"<:check:1340315223055269909> {ctx.author.mention}: Data **already synced** to cache", color=discord.Color.dark_gray()))
            
    @property.command(name="new", description="Create a new building", aliases=['create', 'add'], brief='building', help='```Syntax: ,building new (building)\nExample: ,building new house```')
    async def new(self, ctx: Context, building_type: str):
        if building_type not in self.BUILDING_TYPES:
            await ctx.send(
                f"❌ Invalid building type! Available: {', '.join(self.BUILDING_TYPES.keys())}",
                ephemeral=True
            )
            return
        user_id = ctx.author.id
        data = await self.get_data(user_id)
        cost = self.BUILDING_TYPES[building_type]["price"]
        print(data)
        if data["bank_balance"] < cost:
            await ctx.send(
                f"❌ You need **{cost:,}** coins to build a **{building_type}**, but you only have **{data['bank_balance']:,}**.",
                ephemeral=True
            )
            return
        
        data['bank_balance'] -= cost
        new_build = {
            'type': building_type,
            'level': 1,
            'health': self.BUILDING_TYPES[building_type]['max_health'],
            'shields': 3
        }
        data['buildings'].append(new_build)
        await self.update_data_cache(user_id, data)
        await ctx.send(f"✅ Built a **{building_type}** with 3 shields!", ephemeral=True)

    @property.command(name="view", description="View and upgrade your buildings", aliases=['upgrade', 'list', 'ls'], help='```Syntax: ,building view\nExample: ,building view```')
    async def view(self, ctx: Context):
        user_id = ctx.author.id
        data = await self.get_data(user_id)

        if not data["buildings"]:
            await ctx.send(
                "You have no buildings to upgrade. Use `/build new` to create one.",
                ephemeral=True
            )
            return

        coins = data.get("bank_balance", 0)

        class UpgradeDropdown(discord.ui.Select):
            def __init__(self, buildings, user_coins, cog):
                self.user_coins = user_coins
                self.buildings = buildings
                self.cog = cog

                options = []
                for i, b in enumerate(buildings):
                    cost = cog.get_upgrade_cost(b["type"], b["level"])
                    options.append(discord.SelectOption(
                        label=f"{i+1}. {b['type'].title()} (Lvl {b['level']}) - Upgrade: {cost:,} coins",
                        value=str(i)
                    ))

                super().__init__(placeholder="Select a building to upgrade", options=options)

            async def callback(self, interaction: discord.Interaction):
                idx = int(self.values[0])
                building = self.buildings[idx]
                cost = self.cog.get_upgrade_cost(building["type"], building["level"])

                if self.user_coins < cost:
                    await interaction.response.send_message(
                        f"❌ You need {cost:,} coins to upgrade **{building['type'].title()}**, but you only have {self.user_coins:,}.",
                        ephemeral=True
                    )
                    return

                self.user_coins -= cost
                building["level"] += 1
                building["health"] = BuildingSystem.BUILDING_TYPES[building["type"]]["max_health"]
                if building['shields'] == 0:
                    building['shields'] += 3
                data["bank_balance"] = self.user_coins
                data["buildings"][idx] = building
                await self.cog.update_data_cache(user_id, data)

                interaction.client.dispatch("buildings_update", user_id, building)

                await interaction.response.edit_message(
                    content=f"🔧 Upgraded **{building['type'].title()}** to level `{building['level']}`! Remaining balance: **{self.user_coins:,}**",
                    view=None,
                    embed=None
                )

        view_obj = discord.ui.View()
        dropdown = UpgradeDropdown(data["buildings"], coins, self)
        view_obj.add_item(dropdown)

        embed = self.embed_buildings(data["buildings"], coins)
        await ctx.send(embed=embed, view=view_obj, ephemeral=True)

    @property.command(name="earn", description="Earn coins by rolling a dice", aliases=['roll', 'dice'], help='```Syntax: ,building earn\nExample: ,building earn```')
    async def earn(self, ctx: Context):
        user_id = ctx.author.id
        data = await self.get_data(user_id)

        dice_roll = random.randint(1, 6)
        earned = dice_roll * 100
        data["bank_balance"] += earned

        await self.update_data_cache(user_id, data)

        await ctx.send(
            f"🎲 You rolled a **{dice_roll}** and earned **{earned} coins**! You now have **{data['bank_balance']:,}** coins.",
            ephemeral=True
        )

    @property.command(name="attack", description="Attack another user's building", aliases=['raid', 'battle'], help='```Syntax: ,building attack (user) (index)\nExample: ,building attack @user 1```')
    @app_commands.describe(target="User to attack", index="Building number to attack")
    @commands.cooldown(1, 60, commands.BucketType.user)
    async def attack(self, ctx: Context, target: discord.Member, index: int):
        attacker_id = ctx.author.id
        if target.bot:
            await utils.send_error(ctx, "You can't attack bots!")
            return
        if target.id == attacker_id:
            await utils.send_error(ctx, "You can't attack your own buildings.")
            return

        attacker = await self.get_data(attacker_id)
        defender = await self.get_data(target.id)

        idx = index - 1
        if idx < 0 or idx >= len(defender['buildings']):
            await utils.send_error(ctx, f"Invalid building index for {target.display_name}.")
            return
        msg = await ctx.send(embed = discord.Embed(
            description=f"<a:kyos_loading:1221900467135582331> {ctx.author.mention}: Striking **{target.name}**'s building...", 
            colour=discord.Color.dark_gray()
        ))
        
        building = defender['buildings'][idx]
        b_type = building['type']
        max_hp = self.BUILDING_TYPES[b_type]['max_health']

        if building['shields'] > 0:
            building['shields'] -= 1
            await msg.edit(embed = discord.Embed(color=discord.Color.dark_gray(), description=f"🛡️ {ctx.author.mention}: You struck **{target.display_name}**'s {b_type.title()} but ***broke a shield!*** Building now has {building['shields']} shields remaining...")
            )
        else:
            damage = int(max_hp * 0.25)
            building['health'] = max(building['health'] - damage, 0)
            if building['health'] > 0:
                await ctx.send(embed = discord.Embed(color=discord.Color.dark_gray(), description=
                    f"⚔️ {ctx.author.mention}: You dealt **{damage}** damage to **{target.display_name}**'s {b_type}! Remaining HP: {building['health']}/{max_hp}"
                ))
            else:
                defender['buildings'].pop(idx)
                await ctx.send(embed = discord.Embed(color=discord.Color.dark_gray(), description=
                    f"💥 {ctx.author.mention}: You destroyed **{target.display_name}**'s {b_type.title()}! Congrats on your victory!"
                ))

        await self.update_data_cache(target.id, defender)

    @commands.Cog.listener()
    async def on_buildings_update(self, user_id: str, building: dict):
        data = await self.get_data(user_id)
        for idx, b in enumerate(data['buildings']):
            if b['type'] == building['type'] and b['level'] == building['level'] - 1:
                data['buildings'][idx] = building
                await self.update_data_cache(user_id, data)
                break


async def setup(bot):
    await bot.add_cog(BuildingSystem(bot))
