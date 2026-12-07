from pyrogram import idle

from Pbxbot import __version__
from Pbxbot.core import (
    Config,
    GachaBotsSetup,
    TemplateSetup,
    UserSetup,
    db,
    Pbxbot,
)
from Pbxbot.functions.tools import initialize_git
from Pbxbot.functions.utility import BList, Flood, TGraph

import asyncio


async def main():
    try:
        # Connect database FIRST
        await db.connect()

        # Start bot and user clients
        await Pbxbot.startup()

        await UserSetup()
        await GachaBotsSetup()
        await TemplateSetup()

        await Flood.updateFromDB()
        await BList.updateBlacklists()
        await TGraph.setup()

        await initialize_git(Config.PLUGINS_REPO)
        await Pbxbot.start_message(__version__)

        await idle()

    finally:
        # Gracefully stop all clients
        clients = [Pbxbot.bot] + Pbxbot.users

        for client in clients:
            try:
                if client.is_connected:
                    await client.stop()
            except Exception as e:
                print(f"Client shutdown error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
