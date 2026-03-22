import json
import os
import discord
from discord.ext import commands
from core import config
from utils.embed_helpers import err, ok, skills_embed, embed
from utils.validators import slot as parse_slot


def load_all_skills() -> dict:
    base = os.path.dirname(os.path.dirname(__file__))
    result = {}
    for fname in ["active_skills.json", "passive_skills.json"]:
        path = os.path.join(base, "assets", "skills", fname)
        try:
            with open(path) as f: result.update(json.load(f))
        except FileNotFoundError: pass
    return result

_SKILLS_CACHE = None

def all_skills() -> dict:
    global _SKILLS_CACHE
    if not _SKILLS_CACHE:
        _SKILLS_CACHE = load_all_skills()
    return _SKILLS_CACHE


class SkillsCog(commands.Cog, name="Skills"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    # ── !skills ───────────────────────────────────────────────
    @commands.command(name="skills", aliases=["myskills","sk"])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def skills(self, ctx):
        """View your skill loadout."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return
        ps = await self.db.get_player_skills(str(ctx.author.id))
        await ctx.send(embed=skills_embed(ps, all_skills()))

    # ── !equip ────────────────────────────────────────────────
    @commands.command(name="equip", aliases=["equipskill"])
    async def equip(self, ctx, skill_name: str = None, slot_str: str = None):
        """Equip a skill to slot 1–3. Usage: !equip fireball 2"""
        if not skill_name or not slot_str:
            await ctx.send(embed=err("Usage: `!equip <skill_name> <1-3>`")); return

        slot_num = parse_slot(slot_str)
        if not slot_num:
            await ctx.send(embed=err("Slot must be **1**, **2**, or **3**.")); return

        # Find skill by name or ID
        skill_id = None
        for sid, sd in all_skills().items():
            if sd["name"].lower() == skill_name.lower() or sid.lower() == skill_name.lower():
                skill_id = sid
                break

        if not skill_id:
            await ctx.send(embed=err(f"Skill `{skill_name}` not found.\nCheck `!skills` to see yours.")); return

        success = await self.db.equip_skill(str(ctx.author.id), skill_id, slot_num)
        if not success:
            await ctx.send(embed=err(f"You don't own **{skill_name}**.\nBuy it with `!skillshop`.")); return

        sd = all_skills()[skill_id]
        re = config.RARITY_EMOJI.get(sd.get("rarity","common"),"⬜")
        await ctx.send(embed=ok(f"{re} **{sd['name']}** equipped to slot **{slot_num}**!"))

    # ── !unequip ──────────────────────────────────────────────
    @commands.command(name="unequip")
    async def unequip(self, ctx, slot_str: str = None):
        """Unequip skill from a slot. Usage: !unequip 2"""
        if not slot_str:
            await ctx.send(embed=err("Usage: `!unequip <1-3>`")); return
        slot_num = parse_slot(slot_str)
        if not slot_num:
            await ctx.send(embed=err("Slot must be 1, 2, or 3.")); return
        await self.db.unequip_slot(str(ctx.author.id), slot_num)
        await ctx.send(embed=ok(f"Slot **{slot_num}** cleared."))

    # ── !skillshop ────────────────────────────────────────────
    @commands.command(name="skillshop", aliases=["sskill","ss"])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def skillshop(self, ctx):
        """Browse purchasable skills."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        buyable = {
            k: v for k, v in all_skills().items()
            if v.get("rarity") in ("common","uncommon") and v.get("price")
        }

        e = discord.Embed(
            title="✨  Skill Shop",
            description=f"💰 Your gold: **{p['gold']:,}g**\nBuy with `!buyskill <name>`\n",
            color=config.COLOR_PURPLE
        )

        for sid, sd in buyable.items():
            re  = config.RARITY_EMOJI.get(sd.get("rarity","common"),"⬜")
            te  = config.COMBAT_EMOJI.get(sd.get("type","physical"),"⚔️")
            mp  = sd.get("mp_cost", 0)
            e.add_field(
                name=f"{te} {re} **{sd['name']}** — {sd['price']}g",
                value=(
                    f"*{sd['description']}*\n"
                    f"🔮 MP: **{mp}**  📌 ID: `{sid}`"
                ),
                inline=True
            )
        e.set_footer(text="⚔️ Unlike Ani  ·  Rare+ skills drop from bosses")
        await ctx.send(embed=e)

    # ── !buyskill ─────────────────────────────────────────────
    @commands.command(name="buyskill", aliases=["bskill"])
    async def buyskill(self, ctx, *, skill_name: str = None):
        """Purchase a skill. Usage: !buyskill Fireball"""
        if not skill_name:
            await ctx.send(embed=err("Usage: `!buyskill <skill_name>`")); return

        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        skill_id = None
        for sid, sd in all_skills().items():
            if sd["name"].lower() == skill_name.lower() or sid.lower() == skill_name.lower():
                skill_id = sid
                break

        if not skill_id:
            await ctx.send(embed=err(f"Skill `{skill_name}` not found. Check `!skillshop`.")); return

        sd = all_skills()[skill_id]

        if not sd.get("price"):
            await ctx.send(embed=err("That skill must be **earned or dropped** — it's not in the shop.")); return

        if sd.get("rarity") not in ("common","uncommon"):
            await ctx.send(embed=err("Only **Common** and **Uncommon** skills are sold here.\nRare+ skills drop from bosses.")); return

        price = sd["price"]
        if p["gold"] < price:
            await ctx.send(embed=err(f"Not enough gold! You have **{p['gold']}g**, need **{price}g**.")); return

        # Already owned?
        owned = await self.db.get_player_skills(str(ctx.author.id))
        if any(s["skill_id"] == skill_id for s in owned):
            await ctx.send(embed=err("You already own this skill!")); return

        await self.db.add_gold(str(ctx.author.id), -price)
        await self.db.add_skill(str(ctx.author.id), skill_id)

        re = config.RARITY_EMOJI.get(sd.get("rarity","common"),"⬜")
        await ctx.send(embed=ok(
            f"{re} **{sd['name']}** purchased for **{price}g**!\n"
            f"Equip it: `!equip {sd['name'].lower().replace(' ','_')} <slot>`"
        ))


async def setup(bot): await bot.add_cog(SkillsCog(bot))
