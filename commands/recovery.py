import time
import discord
from discord.ext import commands
from core import config
from utils.embed_helpers import err, ok, embed
from core.config import max_hp, max_mp, revive_cost, FREE_REVIVE_SECS


class RecoveryCog(commands.Cog, name="Recovery"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    # ── !status ───────────────────────────────────────────────
    @commands.command(name="status", aliases=["hp","mp","health"])
    async def status(self, ctx):
        """Check your current HP, MP, and combat status."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        mhp = max_hp(p["hp_stat"])
        mmp = max_mp(p["int_stat"])

        def bar(cur, mx, n=12):
            r = max(0, min(1, cur/mx)) if mx else 0
            f = round(r*n)
            return "█"*f + "░"*(n-f)

        hp_pct = int(p["current_hp"]/mhp*100) if mhp else 0
        mp_pct = int(p["current_mp"]/mmp*100) if mmp else 0

        is_downed = p.get("is_downed")
        color     = config.COLOR_RED if is_downed else config.COLOR_GREEN
        e = discord.Embed(
            title=f"📋  {p['username']} — Status",
            color=color
        )
        e.add_field(
            name="❤️ HP",
            value=f"`{bar(p['current_hp'],mhp)}`\n**{p['current_hp']:,}/{mhp:,}** ({hp_pct}%)",
            inline=True
        )
        e.add_field(
            name="🔮 MP",
            value=f"`{bar(p['current_mp'],mmp)}`\n**{p['current_mp']:,}/{mmp:,}** ({mp_pct}%)",
            inline=True
        )
        e.add_field(
            name="💰 Gold",
            value=f"**{p['gold']:,}g**",
            inline=True
        )
        e.add_field(
            name="⚡ State",
            value="💀 **DOWNED**" if is_downed else "🟢 **Ready to fight**",
            inline=True
        )
        e.add_field(
            name=f"{config.ZONE_EMOJI.get(p['zone'],'🗺️')} Zone",
            value=f"**Zone {p['zone']}** — {config.ZONE_NAME.get(p['zone'],'Unknown')}",
            inline=True
        )
        e.add_field(
            name="🎯 Stat Points",
            value=f"**{p['stat_points']}** available",
            inline=True
        )

        if is_downed:
            elapsed   = time.time() - p["death_time"]
            remaining = max(0, FREE_REVIVE_SECS - elapsed)
            m, s      = int(remaining//60), int(remaining%60)
            cost      = revive_cost(p["level"])
            e.add_field(
                name="⏳ Recovery",
                value=(
                    f"Free rest in: **{m}m {s}s**\n"
                    f"Or `!revive` for instant recovery (**{cost}g**)"
                ),
                inline=False
            )
        e.set_footer(text="⚔️ Unlike Ani  ·  !rest or !revive to recover  ·  !inn for full heal")
        await ctx.send(embed=e)

    # ── !revive ───────────────────────────────────────────────
    @commands.command(name="revive")
    async def revive(self, ctx):
        """Pay gold to instantly revive after being downed."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        if not p.get("is_downed"):
            await ctx.send(embed=err("You're not downed! You're still standing strong. 💪")); return

        cost = revive_cost(p["level"])
        if p["gold"] < cost:
            elapsed   = time.time() - p["death_time"]
            remaining = max(0, FREE_REVIVE_SECS - elapsed)
            m, s      = int(remaining//60), int(remaining%60)
            await ctx.send(embed=err(
                f"Not enough gold! Need **{cost}g**, you have **{p['gold']}g**.\n"
                f"Free recovery in **{m}m {s}s** — or earn more gold first."
            )); return

        mhp      = max_hp(p["hp_stat"])
        mmp      = max_mp(p["int_stat"])
        revive_hp = mhp // 2

        await self.db.add_gold(str(ctx.author.id), -cost)
        await self.db.update_player(str(ctx.author.id),
            is_downed=0, current_hp=revive_hp, current_mp=mmp//2
        )
        await ctx.send(embed=ok(
            f"⚡ Revived for **{cost}g**!\n"
            f"❤️ HP: **{revive_hp}/{mhp}** (50%)\n"
            f"Use `!inn` for full restoration."
        ))

    # ── !rest ─────────────────────────────────────────────────
    @commands.command(name="rest", aliases=["recover"])
    async def rest(self, ctx):
        """Free HP/MP regen or free revival after 10 minutes."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return

        mhp = max_hp(p["hp_stat"])
        mmp = max_mp(p["int_stat"])

        if p.get("is_downed"):
            elapsed   = time.time() - p["death_time"]
            remaining = FREE_REVIVE_SECS - elapsed
            if remaining > 0:
                m, s = int(remaining//60), int(remaining%60)
                cost = revive_cost(p["level"])
                await ctx.send(embed=err(
                    f"💀 Not ready yet — **{m}m {s}s** until free recovery.\n"
                    f"Or use `!revive` to pay **{cost}g** for instant recovery."
                )); return
            # Free revival
            await self.db.update_player(str(ctx.author.id),
                is_downed=0, current_hp=mhp, current_mp=mmp
            )
            await ctx.send(embed=ok(
                f"😴 You've fully recovered from defeat.\n"
                f"❤️ HP restored: **{mhp}/{mhp}**"
            ))
            return

        # Out-of-combat regen (20%)
        if p["current_hp"] >= mhp and p["current_mp"] >= mmp:
            await ctx.send(embed=ok("You're already at full HP and MP! 💪")); return

        regen_hp = min(mhp, p["current_hp"] + int(mhp * 0.20))
        regen_mp = min(mmp, p["current_mp"] + int(mmp * 0.20))
        await self.db.update_player(str(ctx.author.id),
            current_hp=regen_hp, current_mp=regen_mp
        )
        await ctx.send(embed=ok(
            f"😴 You rest briefly and recover.\n"
            f"❤️ HP: **{regen_hp}/{mhp}**  🔮 MP: **{regen_mp}/{mmp}**"
        ))


async def setup(bot): await bot.add_cog(RecoveryCog(bot))
