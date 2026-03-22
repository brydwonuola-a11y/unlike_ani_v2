import discord
from discord.ext import commands
from core import config
from utils.embed_helpers import err, ok, embed
from modules.bounty import can_post, deposit_amount, reward_amount


class BountyCog(commands.Cog, name="Bounty"):
    def __init__(self, bot): self.bot = bot

    @property
    def db(self): return self.bot.db

    # ── !bounties ─────────────────────────────────────────────
    @commands.command(name="bounties", aliases=["blist","board"])
    async def bounties(self, ctx):
        """View the bounty board."""
        active = await self.db.get_active_bounties()

        if not active:
            e = discord.Embed(
                title="🎯  Bounty Board",
                description=(
                    "No active bounties right now.\n\n"
                    "Post one with `!postbounty @player`"
                ),
                color=config.COLOR_GOLD
            )
            await ctx.send(embed=e); return

        e = discord.Embed(title="🎯  Active Bounties", color=config.COLOR_RED)
        for b in active:
            try:
                target = await self.bot.fetch_user(int(b["target_id"]))
                tname  = target.display_name
            except Exception:
                tname = f"Player#{b['target_id'][:4]}"
            try:
                poster = await self.bot.fetch_user(int(b["poster_id"]))
                pname  = poster.display_name
            except Exception:
                pname = "Unknown"

            e.add_field(
                name=f"🎯 **#{b['id']}** — {tname} — 💰 {b['reward']:,}g",
                value=(
                    f"Posted by: **{pname}**\n"
                    f"Claim: `!claimbounty {b['id']}`"
                ),
                inline=False
            )
        await ctx.send(embed=e)

    # ── !postbounty ───────────────────────────────────────────
    @commands.command(name="postbounty", aliases=["bounty","hunt"])
    async def postbounty(self, ctx, member: discord.Member = None):
        """Post a bounty on a player. Usage: !postbounty @player"""
        if not member:
            await ctx.send(embed=err("Usage: `!postbounty @player`")); return
        if member.id == ctx.author.id:
            await ctx.send(embed=err("You can't post a bounty on yourself!")); return

        poster = await self.db.get_player(str(ctx.author.id))
        if not poster:
            await ctx.send(embed=err("Use `!start` first.")); return

        target = await self.db.get_player(str(member.id))
        if not target:
            await ctx.send(embed=err("That player hasn't started their journey yet.")); return

        ok_flag, reason = can_post(poster, target)
        if not ok_flag:
            await ctx.send(embed=err(reason)); return

        # Already has bounty?
        existing = await self.db.get_active_bounties(str(member.id))
        if existing:
            await ctx.send(embed=err(f"**{target['username']}** already has an active bounty!")); return

        deposit = deposit_amount(target["level"])
        reward  = reward_amount(deposit)

        if poster["gold"] < deposit:
            await ctx.send(embed=err(
                f"Posting a bounty on **{target['username']}** (Lv {target['level']}) "
                f"requires a deposit of **{deposit}g**.\n"
                f"You only have **{poster['gold']:,}g**."
            )); return

        await self.db.add_gold(str(ctx.author.id), -deposit)
        bounty_id = await self.db.create_bounty(
            str(ctx.author.id), str(member.id), reward, deposit
        )

        e = discord.Embed(
            title="🎯  Bounty Posted!",
            description=(
                f"**Target:** {member.mention} (Lv **{target['level']}**)\n"
                f"**Reward:** 💰 **{reward:,}g**\n"
                f"**Deposit paid:** {deposit}g\n"
                f"*(Deposit returns if unclaimed after 48h)*\n\n"
                f"Hunters: `!claimbounty {bounty_id}`"
            ),
            color=config.COLOR_RED
        )
        e.set_footer(text=f"Bounty #{bounty_id}")
        await ctx.send(embed=e)

    # ── !claimbounty ──────────────────────────────────────────
    @commands.command(name="claimbounty", aliases=["claim","claimb"])
    async def claimbounty(self, ctx, bounty_id: int = None):
        """Claim a bounty reward. Usage: !claimbounty 3"""
        if not bounty_id:
            await ctx.send(embed=err("Usage: `!claimbounty <id>` — get IDs from `!bounties`")); return

        claimer = await self.db.get_player(str(ctx.author.id))
        if not claimer:
            await ctx.send(embed=err("Use `!start` first.")); return

        active = await self.db.get_active_bounties()
        bounty = next((b for b in active if b["id"] == bounty_id), None)
        if not bounty:
            await ctx.send(embed=err(f"Bounty **#{bounty_id}** not found or already claimed.")); return

        if bounty["poster_id"] == str(ctx.author.id):
            await ctx.send(embed=err("You can't claim your own bounty!")); return
        if bounty["target_id"] == str(ctx.author.id):
            await ctx.send(embed=err("You can't claim a bounty on yourself!")); return

        target = await self.db.get_player(bounty["target_id"])
        if not target or not target.get("pvp_enabled"):
            await ctx.send(embed=err("Target has PvP disabled — this bounty cannot be completed.")); return

        claimed = await self.db.claim_bounty(bounty_id, str(ctx.author.id))
        if not claimed:
            await ctx.send(embed=err("Bounty already taken.")); return

        reward = claimed["reward"]
        await self.db.add_gold(str(ctx.author.id), reward)

        try:
            target_user = await self.bot.fetch_user(int(bounty["target_id"]))
            tname = target_user.display_name
        except Exception:
            tname = target["username"]

        await ctx.send(embed=ok(
            f"🎯 Bounty **#{bounty_id}** claimed!\n"
            f"**Target:** {tname}\n"
            f"💰 You received **{reward:,}g**!"
        ))


async def setup(bot): await bot.add_cog(BountyCog(bot))
