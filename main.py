import asyncio
import discord
import logging
from discord_bot import Discord
from fluxer_bot import Fluxer
from config import DISCORD_TOKEN, FLUXER_TOKEN
from utils import thread_pool
from log import setup_logging

logger = logging.getLogger('evil_bot')

async def run_bot(bot, token, name):
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"{name} bot stopped: {e}", exc_info=True)
    finally:
        await bot.close()

async def run_bots():
    tasks = []
    if DISCORD_TOKEN:
        tasks.append(run_bot(Discord(), DISCORD_TOKEN, "Discord"))
    if FLUXER_TOKEN:
        tasks.append(run_bot(Fluxer(), FLUXER_TOKEN, "Fluxer"))
    await asyncio.gather(*tasks)

def main():
    setup_logging()
    discord.utils.setup_logging(root=False)
    if not DISCORD_TOKEN and not FLUXER_TOKEN:
        logger.error("Set DISCORD_TOKEN and/or FLUXER_TOKEN in .env")
        return
    try:
        asyncio.run(run_bots())
    except KeyboardInterrupt:
        logger.info("Shutting down")
    finally:
        thread_pool.shutdown(wait=True)

if __name__ == "__main__":
    main()
