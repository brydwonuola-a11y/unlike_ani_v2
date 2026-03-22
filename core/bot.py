import discord
from discord.ext import commands
from core.database import Database


class UnlikeAniBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None,
            case_insensitive=True,
        )
        self.db: Database = None

    async def setup_hook(self):
        self.db = Database("unlike_ani.db")
        await self.db.init()
        print("✓ Database ready")

        cogs = [
            "commands.profile",
            "commands.explore",
            "commands.skills",
            "commands.economy",
            "commands.recovery",
            "commands.raids",
            "commands.bounty",
            "commands.admin",
        ]
        for cog in cogs:
            try:
                await self.load_extension(cog)
                print(f"✓ {cog}")
            except Exception as e:
                print(f"✗ {cog}: {e}")
                import traceback; traceback.print_exc()

    async def on_ready(self):
        print(f"\n⚔️  Unlike Ani — ONLINE")
        print(f"   Bot: {self.user} (ID: {self.user.id})")
        print(f"   Servers: {len(self.guilds)}")
        print("─" * 40)
        await self.change_presence(
            activity=discord.Game(name="Unlike Ani ⚔️ | !start to play")
        )

    async def on_command_error(self, ctx: commands.Context, error):
        if isinstance(error, commands.CommandOnCooldown):
            await ctx.send(embed=discord.Embed(
                description=f"⏳ Cooldown! Try again in **{error.retry_after:.1f}s**.",
                color=0xF0D070
            ))
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(embed=discord.Embed(
                description=f"❌ Missing argument. Use `!help {ctx.command.name}` for usage.",
                color=0xE85555
            ))
        elif isinstance(error, commands.CommandNotFound):
            pass
        elif isinstance(error, commands.CheckFailure):
            await ctx.send(embed=discord.Embed(
                description="🔒 You don't have permission to use this command.",
                color=0xE85555
            ))
        elif isinstance(error, commands.BadArgument):
            await ctx.send(embed=discord.Embed(
                description=f"❌ Invalid input: `{error}`",
                color=0xE85555
            ))
        else:
            await ctx.send(embed=discord.Embed(
                description=f"⚠️ Something went wrong. Please try again.",
                color=0xE85555
            ))
            raise error
