import discord
from discord.ext import commands
from core import config
from utils.embed_helpers import err, ok, embed


def is_admin():
    async def check(ctx):
        return ctx.author.guild_permissions.administrator
    return commands.check(check)


class AdminCog(commands.Cog, name="Admin"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    # ── !help ─────────────────────────────────────────────────
    @commands.command(name="help", aliases=["h","commands","cmd"])
    async def help_cmd(self, ctx):
        """Show all commands."""
        e = discord.Embed(
            title="⚔️  Unlike Ani — Command Reference",
            description="*Turn-based Discord RPG · MVP Testing Phase*",
            color=config.COLOR_GOLD
        )

        sections = {
            "🧙 Getting Started": [
                ("`!start`",               "Create your character"),
                ("`!profile` / `!p`",      "View your profile card"),
                ("`!stats`",               "Detailed stat breakdown"),
                ("`!status`",              "Current HP, MP and state"),
                ("`!allocate str 2`",      "Spend stat points (str/end/agi/hp/lck/int/vit)"),
                ("`!leaderboard`",         "Top 10 players"),
            ],
            "⚔️ Combat & Zones": [
                ("`!fight` / `!explore`",  "Battle a random monster (30s cooldown)"),
                ("`!boss`",                "Challenge the zone boss (1min cooldown)"),
                ("`!advance`",             "Move to the next zone"),
                ("`!zoneinfo [n]`",        "View zone details and enemies"),
            ],
            "✨ Skills": [
                ("`!skills`",              "Your current skill loadout"),
                ("`!skillshop`",           "Browse purchasable skills"),
                ("`!buyskill <name>`",     "Purchase a skill"),
                ("`!equip <skill> <1-3>`", "Equip skill to a slot"),
                ("`!unequip <1-3>`",       "Clear a skill slot"),
            ],
            "🏪 Economy": [
                ("`!shop`",                "Browse the item shop"),
                ("`!buy <item_id>`",       "Purchase an item"),
                ("`!sell <item_id>`",      "Sell an item (40% value)"),
                ("`!inventory`",           "View your items"),
                ("`!use <item_id>`",       "Use a consumable"),
                ("`!inn`",                 "Full HP+MP restore (costs gold)"),
            ],
            "💀 Recovery": [
                ("`!rest`",                "Free 20% HP/MP regen · free revive after 10 min"),
                ("`!revive`",              "Instant revive (costs gold)"),
            ],
            "🛡️ Raids": [
                ("`!bosslist`",            "View raid bosses"),
                ("`!raidlist`",            "View open raids"),
                ("`!startraid <b> [t]`",   "Create a raid (tiers: skirmish/strike/siege/cataclysm)"),
                ("`!joinraid <id>`",       "Join an open raid"),
                ("`!launchraid <id>`",     "Start the fight (leader only)"),
            ],
            "🎯 Bounties & PvP": [
                ("`!bounties`",            "View the bounty board"),
                ("`!postbounty @user`",    "Post a bounty (±15 level range)"),
                ("`!claimbounty <id>`",    "Claim a bounty reward"),
                ("`!pvpon` / `!pvpoff`",   "Toggle PvP mode"),
            ],
        }

        for section, cmds in sections.items():
            val = "\n".join(f"{c} — {d}" for c, d in cmds)
            e.add_field(name=section, value=val, inline=False)

        e.set_footer(text="⚔️ Unlike Ani  ·  MVP Testing Phase  ·  More features coming soon!")
        await ctx.send(embed=e)

    # ── Admin commands ────────────────────────────────────────
    @commands.command(name="givegold")
    @is_admin()
    async def givegold(self, ctx, member: discord.Member = None, amount: int = 0):
        """[Admin] Give gold to a player."""
        if not member or amount == 0:
            await ctx.send(embed=err("Usage: `!givegold @player <amount>`")); return
        await self.db.add_gold(str(member.id), amount)
        await ctx.send(embed=ok(f"Gave **{amount:,}g** to **{member.display_name}**."))

    @commands.command(name="givexp")
    @is_admin()
    async def givexp(self, ctx, member: discord.Member = None, amount: int = 0):
        """[Admin] Give XP to a player."""
        if not member or amount == 0:
            await ctx.send(embed=err("Usage: `!givexp @player <amount>`")); return
        result = await self.db.add_xp(str(member.id), amount)
        msg = f"Gave **{amount:,} XP** to **{member.display_name}**."
        if result["leveled_up"]:
            msg += f"\n🎉 They levelled up to **{result['new_level']}**!"
        await ctx.send(embed=ok(msg))

    @commands.command(name="setlevel")
    @is_admin()
    async def setlevel(self, ctx, member: discord.Member = None, level: int = 1):
        """[Admin] Set a player's level."""
        if not member:
            await ctx.send(embed=err("Usage: `!setlevel @player <level>`")); return
        if not 1 <= level <= 100:
            await ctx.send(embed=err("Level must be 1–100.")); return
        await self.db.update_player(str(member.id), level=level,
                                    stat_points=level * 3)
        await ctx.send(embed=ok(f"Set **{member.display_name}**'s level to **{level}**."))

    @commands.command(name="resetboss")
    @is_admin()
    async def resetboss(self, ctx, zone_id: int = None):
        """[Admin] Reset a zone boss respawn timer."""
        if not zone_id:
            await ctx.send(embed=err("Usage: `!resetboss <zone_id>`")); return
        await self.db._db.execute(
            "UPDATE boss_timers SET last_killed=0 WHERE zone_id=?", (zone_id,)
        )
        await self.db._db.commit()
        await ctx.send(embed=ok(f"Zone **{zone_id}** boss timer reset."))

    @commands.command(name="giveskill")
    @is_admin()
    async def giveskill(self, ctx, member: discord.Member = None, skill_id: str = None):
        """[Admin] Give a skill to a player."""
        if not member or not skill_id:
            await ctx.send(embed=err("Usage: `!giveskill @player <skill_id>`")); return
        added = await self.db.add_skill(str(member.id), skill_id)
        if added:
            await ctx.send(embed=ok(f"Gave skill `{skill_id}` to **{member.display_name}**."))
        else:
            await ctx.send(embed=err("Player already owns that skill."))

    @commands.command(name="resetplayer")
    @is_admin()
    async def resetplayer(self, ctx, member: discord.Member = None):
        """[Admin] Fully reset a player's character."""
        if not member:
            await ctx.send(embed=err("Usage: `!resetplayer @player`")); return
        await self.db._db.execute(
            "DELETE FROM players WHERE user_id=?", (str(member.id),)
        )
        await self.db._db.execute(
            "DELETE FROM player_skills WHERE user_id=?", (str(member.id),)
        )
        await self.db._db.execute(
            "DELETE FROM inventory WHERE user_id=?", (str(member.id),)
        )
        await self.db._db.commit()
        await ctx.send(embed=ok(f"**{member.display_name}**'s character has been fully reset."))

    @commands.command(name="botinfo", aliases=["serverinfo"])
    @is_admin()
    async def botinfo(self, ctx):
        """[Admin] View bot statistics."""
        async with self.db._db.execute("SELECT COUNT(*) AS c FROM players") as cur:
            row  = await cur.fetchone()
            players = row["c"]
        async with self.db._db.execute("SELECT COUNT(*) AS c FROM raids") as cur:
            row  = await cur.fetchone()
            raids = row["c"]
        e = discord.Embed(title="📊  Bot Info", color=config.COLOR_BLUE)
        e.add_field(name="👥 Players",  value=str(players), inline=True)
        e.add_field(name="🌍 Servers",  value=str(len(self.bot.guilds)), inline=True)
        e.add_field(name="🛡️ Raids",    value=str(raids), inline=True)
        e.add_field(name="🤖 Bot",      value=str(self.bot.user), inline=True)
        await ctx.send(embed=e)


async def setup(bot): await bot.add_cog(AdminCog(bot))
