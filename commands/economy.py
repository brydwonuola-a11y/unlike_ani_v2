import discord
from discord.ext import commands
from core import config
from utils.embed_helpers import err, ok, embed
from modules.economy import shop_items, get_item, sell_price, apply_consumable
from core.config import inn_cost, max_hp, max_mp


class EconomyCog(commands.Cog, name="Economy"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    # ── !shop ─────────────────────────────────────────────────
    @commands.command(name="shop", aliases=["store","s"])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def shop(self, ctx):
        """Browse the item shop."""
        p = await self.db.get_player(str(ctx.author.id))
        gold_str = f"💰 Your gold: **{p['gold']:,}g**\n" if p else ""

        items = shop_items("general")
        if not items:
            await ctx.send(embed=err("Shop is empty right now.")); return

        e = discord.Embed(
            title="🏪  Item Shop",
            description=f"{gold_str}Buy with `!buy <item_id>`\n",
            color=config.COLOR_GOLD
        )
        for item in items[:9]:
            te = config.ITEM_TYPE_EMOJI.get(item.get("item_type","consumable"),"📦")
            re = config.RARITY_EMOJI.get(item.get("rarity","common"),"⬜")
            e.add_field(
                name=f"{te} {re} **{item['name']}** — {item.get('price',0)}g",
                value=f"*{item.get('description','')}*\n`{item['id']}`",
                inline=True
            )
        e.set_footer(text="⚔️ Unlike Ani  ·  !inventory to see what you have")
        await ctx.send(embed=e)

    # ── !buy ──────────────────────────────────────────────────
    @commands.command(name="buy")
    async def buy(self, ctx, *, item_id: str = None):
        """Buy an item. Usage: !buy health_potion"""
        if not item_id:
            await ctx.send(embed=err("Usage: `!buy <item_id>` — check `!shop`")); return

        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        item_id = item_id.lower().replace(" ","_")
        item    = get_item(item_id)

        if not item or item.get("shop") not in ("general","all"):
            await ctx.send(embed=err(f"Item `{item_id}` not found in the shop.")); return

        price = item.get("price", 0)
        if p["gold"] < price:
            await ctx.send(embed=err(f"Not enough gold! You have **{p['gold']}g**, need **{price}g**.")); return

        await self.db.add_gold(str(ctx.author.id), -price)
        await self.db.add_item(str(ctx.author.id), item_id, item.get("item_type","consumable"))

        te = config.ITEM_TYPE_EMOJI.get(item.get("item_type","consumable"),"📦")
        await ctx.send(embed=ok(
            f"{te} **{item['name']}** purchased for **{price}g**!\n"
            f"Remaining gold: **{p['gold'] - price:,}g**"
        ))

    # ── !sell ─────────────────────────────────────────────────
    @commands.command(name="sell")
    async def sell(self, ctx, *, item_id: str = None):
        """Sell an item. Usage: !sell rusty_sword"""
        if not item_id:
            await ctx.send(embed=err("Usage: `!sell <item_id>`")); return

        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        item_id = item_id.lower().replace(" ","_")
        removed = await self.db.remove_item(str(ctx.author.id), item_id)
        if not removed:
            await ctx.send(embed=err(f"You don't have `{item_id}` in your inventory.")); return

        gold  = sell_price(item_id)
        item  = get_item(item_id)
        name  = item["name"] if item else item_id.replace("_"," ").title()
        await self.db.add_gold(str(ctx.author.id), gold)
        await ctx.send(embed=ok(f"Sold **{name}** for **{gold}g**."))

    # ── !inventory ────────────────────────────────────────────
    @commands.command(name="inventory", aliases=["inv","bag","items"])
    async def inventory(self, ctx):
        """View your inventory."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        inv_rows = await self.db.get_inventory(str(ctx.author.id))

        e = discord.Embed(
            title=f"🎒  {p['username']}'s Inventory",
            color=config.COLOR_GOLD
        )

        if not inv_rows:
            e.description = "Your bag is empty!\nFight monsters to collect loot. 🗡️"
            await ctx.send(embed=e); return

        from modules.economy import all_items
        all_i = all_items()

        # Group by type
        groups = {"weapon":[], "armor":[], "consumable":[], "material":[], "other":[]}
        for row in inv_rows:
            t = row["item_type"] if row["item_type"] in groups else "other"
            groups[t].append(row)

        type_emojis = {"weapon":"⚔️","armor":"🛡️","consumable":"🧪","material":"🪨","other":"📦"}
        for gtype, rows in groups.items():
            if not rows: continue
            lines = []
            for row in rows:
                idata = all_i.get(row["item_id"])
                name  = idata["name"] if idata else row["item_id"].replace("_"," ").title()
                enh   = f" **+{row['enhancement']}**" if row["enhancement"] else ""
                eq    = " *(equipped)*" if row["equipped"] else ""
                lines.append(f"▸ {name}{enh}{eq} ×{row['quantity']}")
            e.add_field(
                name=f"{type_emojis[gtype]} {gtype.title()}",
                value="\n".join(lines),
                inline=False
            )

        e.set_footer(text="!sell <id> · !use <id> for consumables · !buy to get more")
        await ctx.send(embed=e)

    # ── !use ──────────────────────────────────────────────────
    @commands.command(name="use")
    async def use_item(self, ctx, *, item_id: str = None):
        """Use a consumable. Usage: !use health_potion"""
        if not item_id:
            await ctx.send(embed=err("Usage: `!use <item_id>`")); return

        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        item_id = item_id.lower().replace(" ","_")
        has     = await self.db.has_item(str(ctx.author.id), item_id)
        if not has:
            await ctx.send(embed=err(f"You don't have `{item_id}`.")); return

        updated, msg = apply_consumable(p, item_id)
        if "Not a consumable" in msg:
            await ctx.send(embed=err(msg)); return

        await self.db.update_player(str(ctx.author.id),
            current_hp=updated["current_hp"],
            current_mp=updated["current_mp"]
        )
        await self.db.remove_item(str(ctx.author.id), item_id, 1)
        await ctx.send(embed=ok(f"🧪 {msg}"))

    # ── !inn ──────────────────────────────────────────────────
    @commands.command(name="inn", aliases=["heal","fullheal"])
    async def inn(self, ctx):
        """Rest at the Inn to fully restore HP and MP (costs gold)."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        mhp  = max_hp(p["hp_stat"])
        mmp  = max_mp(p["int_stat"])
        cost = inn_cost(p["level"])

        if p["current_hp"] >= mhp and p["current_mp"] >= mmp:
            await ctx.send(embed=ok("You're already at full HP and MP! 💪")); return

        if p["gold"] < cost:
            await ctx.send(embed=err(
                f"The inn costs **{cost}g** but you only have **{p['gold']}g**.\n"
                f"Use `!rest` to recover slowly for free."
            )); return

        await self.db.add_gold(str(ctx.author.id), -cost)
        await self.db.update_player(str(ctx.author.id),
            current_hp=mhp, current_mp=mmp, is_downed=0
        )
        await ctx.send(embed=ok(
            f"🏨 Rested at the Inn for **{cost}g**.\n"
            f"❤️ HP: **{mhp}/{mhp}**  🔮 MP: **{mmp}/{mmp}**"
        ))


async def setup(bot): await bot.add_cog(EconomyCog(bot))
