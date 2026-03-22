import discord
import json
import os
import time
from discord.ext import commands
from core import config
from utils.embed_helpers import err, ok, combat_embed, zone_embed, encounter_header
from utils.randomizer import roll_encounter, roll_drop, roll_skill_drop
from modules.combat import Combatant, run_combat
from modules.progression import get_max_hp, get_max_mp


def load_zone(zone_id: int) -> dict | None:
    path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets", "zones", f"zone_{zone_id}.json"
    )
    try:
        with open(path) as f: return json.load(f)
    except FileNotFoundError:
        return None


def build_enemy_combatant(data: dict) -> Combatant:
    hp = data.get("hp", 50)
    return Combatant(
        name=data["name"],
        stats={
            "str_stat":   data.get("str",  5),
            "end_stat":   data.get("end",  5),
            "agi_stat":   data.get("agi",  5),
            "hp_stat":    5,
            "luck_stat":  data.get("luck", 2),
            "int_stat":   data.get("int",  3),
            "vit_stat":   3,
            "max_hp":     hp,
            "current_hp": hp,
            "max_mp":     data.get("mp", 20),
            "current_mp": data.get("mp", 20),
            "weapon_bonus": data.get("weapon_bonus", 0),
        },
        is_player=False
    )


class ExploreCog(commands.Cog, name="Explore"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    async def _get_active_player(self, ctx) -> dict | None:
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("You don't have a character yet. Use `!start`!"))
            return None

        if p.get("is_downed"):
            elapsed   = time.time() - p["death_time"]
            remaining = config.FREE_REVIVE_SECS - elapsed
            if remaining > 0:
                m, s = int(remaining // 60), int(remaining % 60)
                await ctx.send(embed=err(
                    f"💀 You are **downed** and cannot fight!\n\n"
                    f"Options:\n"
                    f"• `!revive` — Pay **{config.revive_cost(p['level'])}g** to recover now\n"
                    f"• `!rest` — Free recovery in **{m}m {s}s**"
                ))
                return None
            # Auto-recover
            mhp = get_max_hp(p)
            await self.db.update_player(str(ctx.author.id), is_downed=0, current_hp=mhp)
            p["is_downed"]  = 0
            p["current_hp"] = mhp

        return p

    # ── !zoneinfo ─────────────────────────────────────────────
    @commands.command(name="zoneinfo", aliases=["zone","zi"])
    async def zoneinfo(self, ctx, zone_id: int = None):
        """View zone details. Usage: !zoneinfo [number]"""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return
        zid  = zone_id or p["zone"]
        data = load_zone(zid)
        if not data:
            await ctx.send(embed=err(f"Zone {zid} doesn't exist.")); return
        await ctx.send(embed=zone_embed(data, p["level"]))

    # ── !explore / !fight ─────────────────────────────────────
    @commands.command(name="explore", aliases=["fight","battle","e","f"])
    @commands.cooldown(1, config.CD_EXPLORE, commands.BucketType.user)
    async def explore(self, ctx):
        """Fight a random monster in your current zone."""
        p = await self._get_active_player(ctx)
        if not p: return

        zone_data = load_zone(p["zone"])
        if not zone_data:
            await ctx.send(embed=err("Zone data missing. Contact an admin.")); return

        monster = roll_encounter(p["zone"])
        if not monster:
            e = discord.Embed(
                title=f"{config.ZONE_EMOJI.get(p['zone'],'🗺️')} {zone_data['name']}",
                description="👁️  You wandered through the zone but found nothing...\n*Try again!*",
                color=config.COLOR_BLUE
            )
            await ctx.send(embed=e)
            return

        await self._run_fight(ctx, p, monster, zone_data, is_boss=False)

    # ── !boss ─────────────────────────────────────────────────
    @commands.command(name="boss")
    @commands.cooldown(1, 60, commands.BucketType.user)
    async def boss(self, ctx):
        """Challenge the zone boss."""
        p = await self._get_active_player(ctx)
        if not p: return

        zone_data = load_zone(p["zone"])
        if not zone_data:
            await ctx.send(embed=err("Zone data missing.")); return

        boss_data = zone_data.get("boss")
        if not boss_data:
            await ctx.send(embed=err("This zone has no boss.")); return

        # Level check
        if p["level"] < zone_data.get("level_min", 1):
            await ctx.send(embed=err(
                f"⚠️ You need to be at least **level {zone_data['level_min']}** "
                f"to challenge this boss.\nYour level: **{p['level']}**"
            )); return

        # Respawn timer
        available, remaining = await self.db.is_boss_available(p["zone"])
        if not available:
            m, s = int(remaining // 60), int(remaining % 60)
            boss_e = config.get_monster_emoji(boss_data["name"])
            await ctx.send(embed=err(
                f"{boss_e} **{boss_data['name']}** is recovering!\n"
                f"⏳ Returns in **{m}m {s}s**."
            )); return

        await self._run_fight(ctx, p, boss_data, zone_data, is_boss=True)

    # ── !advance ──────────────────────────────────────────────
    @commands.command(name="advance", aliases=["nextzone","next"])
    async def advance(self, ctx):
        """Move to the next zone when you're strong enough."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        next_zone = p["zone"] + 1
        next_data = load_zone(next_zone)
        if not next_data:
            await ctx.send(embed=err(
                "🌀 You've cleared all available zones!\n"
                "The **Void Rift** awaits — coming soon."
            )); return

        min_lvl = next_data.get("level_min", 1)
        if p["level"] < min_lvl:
            await ctx.send(embed=err(
                f"❌ Zone {next_zone} requires **level {min_lvl}**.\n"
                f"Your level: **{p['level']}** — keep fighting!"
            )); return

        await self.db.update_player(str(ctx.author.id), zone=next_zone)
        zone_e = config.ZONE_EMOJI.get(next_zone, "🗺️")
        await ctx.send(embed=ok(
            f"{zone_e} You advance to **Zone {next_zone} — {next_data['name']}**!\n\n"
            f"*{next_data.get('description', '')}*"
        ))

    # ── Core fight runner ─────────────────────────────────────
    async def _run_fight(self, ctx, player: dict, enemy_data: dict,
                          zone_data: dict, is_boss: bool):
        equipped  = await self.db.get_equipped_skills(str(ctx.author.id))
        skill_ids = [s["skill_id"] for s in equipped]

        fighter = Combatant(
            name=player["username"],
            stats={
                **player,
                "max_hp": get_max_hp(player),
                "max_mp": get_max_mp(player),
            },
            skills=skill_ids,
            is_player=True
        )
        enemy = build_enemy_combatant(enemy_data)

        # Header block prepended
        header = encounter_header(zone_data, enemy_data, is_boss)
        result = run_combat(fighter, enemy)
        full_log = [header, ""] + result["log"]

        color  = config.COLOR_GREEN if result["winner"] == "player" else config.COLOR_RED
        title  = (
            f"🏆 Victory — {enemy_data['name']}" if result["winner"] == "player"
            else f"💀 Defeated by {enemy_data['name']}"
        )

        e = combat_embed(full_log, title, color)
        reward_lines = []

        if result["winner"] == "player":
            xp_gain   = config.monster_xp(player["zone"], is_boss)
            gold_gain = config.monster_gold(player["zone"], is_boss)

            lv = await self.db.add_xp(str(ctx.author.id), xp_gain)
            await self.db.add_gold(str(ctx.author.id), gold_gain)
            await self.db.update_player(str(ctx.author.id),
                current_hp=max(1, result["player_hp_remaining"]),
                current_mp=result["player_mp_remaining"],
                kills=player.get("kills", 0) + 1,
                bosses_killed=player.get("bosses_killed", 0) + (1 if is_boss else 0)
            )

            reward_lines.append(f"✨ +**{xp_gain}** XP   💰 +**{gold_gain}**g")

            # Item drop
            drop = roll_drop(player["zone"], player["luck_stat"], is_boss)
            if drop:
                await self.db.add_item(str(ctx.author.id), drop, "weapon")
                display = drop.replace("_", " ").title()
                reward_lines.append(f"📦 Item dropped: **{display}**!")

            # Skill drop (boss only)
            skill_drop = roll_skill_drop(is_boss, player["luck_stat"])
            if skill_drop:
                added = await self.db.add_skill(str(ctx.author.id), skill_drop)
                if added:
                    display = skill_drop.replace("_", " ").title()
                    reward_lines.append(f"✨ **New Skill Learned:** {display}!")

            if is_boss:
                await self.db.set_boss_killed(player["zone"], config.ZONE_BOSS_RESPAWN)
                reward_lines.append("⏳ Boss will respawn in **1 hour**.")

            # Achievement: first kill
            await self.db.unlock_achievement(str(ctx.author.id), "first_kill")

            if lv["leveled_up"]:
                sp = lv["sp_gained"]
                reward_lines.append(
                    f"\n🎉 **LEVEL UP!** {lv['old_level']} → **{lv['new_level']}**\n"
                    f"🎯 +{sp} stat point(s) — use `!allocate`"
                )
        else:
            # Death
            penalty = min(
                config.DEATH_GOLD_PENALTY_CAP,
                int(player["gold"] * config.DEATH_GOLD_PENALTY_PCT)
            )
            await self.db.add_gold(str(ctx.author.id), -penalty)
            await self.db.update_player(str(ctx.author.id),
                current_hp=0,
                is_downed=1,
                death_time=time.time(),
                deaths=player.get("deaths", 0) + 1
            )
            cost = config.revive_cost(player["level"])
            reward_lines.append(
                f"💸 Lost **{penalty}g**\n\n"
                f"• `!revive` — Recover now for **{cost}g**\n"
                f"• `!rest` — Free recovery in **10 min**"
            )

        if reward_lines:
            e.add_field(
                name="📋 Results",
                value="\n".join(reward_lines),
                inline=False
            )

        await ctx.send(embed=e)


async def setup(bot): await bot.add_cog(ExploreCog(bot))
