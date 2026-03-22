import discord
from discord.ext import commands
from core import config
from utils.embed_helpers import embed, ok, err, profile_embed
from utils.validators import stat_key, amount as parse_amount
from modules.progression import get_max_hp, get_max_mp, can_allocate


class ProfileCog(commands.Cog, name="Profile"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    # ── !start ────────────────────────────────────────────────
    @commands.command(name="start", aliases=["create","register"])
    async def start(self, ctx):
        """Begin your journey in Unlike Ani."""
        uid  = str(ctx.author.id)
        name = ctx.author.display_name

        if await self.db.get_player(uid):
            await ctx.send(embed=err("You already have a character! Use `!profile` to view it."))
            return

        if not await self.db.create_player(uid, name):
            await ctx.send(embed=err("Could not create character. Please try again."))
            return

        e = discord.Embed(
            title="⚔️  Welcome to Unlike Ani!",
            description=(
                f"**{name}**, your legend begins!\n\n"
                f"🌲 You stand at the edge of the **Forest Glade**.\n"
                f"The air smells of damp earth and danger.\n\n"
                f"**Quick Start:**\n"
                f"📊 `!profile` — View your character\n"
                f"⚔️ `!fight` — Battle a monster\n"
                f"💀 `!boss` — Challenge the zone boss\n"
                f"✨ `!skillshop` — Browse skills\n"
                f"🏪 `!shop` — Buy items\n"
                f"❓ `!help` — All commands\n\n"
                f"*Your first skill has been gifted to you: **Slash**.*\n"
                f"Use `!equip slash 1` to equip it."
            ),
            color=config.COLOR_GOLD
        )
        e.set_thumbnail(url=ctx.author.display_avatar.url)
        e.set_footer(text="⚔️ Unlike Ani  ·  MVP Testing Phase")

        # Give starter skill
        await self.db.add_skill(uid, "slash")
        await self.db.equip_skill(uid, "slash", 1)

        await ctx.send(embed=e)

    # ── !profile ──────────────────────────────────────────────
    @commands.command(name="profile", aliases=["p","me","char"])
    @commands.cooldown(1, config.CD_PROFILE, commands.BucketType.user)
    async def profile(self, ctx, member: discord.Member = None):
        """View your profile or another player's."""
        target = member or ctx.author
        player = await self.db.get_player(str(target.id))
        if not player:
            msg = "That player hasn't started yet." if member else "You haven't started! Use `!start`."
            await ctx.send(embed=err(msg))
            return
        await ctx.send(embed=profile_embed(player, target))

    # ── !stats ────────────────────────────────────────────────
    @commands.command(name="stats")
    async def stats(self, ctx):
        """View your detailed stats and caps."""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first."))
            return

        cap = config.stat_cap(p["level"])
        e = discord.Embed(
            title=f"📊  {p['username']} — Stats",
            color=config.COLOR_BLUE
        )
        lines = []
        for key in ["str_stat","end_stat","agi_stat","hp_stat","luck_stat","int_stat","vit_stat"]:
            icon = config.STAT_EMOJI[key]
            sht  = config.STAT_SHORT[key]
            desc = config.STAT_DESC[key]
            val  = p.get(key, 5)
            lines.append(f"{icon} **{sht}** `{val:>3}/{cap}` — {desc}")
        e.description = "\n".join(lines)
        e.add_field(name="❤️ Max HP",    value=str(get_max_hp(p)), inline=True)
        e.add_field(name="🔮 Max MP",    value=str(get_max_mp(p)), inline=True)
        e.add_field(name="🎯 Free Pts",  value=str(p["stat_points"]), inline=True)
        e.set_footer(text="Use !allocate <stat> <amount> to spend points")
        await ctx.send(embed=e)

    # ── !allocate ─────────────────────────────────────────────
    @commands.command(name="allocate", aliases=["alloc","addstat","spend"])
    async def allocate(self, ctx, stat: str = None, pts: str = "1"):
        """Spend stat points. Usage: !allocate str 3"""
        p = await self.db.get_player(str(ctx.author.id))
        if not p:
            await ctx.send(embed=err("Use `!start` first.")); return
        if p["stat_points"] <= 0:
            await ctx.send(embed=err("No stat points available. Level up to earn more!")); return

        if not stat:
            lines = [f"`!allocate {k.replace('_stat','')}` — {v}" for k, v in config.STAT_DESC.items()]
            e = discord.Embed(
                title="🎯  Allocate Stat Points",
                description=(
                    f"You have **{p['stat_points']}** point(s) available.\n\n"
                    + "\n".join(lines)
                ),
                color=config.COLOR_GOLD
            )
            await ctx.send(embed=e); return

        key = stat_key(stat)
        if not key:
            await ctx.send(embed=err(f"Unknown stat `{stat}`.\nValid: str, end, agi, hp, lck, int, vit")); return

        n = parse_amount(pts, 1, p["stat_points"])
        if n is None:
            await ctx.send(embed=err(f"Invalid amount. Must be 1–{p['stat_points']}.")); return

        ok_flag, reason = can_allocate(p, key, n)
        if not ok_flag:
            await ctx.send(embed=err(reason)); return

        new_val = p[key] + n
        updates = {key: new_val, "stat_points": p["stat_points"] - n}

        if key == "hp_stat":
            bonus = n * 10
            updates["current_hp"] = min(get_max_hp({**p, key: new_val}),
                                         p["current_hp"] + bonus)
        if key == "int_stat":
            bonus = n * 3
            updates["current_mp"] = min(get_max_mp({**p, key: new_val}),
                                         p["current_mp"] + bonus)

        await self.db.update_player(str(ctx.author.id), **updates)
        icon  = config.STAT_EMOJI[key]
        short = config.STAT_SHORT[key]
        await ctx.send(embed=ok(
            f"{icon} **{short}** increased to **{new_val}** (+{n})\n"
            f"Remaining points: **{p['stat_points'] - n}**"
        ))

    # ── !leaderboard ──────────────────────────────────────────
    @commands.command(name="leaderboard", aliases=["lb","top","rank"])
    async def leaderboard(self, ctx):
        """View the top 10 players."""
        rows = await self.db.get_leaderboard(10)
        if not rows:
            await ctx.send(embed=err("No players found.")); return

        medals = ["🥇","🥈","🥉"] + ["▸"] * 7
        lines  = []
        for i, r in enumerate(rows):
            lines.append(
                f"{medals[i]} **{r['username']}** — "
                f"Lv **{r['level']}** · "
                f"⚔️ {r.get('kills',0)} kills · "
                f"🏆 {r.get('bosses_killed',0)} bosses"
            )

        e = discord.Embed(
            title="🏆  Unlike Ani Leaderboard",
            description="\n".join(lines),
            color=config.COLOR_GOLD
        )
        await ctx.send(embed=e)

    # ── !pvpon / !pvpoff ──────────────────────────────────────
    @commands.command(name="pvpon")
    async def pvpon(self, ctx):
        """Enable PvP — required for bounties."""
        await self.db.update_player(str(ctx.author.id), pvp_enabled=1)
        await ctx.send(embed=ok("⚔️ PvP **enabled**. You can now post and receive bounties."))

    @commands.command(name="pvpoff")
    async def pvpoff(self, ctx):
        """Disable PvP — you cannot post bounties while off."""
        await self.db.update_player(str(ctx.author.id), pvp_enabled=0)
        await ctx.send(embed=ok("🛡️ PvP **disabled**. You are protected from bounties."))


async def setup(bot): await bot.add_cog(ProfileCog(bot))
