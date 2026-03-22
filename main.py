import asyncio
import os
from dotenv import load_dotenv
from core.bot import UnlikeAniBot

load_dotenv()

async def main():
    bot = UnlikeAniBot()
    async with bot:
        token = os.getenv("DISCORD_TOKEN")
        if not token:
            print("=" * 50)
            print("ERROR: DISCORD_TOKEN not found!")
            print("1. Copy .env.example → rename to .env")
            print("2. Paste your bot token inside it")
            print("=" * 50)
            return
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
