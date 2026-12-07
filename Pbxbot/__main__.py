from pyrogram import idle

from Pbxbot.core.compat import apply_compat

# Must run before any handler uses reply/edit methods
apply_compat()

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
import os

from aiohttp import web


async def start_web_server():
    """Tiny health-check server so Render/Heroku web services detect an open port."""
    port = int(os.environ.get("PORT", 10000))
    app = web.Application()

    async def index(_):
        return web.Response(text="PbxBot is running")

    app.router.add_get("/", index)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()


async def main():
    try:
        # Open the port first so the host does not kill the service
        await start_web_server()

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
