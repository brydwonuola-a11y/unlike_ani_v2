import time
import random
import discord
from discord.ext import commands
from core import config
from utils.embed_helpers import err, ok, embed

RAID_BOSSES = {
    "shadow_titan": {
        "name": "Shadow Titan", "emoji": "🌑",
        "hp": 5000, "str": 30, "end": 25, "agi": 15, "int": 10,
        "description": "An ancient colossus that slumbers in the deep dark.",
        "rewards": {"gold": 800, "xp": 500}
    },
    "fire_wyrm": {
        "name": "Fire Wyrm", "emoji": "🔥",
        "hp": 8000, "str": 40, "end": 30, "agi": 20, "int": 25,
        "description": "A serpentine beast wreathed in eternal flame.",
        "rewards": {"gold": 1200, "xp": 750}
    },
    "void_lich": {
        "name": "Void Lich", "emoji": "💜",
        "hp": 12000, "str": 20, "end": 35, "agi": 25, "int": 55,
        "description": "A sorcerer who traded mortality for unfathomable power.",
        "rewards": {"gold": 2000, "xp": 1200}
    },
}


class RaidsCog(commands.Cog, name="Raids"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    # ── !bosslist ─────────────────────────────────────────────
    @commands.command(name="bosslist", aliases=["bosses"])
    async def bosslist(self, ctx):
        """View available raid bosses."""
        e = discord.Embed(title="⚔️  Raid Bosses", color=config.COLOR_RED)
        for bid, b in RAID_BOSSES.items():
            e.add_field(
                name=f"{b['emoji']} **{b['name']}** · `{bid}`",
                value=(
                    f"*{b['description']}*\n"
                    f"❤️ HP: **{b['hp']:,}**  ⚔️ STR: **{b['str']}**  🔮 INT: **{b['int']}**\n"
                    f"💰 Reward: **{b['rewards']['gold']:,}g** · ✨ **{b['rewards']['xp']:,}** XP"
                ),
                inline=False
            )
        e.set_footer(text="!startraid <boss_id> [tier] to begin")
        await ctx.send(embed=e)

    # ── !raidlist ─────────────────────────────────────────────
    @commands.command(name="raidlist", aliases=["raids","openraids"])
    async def raidlist(self, ctx):
        """View open raids you can join."""
        open_raids = await self.db.get_open_raids()

        if not open_raids:
            boss_list = "\n".join(
                f"{b['emoji']} `{bid}` — {b['name']}"
                for bid, b in RAID_BOSSES.items()
            )
            e = discord.Embed(
                title="🛡️  Raids",
                description=(
                    "No raids open right now.\n\n"
                    "**Start one with** `!startraid <boss_id> [tier]`\n\n"
                    f"**Available bosses:**\n{boss_list}\n\n"
                    f"**Tiers:** skirmish · strike · siege · cataclysm"
                ),
                color=config.COLOR_BLUE
            )
            await ctx.send(embed=e); return

        e = discord.Embed(title="🛡️  Open Raids", color=config.COLOR_BLUE)
        for raid in open_raids:
            boss     = RAID_BOSSES.get(raid["boss_id"], {})
            boss_e   = boss.get("emoji","👹")
            hp_pct   = int(raid["boss_hp"] / raid["boss_max_hp"] * 100) if raid["boss_max_hp"] else 0
            tier_i   = config.RAID_TIERS.get(raid["tier"],{})
            members  = len(raid["participants"])
            hp_bar   = "█" * (hp_pct//10) + "░" * (10 - hp_pct//10)
            e.add_field(
                name=f"#{raid['id']} {boss_e} {boss.get('name','Unknown')} [{raid['tier'].title()}]",
                value=(
                    f"❤️ `{hp_bar}` {raid['boss_hp']:,}/{raid['boss_max_hp']:,} HP\n"
                    f"👥 Members: **{members}**/{tier_i.get('max','?')}\n"
                    f"`!joinraid {raid['id']}` to join"
                ),
                inline=True
            )
        await ctx.send(embed=e)

    # ── !startraid ────────────────────────────────────────────
    @commands.command(name="startraid", aliases=["raidstart"])
    async def startraid(self, ctx, boss_id: str = None, tier: str = "skirmish"):
        """Start a raid. Usage: !startraid shadow_titan skirmish"""
        if not boss_id:
            await ctx.send(embed=err(
                "Usage: `!startraid <boss_id> [tier]`\n"
                "Tiers: `skirmish` · `strike` · `siege` · `cataclysm`\n"
                "Boss IDs: `!bosslist`"
            )); return

        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        boss = RAID_BOSSES.get(boss_id.lower())
        if not boss:
            await ctx.send(embed=err(f"Boss `{boss_id}` not found. Check `!bosslist`")); return

        tier = tier.lower()
        if tier not in config.RAID_TIERS:
            await ctx.send(embed=err("Invalid tier. Choose: skirmish, strike, siege, cataclysm")); return

        ti      = config.RAID_TIERS[tier]
        boss_hp = int(boss["hp"] * ti["hp_mult"])
        raid_id = await self.db.create_raid(boss_id.lower(), str(ctx.author.id), boss_hp, tier)

        e = discord.Embed(
            title=f"🛡️  Raid Started — {boss['emoji']} {boss['name']}",
            description=(
                f"**Tier:** {tier.title()}  |  "
                f"**HP:** ❤️ {boss_hp:,}\n"
                f"**Members:** {ti['min']}–{ti['max']} players\n"
                f"**Drop Quality:** {ti['quality']}\n\n"
                f"📢 Tell others to join: `!joinraid {raid_id}`\n"
                f"⚔️ Launch when ready: `!launchraid {raid_id}`"
            ),
            color=config.COLOR_GOLD
        )
        e.set_footer(text=f"Raid #{raid_id} · Leader: {p['username']}")
        await ctx.send(embed=e)

    # ── !joinraid ─────────────────────────────────────────────
    @commands.command(name="joinraid", aliases=["rjoin"])
    async def joinraid(self, ctx, raid_id: int = None):
        """Join an open raid. Usage: !joinraid 1"""
        if not raid_id:
            await ctx.send(embed=err("Usage: `!joinraid <raid_id>` — see `!raidlist`")); return

        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        raid = await self.db.get_raid(raid_id)
        if not raid or raid["status"] != "open":
            await ctx.send(embed=err(f"Raid **#{raid_id}** not found or no longer open.")); return

        ti = config.RAID_TIERS.get(raid["tier"],{})
        if len(raid["participants"]) >= ti.get("max", 99):
            await ctx.send(embed=err("This raid is **full**!")); return

        joined = await self.db.join_raid(raid_id, str(ctx.author.id))
        if not joined:
            await ctx.send(embed=err("You're already in this raid!")); return

        boss = RAID_BOSSES.get(raid["boss_id"],{})
        new_raid = await self.db.get_raid(raid_id)
        await ctx.send(embed=ok(
            f"{boss.get('emoji','⚔️')} Joined the **{boss.get('name','?')}** raid!\n"
            f"👥 Members: **{len(new_raid['participants'])}** — "
            f"waiting for leader to launch."
        ))

    # ── !launchraid ───────────────────────────────────────────
    @commands.command(name="launchraid", aliases=["rlaunch","startfight"])
    async def launchraid(self, ctx, raid_id: int = None):
        """Launch the raid (leader only). Usage: !launchraid 1"""
        if not raid_id:
            await ctx.send(embed=err("Usage: `!launchraid <raid_id>`")); return

        raid = await self.db.get_raid(raid_id)
        if not raid or raid["status"] != "open":
            await ctx.send(embed=err(f"Raid **#{raid_id}** not found or not open.")); return

        if raid["leader_id"] != str(ctx.author.id):
            await ctx.send(embed=err("Only the **raid leader** can launch the raid.")); return

        ti = config.RAID_TIERS.get(raid["tier"],{})
        if len(raid["participants"]) < ti.get("min", 2):
            await ctx.send(embed=err(
                f"Not enough members! Need **{ti['min']}**, "
                f"have **{len(raid['participants'])}**."
            )); return

        boss = RAID_BOSSES.get(raid["boss_id"])
        if not boss:
            await ctx.send(embed=err("Boss data not found.")); return

        await self.db.update_raid(raid_id, status="active", started_at=time.time())

        total_dmg = 0
        log = [
            f"{'═'*34}",
            f"⚔️  **RAID LAUNCHED**",
            f"{boss['emoji']} **{boss['name']}** — ❤️ {raid['boss_hp']:,} HP",
            f"{'═'*34}", ""
        ]

        # Simulate each participant attacking
        for uid in raid["participants"]:
            pm = await self.db.get_player(uid)
            if not pm: continue
            raw = config.phys_damage(pm["str_stat"]) + config.magic_damage(pm["int_stat"])
            dmg = int(raw * random.uniform(0.8, 1.4))
            total_dmg += dmg
            await self.db.add_raid_damage(raid_id, uid, dmg)
            log.append(f"  ⚔️  **{pm['username']}** dealt **{dmg:,}** damage")

        remaining_hp = max(0, raid["boss_hp"] - total_dmg)
        boss_defeated = remaining_hp <= 0

        log.append("")
        log.append(f"💥 Total damage: **{total_dmg:,}**")

        if boss_defeated:
            log.append(f"\n{'═'*34}")
            log.append(f"🏆  **{boss['name']} DEFEATED!**")
            log.append(f"{'═'*34}")
            await self.db.update_raid(raid_id, status="completed", boss_hp=0)

            # Distribute rewards by damage %
            records    = await self.db.get_raid_damage(raid_id)
            base_gold  = boss["rewards"]["gold"]
            base_xp    = boss["rewards"]["xp"]
            log.append("\n**💰 Rewards:**")

            for rec in records:
                pct        = rec["damage_dealt"] / total_dmg if total_dmg else 0
                gold_share = int(base_gold * pct)
                xp_share   = int(base_xp   * pct)
                if gold_share <= 0 and xp_share <= 0: continue
                await self.db.add_gold(rec["user_id"], gold_share)
                await self.db.add_xp(rec["user_id"], xp_share)
                pm = await self.db.get_player(rec["user_id"])
                if pm:
                    log.append(
                        f"  💰 **{pm['username']}**: "
                        f"+{gold_share}g · +{xp_share} XP "
                        f"({int(pct*100)}% contribution)"
                    )
            color = config.COLOR_GOLD
        else:
            await self.db.update_raid(raid_id, boss_hp=remaining_hp, status="open")
            hp_bar = "█" * int(remaining_hp/raid["boss_max_hp"]*10) + "░" * (10 - int(remaining_hp/raid["boss_max_hp"]*10))
            log.append(f"\n{boss['emoji']} Boss still standing!")
            log.append(f"❤️ `{hp_bar}` {remaining_hp:,}/{raid['boss_max_hp']:,} HP")
            log.append(f"Use `!launchraid {raid_id}` again to continue!")
            color = config.COLOR_RED

        desc = "\n".join(log)
        if len(desc) > 3800:
            desc = desc[-3800:]

        e = discord.Embed(
            title=f"🛡️  Raid Report — {boss['name']}",
            description=desc,
            color=color
        )
        await ctx.send(embed=e)


async def setup(bot): await bot.add_cog(RaidsCog(bot))
